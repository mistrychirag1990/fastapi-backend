from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError
import traceback
from typing import Optional, List
from datetime import datetime,timedelta,timezone
from typing import Optional
import json
from fastapi import Request, Query, Depends
from sqlalchemy import select, and_, or_, func, cast, text, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from V1.modules.schemas.audit import EventsortField, AuditEventOut, DataChangeOut, AuditEventListOut, DataChangeListOut
from V1.utils.db import get_db
from V1.modules.models.audit import AuditEvent, DataChange
from V1.constant.message import AUDIT_LOGS_LIST_FETCHED,AUDIT_LOG_FETCHED,AUDIT_LOG_NOT_FOUND,REPORT_DOWNLOADED
from V1.modules.models.tenants_and_user import Module

def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    IST = timezone(timedelta(hours=5, minutes=30))
    
    print(value)
    if not value:
        return None

    dt = None

    # Try full datetime with seconds
    try:
        dt = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        pass

    # Try datetime without seconds (HH:mm)
    if dt is None:
        try:
            dt = datetime.strptime(value, "%Y-%m-%d %H:%M")
        except ValueError:
            pass

    # Try only date
    if dt is None:
        try:
            dt = datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return None

    # Attach IST timezone → then convert to UTC
    dt_ist = dt.replace(tzinfo=IST)
    dt_utc = dt_ist.astimezone(timezone.utc)
    
    return dt_utc


def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []
    
    # Add search filter
    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")
    
    # Add user_id filter
    if filters.get('user_id'):
        filter_parts.append(f"user_id={filters['user_id']}")
    
    # Add method filter
    if filters.get('method'):
        filter_parts.append(f"method='{filters['method']}'")
    
    # Add path filter
    if filters.get('path'):
        filter_parts.append(f"path='{filters['path']}'")
    
    # Add status_code filter
    if filters.get('status_code'):
        filter_parts.append(f"status_code={filters['status_code']}")
    
    # Add request_id filter
    if filters.get('request_id'):
        filter_parts.append(f"request_id='{filters['request_id']}'")
    
    # Add balance_id filter
    if filters.get('balance_id'):
        filter_parts.append(f"balance_id={filters['balance_id']}")
    
    # Add user_activity filter
    if filters.get('user_activity') is not None:
        filter_parts.append(f"user_activity={filters['user_activity']}")
    
    # Add date range filter
    if filters.get('start') or filters.get('end'):
        date_parts = []
        if filters.get('start'):
            date_parts.append(f"from {filters['start']}")
        if filters.get('end'):
            date_parts.append(f"to {filters['end']}")
        filter_parts.append(f"date range: {' '.join(date_parts)}")
    
    # Add sorting info
    if filters.get('sort_by'):
        direction = 'ascending' if filters.get('ascending') else 'descending'
        filter_parts.append(f"sorted by {filters['sort_by']} ({direction})")
    
    # Build final message
    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg


async def list_events(
    request: Request,
    db: AsyncSession = Depends(get_db),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
    search_text: Optional[str] = Query(default=None, description="Search across username, request_id, and path"),
    user_id: Optional[int] = Query(default=None),
    method: Optional[str] = Query(default=None),
    path: Optional[str] = Query(default=None),
    status_code: Optional[int] = Query(default=None),
    request_id: Optional[str] = Query(default=None),
    balance_id: Optional[int] = Query(default=None, description="Filter by balance_id from devices or processes"),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    sort_by: Optional[EventsortField] = Query(default=EventsortField.OCCURRED_AT),
    ascending: Optional[bool] = Query(default=False),
    is_report: Optional[bool] = Query(default=False),
    user_activity: Optional[bool] = Query(default=None)
):
    try:
        where_clauses = []
        
        # Exclude incomplete audit log entries (preliminary events that were never updated)
        # These have null status_code because they were created before request processing
        where_clauses.append(AuditEvent.status_code.isnot(None))
        
        # General search across username, request_id, path, description, and module name
        if search_text:
            search_pattern = f"%{search_text}%"
            search_clauses = [
                AuditEvent.username.ilike(search_pattern),
                AuditEvent.request_id.ilike(search_pattern),
                AuditEvent.path.ilike(search_pattern),
                AuditEvent.description.ilike(search_pattern),
                Module.code.ilike(search_pattern)
            ]
            where_clauses.append(or_(*search_clauses))
        
        # Specific filters
        if user_id is not None:
            where_clauses.append(AuditEvent.user_id == user_id)
        if method:
            where_clauses.append(AuditEvent.method.ilike(method))
        if path:
            where_clauses.append(AuditEvent.path.ilike(f"%{path}%"))
        if status_code is not None:
            where_clauses.append(AuditEvent.status_code == status_code)
        if request_id:
            where_clauses.append(AuditEvent.request_id == request_id)
        if user_activity is not None:
            where_clauses.append(AuditEvent.is_user_activity == user_activity)
        
        # Filter by balance_id - search for device IDs with matching device ID
        if balance_id is not None:
            device_id = balance_id

            # Case 1: Device operations - check if response_body contains {"id": device_id}
            device_json_condition = AuditEvent.response_body.op("@>")(
                cast({"id": device_id}, JSONB)
            )

            # Case 2: Process operations - check if response_body contains "device_id": device_id
            # Use simple text search in the JSONB as fallback
            process_json_condition = cast(AuditEvent.response_body, String).like(f'%"device_id": {device_id}%')

            where_clauses.append(
                or_(
                    device_json_condition,
                    process_json_condition,
                )
            )

            # Only events from Device and Process Module
            # where_clauses.append(
            #     or_(
            #         AuditEvent.module_id == DEVICE_MODULE_ID,
            #         AuditEvent.module_id == PROCESS_MODULE_ID,
            #     )
            # )


        start_dt = _parse_dt(start)
        end_dt = _parse_dt(end)
        
        # Handle three cases for date filtering
        if start_dt and end_dt:
            # Case 1: Both dates provided - filter between start and end (inclusive)
            # Ensure end_dt includes the entire day by setting it to end of day
            if len(end.strip()) == 10:  # "YYYY-MM-DD"
                day_end = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)
            else:
                day_end = end_dt  # use exact timestamp from frontend
            where_clauses.append(AuditEvent.occurred_at >= start_dt)
            where_clauses.append(AuditEvent.occurred_at <= day_end)
        elif not start_dt and not end_dt:
            # Case 2: No dates provided - filter from today to current time
            today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = datetime.now(timezone.utc)
            where_clauses.append(AuditEvent.occurred_at >= today_start)
            where_clauses.append(AuditEvent.occurred_at <= today_end)
        elif end_dt and not start_dt:
            # Case 3: Only end date provided - filter only up to that date
            if len(end.strip()) == 10:
                # Date only - filter for entire day
                day_start = end_dt.replace(hour=0, minute=0, second=0, microsecond=0)
                day_end = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)
                where_clauses.append(AuditEvent.occurred_at >= day_start)
                where_clauses.append(AuditEvent.occurred_at <= day_end)
            else:
                # Exact datetime - filter up to that time
                where_clauses.append(AuditEvent.occurred_at <= end_dt)
        elif start_dt and not end_dt:
            # Case 4: Only start date provided - filter from start to current time
            today_end = datetime.now(timezone.utc)
            where_clauses.append(AuditEvent.occurred_at >= start_dt)
            where_clauses.append(AuditEvent.occurred_at <= today_end)
            
            
        # LEFT JOIN with DataChange table to get related data changes
        # from sqlalchemy.orm import outerjoin
        # query = select(AuditEvent, DataChange).select_from(
        #     outerjoin(AuditEvent, DataChange, AuditEvent.id == DataChange.audit_event_id)


        # Select only the required columns for the audit log table
        # Join with Module table to get module name
        query = select(
            AuditEvent.id,
            AuditEvent.request_id,
            AuditEvent.occurred_at,
            AuditEvent.username,
            AuditEvent.method,
            AuditEvent.path,
            AuditEvent.status_code,
            AuditEvent.duration_ms,
            AuditEvent.ip,
            AuditEvent.description,
            AuditEvent.module_id,
            AuditEvent.is_user_activity,
            Module.code.label('module_name')
        ).outerjoin(Module, AuditEvent.module_id == Module.id)
        if where_clauses:
            query = query.where(and_(*where_clauses))
        
        # Apply sorting with null handling
        # Map EventsortField enum values to actual AuditEvent column names
        sort_column_map = {
            EventsortField.OCCURRED_AT: AuditEvent.occurred_at,
            EventsortField.ID: AuditEvent.id,
            EventsortField.USERNAME: AuditEvent.username,
            EventsortField.STATUS_CODE: AuditEvent.status_code,
            EventsortField.REQUEST_ID: AuditEvent.request_id,
            EventsortField.METHOD: AuditEvent.method,
            EventsortField.PATH: AuditEvent.path,
            EventsortField.IS_USER_ACTIVITY: AuditEvent.is_user_activity,
            EventsortField.DESCRIPTION: AuditEvent.description,
        }
        
        # Get the column to sort by
        sort_column = sort_column_map.get(sort_by, AuditEvent.occurred_at)
        
        # Apply sorting with null values last
        if ascending:
            query = query.order_by(sort_column.asc().nullslast())
        else:
            query = query.order_by(sort_column.desc().nullslast())
        
        # Get total count - use simple count since there are no joins that create duplicates
        count_query = select(func.count(AuditEvent.id)).select_from(AuditEvent).outerjoin(Module, AuditEvent.module_id == Module.id)
        if where_clauses:
            count_query = count_query.where(and_(*where_clauses))
        total = (await db.execute(count_query)).scalar_one()

        # Apply pagination
        if skip is not None and limit is not None:
            offset = skip * limit
            query = query.offset(offset).limit(limit)
        else:
            query = query.offset(skip).limit(limit)
            
        results = (await db.execute(query)).all()

        # Convert row results to dictionaries with only required fields
        # for audit_event, data_change in results:
        # event_dict = AuditEventOut.model_validate(audit_event).model_dump()
        # # Add data_change if it exists
        # if data_change:
        #     event_dict['data_change'] = DataChangeOut.model_validate(data_change)
        # else:
        #     event_dict['data_change'] = None

        event_items = []
        for row in results:
            event_dict = {
                "id": row.id,
                "request_id": row.request_id,
                "occurred_at": row.occurred_at,
                "username": row.username,
                "method": row.method,
                "path": row.path,
                "status_code": row.status_code,
                "duration_ms": row.duration_ms,
                "ip": row.ip,
                "description": row.description,
                "module_id": row.module_id,
                "module_name": row.module_name  # Fetched from database via JOIN
            }
            event_items.append(AuditEventOut(**event_dict))
        
        # Build dynamic message based on applied filters (only if not a report)
        if is_report:
            dynamic_msg = REPORT_DOWNLOADED
        else:
            dynamic_msg = _build_filter_message(
                AUDIT_LOGS_LIST_FETCHED,
                search=search_text,
                user_id=user_id,
                method=method,
                path=path,
                status_code=status_code,
                request_id=request_id,
                balance_id=balance_id,
                user_activity=user_activity,
                start=start,
                end=end,
                sort_by=sort_by.value if sort_by else None,
                ascending=ascending
            )
        
        return {
            "status": 1,
            "data": AuditEventListOut(
                items=event_items,
                total=total,
                skip=skip,
                limit=limit,
                msg=dynamic_msg
            ),
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to fetch audit data",
                status_code=500,
                details = f"Failed to fetch audit data: {str(e)}",
                msg=f"Failed to fetch audit data: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )


async def audit_reports(
    request: Request,
    db: AsyncSession = Depends(get_db),
    search_text: Optional[str] = Query(default=None, description="Search across username, request_id, and path"),
    user_id: Optional[int] = Query(default=None),
    method: Optional[str] = Query(default=None),
    path: Optional[str] = Query(default=None),
    status_code: Optional[int] = Query(default=None),
    request_id: Optional[str] = Query(default=None),
    balance_id: Optional[int] = Query(default=None, description="Filter by balance_id from devices or processes"),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    sort_by: Optional[EventsortField] = Query(default=EventsortField.OCCURRED_AT),
    ascending: Optional[bool] = Query(default=False),
    user_activity: Optional[bool] = Query(default=None)
):
    try:
        where_clauses = []
        
        # Exclude incomplete audit log entries (preliminary events that were never updated)
        # These have null status_code because they were created before request processing
        where_clauses.append(AuditEvent.status_code.isnot(None))
        
        # General search across username, request_id, path, description, and module name
        if search_text:
            search_pattern = f"%{search_text}%"
            search_clauses = [
                AuditEvent.username.ilike(search_pattern),
                AuditEvent.request_id.ilike(search_pattern),
                AuditEvent.path.ilike(search_pattern),
                AuditEvent.description.ilike(search_pattern),
                Module.code.ilike(search_pattern)
            ]
            where_clauses.append(or_(*search_clauses))
        
        # Specific filters
        if user_id is not None:
            where_clauses.append(AuditEvent.user_id == user_id)
        if method:
            where_clauses.append(AuditEvent.method.ilike(method))
        if path:
            where_clauses.append(AuditEvent.path.ilike(f"%{path}%"))
        if status_code is not None:
            where_clauses.append(AuditEvent.status_code == status_code)
        if request_id:
            where_clauses.append(AuditEvent.request_id == request_id)
        if user_activity is not None:
            where_clauses.append(AuditEvent.is_user_activity == user_activity)
        
        # Filter by balance_id - search for device IDs with matching device ID
        if balance_id is not None:
            device_id = balance_id

            # Case 1: Device operations - check if response_body contains {"id": device_id}
            device_json_condition = AuditEvent.response_body.op("@>")(
                cast({"id": device_id}, JSONB)
            )

            # Case 2: Process operations - check if response_body contains "device_id": device_id
            # Use simple text search in the JSONB as fallback
            process_json_condition = cast(AuditEvent.response_body, String).like(f'%"device_id": {device_id}%')

            where_clauses.append(
                or_(
                    device_json_condition,
                    process_json_condition,
                )
            )

            # Only events from Device and Process Module
            # where_clauses.append(
            #     or_(
            #         AuditEvent.module_id == DEVICE_MODULE_ID,
            #         AuditEvent.module_id == PROCESS_MODULE_ID,
            #     )
            # )


        start_dt = _parse_dt(start)
        end_dt = _parse_dt(end)
        
        # Handle four cases for date filtering
        if start_dt and end_dt:
            # Case 1: Both dates provided - filter between start and end (inclusive)
            # Ensure end_dt includes the entire day by setting it to end of day
            if len(end.strip()) == 10:  # "YYYY-MM-DD"
                day_end = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)
            else:
                day_end = end_dt  # use exact timestamp from frontend
            where_clauses.append(AuditEvent.occurred_at >= start_dt)
            where_clauses.append(AuditEvent.occurred_at <= day_end)
        elif not start_dt and not end_dt:
            # Case 2: No dates provided - filter from today to current time
            today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = datetime.now(timezone.utc)
            where_clauses.append(AuditEvent.occurred_at >= today_start)
            where_clauses.append(AuditEvent.occurred_at <= today_end)
        elif end_dt and not start_dt:
            # Case 3: Only end date provided - filter only up to that date
            if len(end.strip()) == 10:
                # Date only - filter for entire day
                day_start = end_dt.replace(hour=0, minute=0, second=0, microsecond=0)
                day_end = end_dt.replace(hour=23, minute=59, second=59, microsecond=999999)
                where_clauses.append(AuditEvent.occurred_at >= day_start)
                where_clauses.append(AuditEvent.occurred_at <= day_end)
            else:
                # Exact datetime - filter up to that time
                where_clauses.append(AuditEvent.occurred_at <= end_dt)
        elif start_dt and not end_dt:
            # Case 4: Only start date provided - filter from start to current time
            today_end = datetime.now(timezone.utc)
            where_clauses.append(AuditEvent.occurred_at >= start_dt)
            where_clauses.append(AuditEvent.occurred_at <= today_end)
            
            
        # LEFT JOIN with DataChange table to get related data changes
        # from sqlalchemy.orm import outerjoin
        # query = select(AuditEvent, DataChange).select_from(
        #     outerjoin(AuditEvent, DataChange, AuditEvent.id == DataChange.audit_event_id)


        # Select only the required columns for the audit log table
        # Join with Module table to get module name
        query = select(
            AuditEvent.id,
            AuditEvent.request_id,
            AuditEvent.occurred_at,
            AuditEvent.username,
            AuditEvent.method,
            AuditEvent.path,
            AuditEvent.status_code,
            AuditEvent.duration_ms,
            AuditEvent.ip,
            AuditEvent.description,
            AuditEvent.module_id,
            AuditEvent.is_user_activity,
            Module.code.label('module_name')
        ).outerjoin(Module, AuditEvent.module_id == Module.id)
        if where_clauses:
            query = query.where(and_(*where_clauses))
        
        # Apply sorting with null handling
        # Map EventsortField enum values to actual AuditEvent column names
        sort_column_map = {
            EventsortField.OCCURRED_AT: AuditEvent.occurred_at,
            EventsortField.ID: AuditEvent.id,
            EventsortField.USERNAME: AuditEvent.username,
            EventsortField.STATUS_CODE: AuditEvent.status_code,
            EventsortField.REQUEST_ID: AuditEvent.request_id,
            EventsortField.METHOD: AuditEvent.method,
            EventsortField.PATH: AuditEvent.path,
            EventsortField.IS_USER_ACTIVITY: AuditEvent.is_user_activity,
        }
        
        # Get the column to sort by
        sort_column = sort_column_map.get(sort_by, AuditEvent.occurred_at)
        
        # Apply sorting with null values last
        if ascending:
            query = query.order_by(sort_column.asc().nullslast())
        else:
            query = query.order_by(sort_column.desc().nullslast())
        
        # Get total count - must include the same JOIN as main query for accurate filtering
        count_query = select(func.count(AuditEvent.id)).select_from(AuditEvent).outerjoin(Module, AuditEvent.module_id == Module.id)
        if where_clauses:
            count_query = count_query.where(and_(*where_clauses))
        total = (await db.execute(count_query)).scalar_one()

        # Apply maximum limit of 10,000 records to prevent excessive data fetching
        MAX_LIMIT = 10000
        query = query.limit(MAX_LIMIT)
        
        results = (await db.execute(query)).all()
        
        # Calculate actual limit returned (min of total and MAX_LIMIT)
        actual_limit = min(total, MAX_LIMIT)

        # Convert row results to dictionaries with only required fields
        # for audit_event, data_change in results:
        # event_dict = AuditEventOut.model_validate(audit_event).model_dump()
        # # Add data_change if it exists
        # if data_change:
        #     event_dict['data_change'] = DataChangeOut.model_validate(data_change)
        # else:
        #     event_dict['data_change'] = None

        event_items = []
        for row in results:
            event_dict = {
                "id": row.id,
                "request_id": row.request_id,
                "occurred_at": row.occurred_at,
                "username": row.username,
                "method": row.method,
                "path": row.path,
                "status_code": row.status_code,
                "duration_ms": row.duration_ms,
                "ip": row.ip,
                "description": row.description,
                "module_id": row.module_id,
                "module_name": row.module_name  # Fetched from database via JOIN
            }
            event_items.append(AuditEventOut(**event_dict))
        
       
        
        return {
            "status": 1,
            "data": AuditEventListOut(
                items=event_items,
                total=total,
                skip=0,
                limit=actual_limit,
                msg=REPORT_DOWNLOADED
            ),
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to fetch audit data",
                status_code=500,
                details=f"Failed to fetch audit data: {str(e)}",
                msg=f"Failed to fetch audit data: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )

async def get_event_by_id(
    request: Request,
    event_id: int,
    db: AsyncSession = Depends(get_db)
):
    # LEFT JOIN with DataChange and Module to get related data change and module name
    from sqlalchemy.orm import outerjoin
    query = select(AuditEvent, DataChange, Module.code.label('module_name')).select_from(
        outerjoin(AuditEvent, DataChange, AuditEvent.id == DataChange.audit_event_id)
    ).outerjoin(Module, AuditEvent.module_id == Module.id).where(AuditEvent.id == event_id)
    
    result = (await db.execute(query)).first()
    if not result:
        return {"status": 1, "data": None,"msg": AUDIT_LOG_NOT_FOUND}
    
    audit_event, data_change, module_name = result
    
    # Convert ORM model to Pydantic schema with data_change and module_name
    event_dict = AuditEventOut.model_validate(audit_event).model_dump()
    if data_change:
        event_dict['data_change'] = DataChangeOut.model_validate(data_change)
    else:
        event_dict['data_change'] = None
    
    # Add module_name from the JOIN
    event_dict['module_name'] = module_name
    
    return {
        "status": 1,
        "data": AuditEventOut(**event_dict),
        "msg": AUDIT_LOG_FETCHED()
    }


async def list_changes(
    request: Request,
    db: AsyncSession = Depends(get_db),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
    entity_name: Optional[str] = Query(default=None),
    entity_pk: Optional[str] = Query(default=None),
    operation: Optional[str] = Query(default=None),
    user_id: Optional[int] = Query(default=None),
    request_id: Optional[str] = Query(default=None),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
):
    where_clauses = []
    if entity_name:
        where_clauses.append(DataChange.entity_name == entity_name)
    if entity_pk:
        where_clauses.append(DataChange.entity_pk == entity_pk)
    if operation:
        where_clauses.append(DataChange.operation == operation)
    if user_id is not None:
        where_clauses.append(DataChange.user_id == user_id)
    if request_id:
        where_clauses.append(DataChange.request_id == request_id)

    start_dt = _parse_dt(start)
    end_dt = _parse_dt(end)
    if start_dt:
        where_clauses.append(DataChange.occurred_at >= start_dt)
    if end_dt:
        where_clauses.append(DataChange.occurred_at <= end_dt)

    query = select(DataChange)
    if where_clauses:
        query = query.where(and_(*where_clauses))
    total_query = select(func.count()).select_from(query.subquery())

    total = (await db.execute(total_query)).scalar_one()

    query = query.order_by(DataChange.occurred_at.desc()).offset(skip).limit(limit)
    rows = (await db.execute(query)).scalars().all()

    # Convert ORM models to Pydantic schemas
    change_items = [DataChangeOut.model_validate(c) for c in rows]
    
    return {
        "status": 1,
        "data": DataChangeListOut(
            items=change_items,
            total=total,
            skip=skip,
            limit=limit
        ),
    }


async def get_change_by_id(
    request: Request,
    change_id: int,
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(select(DataChange).where(DataChange.id == change_id))).scalar_one_or_none()
    if not row:
        return {"status": 1, "data": None}
    
    # Convert ORM model to Pydantic schema
    return {
        "status": 1,
        "data": DataChangeOut.model_validate(row),
    }
