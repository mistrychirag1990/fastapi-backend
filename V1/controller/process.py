from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload
from V1.modules.models.process import ProcessDetail, ProcessWeight, ProcessAttachment
from V1.modules.models.vehicles import Vehicles
from V1.modules.models.tenants_and_user import User
from V1.modules.models.customers import Customers
from V1.modules.models.drivers import Drivers
from V1.modules.models.meterials import Materials
from V1.modules.schemas.process import ProcessDetailSortField
from V1.modules.schemas.process import ProcessDetailOut, ProcessDetailIn, ProcessDetailListData
import traceback
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    PROCESS_DETAIL_CREATED, PROCESS_DETAIL_UPDATED, PROCESS_DETAIL_DELETED,
    PROCESS_DETAIL_FETCHED, PROCESS_DETAIL_LIST_FETCHED, PROCESS_DETAIL_NOT_FOUND,
    CLICKED_ADD_PROCESS_DETAIL, CLICKED_EDIT_PROCESS_DETAIL, CLICKED_DELETE_PROCESS_DETAIL
)
from V1.controller.camera_capture import get_image_base64


################################ Helper function ################################
_PROCESS_REMARKS_MAX_LEN = 500

def get_capture_time(capture_time):
    """
    Helper function to handle capture_time logic:
    - If capture_time is None: use current UTC time
    - If capture_time is string: parse from IST format and convert to UTC
    - If capture_time is datetime with time 00:00:00: use current UTC time
    - Otherwise: use the provided capture_time
    """
    if capture_time is None:
        return datetime.now(timezone.utc)
    
    # If it's a string, parse and convert from IST to UTC
    if isinstance(capture_time, str):
        try:
            # Parse the string format "14-Nov-2025 17:22"
            capture_dt = datetime.strptime(capture_time, '%d-%b-%Y %H:%M')
            # Assume it's in Asia/Kolkata timezone
            capture_dt_kolkata = capture_dt.replace(tzinfo=ZoneInfo('Asia/Kolkata'))
            # Convert to UTC
            result = capture_dt_kolkata.astimezone(timezone.utc)
            return result
        except Exception as e:
            # If parsing fails, use current time
            return datetime.now(timezone.utc)
    
    # If it's a datetime object, check if time component is 00:00:00
    if hasattr(capture_time, 'hour'):
        if capture_time.hour == 0 and capture_time.minute == 0 and capture_time.second == 0:
            return datetime.now(timezone.utc)
    
    return capture_time

def format_weight_by_precision(weight_value, device):
    """
    Helper function to format weight values based on device precision.
    If device has precision, formats the weight to that many decimal places as string.
    If device has no precision, returns the original value.
    """
    if weight_value is None or device is None or device.precision is None:
        return weight_value
    
    try:
        precision = int(device.precision)
        formatted_weight = round(weight_value, precision)
        return f"{formatted_weight:.{precision}f}"
    except (ValueError, TypeError):
        return weight_value

################################################################

async def get_process_weight_by_id(request, process_detail_id, weight_id, db):
    """Get a specific process weight by process_detail_id and weight_id with process detail data"""
    try:
        result = await db.execute(
            select(ProcessWeight)
            .join(ProcessWeight.process_detail)
            
            .options(selectinload(ProcessWeight.device))
            .options(selectinload(ProcessWeight.process_detail).selectinload(ProcessDetail.created_user))
            .options(selectinload(ProcessWeight.process_detail).selectinload(ProcessDetail.material))
            .options(selectinload(ProcessWeight.process_detail).selectinload(ProcessDetail.driver))
            .options(selectinload(ProcessWeight.process_detail).selectinload(ProcessDetail.customer))
            .options(selectinload(ProcessWeight.process_detail).selectinload(ProcessDetail.vehicle))
            .where(
                ProcessWeight.process_detail_id == process_detail_id,
                ProcessWeight.id == weight_id
            )
        )
        row = result.one_or_none()
        weight = row[0] if row else None
        if not weight:
            raise NotFoundAPIError(
                message=f"Process weight with id {weight_id} not found for process detail {process_detail_id}"
            )

        pd = weight.process_detail
        # Build weight output with balance_id and sr_no, applying precision formatting
        weight_dict = {
            "id": weight.id,
            "tenant_id": weight.tenant_id,
            "process_detail_id": weight.process_detail_id,
            "device_id": weight.device_id,
            "gross_weight": format_weight_by_precision(weight.gross_weight, weight.device),
            "tare_weight": format_weight_by_precision(weight.tare_weight, weight.device),
            "net_weight": format_weight_by_precision(weight.net_weight, weight.device),
            "uom": weight.uom,
            "capture_time": weight.capture_time,
            "created_at": weight.created_at,
            "updated_at": weight.updated_at,
            "balance_id": weight.device.balance_id if weight.device else None,
            "sr_no": f"0{pd.id}"
        }

        # Build process detail data
        process_detail_dict = {
            "id": pd.id,
            "tenant_id": pd.tenant_id,
            "vehicle_id": pd.vehicle_id,
            "vehicle_no": pd.vehicle.vehicle_no if getattr(pd, 'vehicle', None) else None,
            "created_by_username": pd.created_user.username if getattr(pd, 'created_user', None) else None,
            "material_id": pd.material_id,
            "driver_id": pd.driver_id,
            "customer_id": pd.customer_id,
            "quantity": pd.quantity,
            "remarks": pd.remarks,
            "created_at": pd.created_at,
            "updated_at": pd.updated_at,
            "sr_no": f"0{pd.id}",
            "material_code": pd.material.material_code if pd.material else None,
            "material_name": pd.material.name if pd.material else None,
            "driver_code": pd.driver.driver_code if pd.driver else None,
            "driver_name": pd.driver.name if pd.driver else None,
            "customer_code": pd.customer.customer_code if pd.customer else None,
            "customer_name": pd.customer.name if pd.customer else None
        }

        from V1.modules.schemas.process import ProcessWeightOut
        weight_out = ProcessWeightOut.model_validate(weight_dict)
        
        return {
            "msg": "Clicked on process weight and viewed weight details",
            "weight": weight_out,
            "process_detail": process_detail_dict
        }

    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to fetch process weight data",
            status_code=500,
            details=f"Failed to fetch process weight data: {str(e)}",
            msg=f"Failed to fetch process weight data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_process_detail_by_id(request, process_detail_id, db):
    """Get a process detail by ID with related weights"""
    try:
        result = await db.execute(
            select(ProcessDetail)
            .options(selectinload(ProcessDetail.process_weights).selectinload(ProcessWeight.device))
            .options(selectinload(ProcessDetail.attachments))
            .options(selectinload(ProcessDetail.created_user))
            .options(selectinload(ProcessDetail.material))
            .options(selectinload(ProcessDetail.driver))
            .options(selectinload(ProcessDetail.customer))
            .options(selectinload(ProcessDetail.vehicle))
            .where(ProcessDetail.id == process_detail_id)
        )
        row = result.one_or_none()
        process_detail = row[0] if row else None
        if not process_detail:
            raise NotFoundAPIError(
                message=f"Process detail with id {process_detail_id} not found"
            )

        # Build output with related data including balance_id and sr_no for each weight, applying precision formatting
        process_weights_with_balance = []
        for weight in process_detail.process_weights:
            weight_dict = {
                "id": weight.id,
                "tenant_id": weight.tenant_id,
                "process_detail_id": weight.process_detail_id,
                "device_id": weight.device_id,
                "gross_weight": format_weight_by_precision(weight.gross_weight, weight.device),
                "tare_weight": format_weight_by_precision(weight.tare_weight, weight.device),
                "net_weight": format_weight_by_precision(weight.net_weight, weight.device),
                "uom": weight.uom,
                "capture_time": weight.capture_time,
                "created_at": weight.created_at,
                "updated_at": weight.updated_at,
                "balance_id": weight.device.balance_id if weight.device else None,
                "sr_no": f"TCK-0{process_detail.id}"
            }
            process_weights_with_balance.append(weight_dict)
        
        process_detail_dict = {
            "id": process_detail.id,
            "tenant_id": process_detail.tenant_id,
            "vehicle_id": process_detail.vehicle_id,
            "vehicle_no": process_detail.vehicle.vehicle_no if getattr(process_detail, 'vehicle', None) else None,
            "created_by_username": process_detail.created_user.username if getattr(process_detail, 'created_user', None) else None,
            "material_id": process_detail.material_id,
            "driver_id": process_detail.driver_id,
            "customer_id": process_detail.customer_id,
            "quantity": process_detail.quantity,
            "remarks": process_detail.remarks,
            "created_at": process_detail.created_at,
            "updated_at": process_detail.updated_at,
            "sr_no": f"TCK-0{process_detail.id}",
            "material_code": process_detail.material.material_code if process_detail.material else None,
            "material_name": process_detail.material.name if process_detail.material else None,
            "driver_code": process_detail.driver.driver_code if process_detail.driver else None,
            "driver_name": process_detail.driver.name if process_detail.driver else None,
            "customer_code": process_detail.customer.customer_code if process_detail.customer else None,
            "customer_name": process_detail.customer.name if process_detail.customer else None,
            "process_weights": process_weights_with_balance,
            "process_attachment": [await get_image_base64(request, attachment.file_path) for attachment in getattr(process_detail, 'attachments', [])]
        }

        process_detail_out = ProcessDetailOut.model_validate(process_detail_dict)
        process_detail_out.msg = PROCESS_DETAIL_FETCHED(sr_no=process_detail_out.sr_no)
        return process_detail_out

    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="Failed to fetch process detail data",
            status_code=500,
            details=f"Failed to fetch process detail data: {str(e)}",
            msg=f"{PROCESS_DETAIL_FETCHED()} but failed to fetch process detail data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )




def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []

    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")

    if filters.get('sort_by'):
        direction = 'ascending' if filters.get('ascending') else 'descending'
        filter_parts.append(f"sorted by {filters['sort_by']} ({direction})")

    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg


async def get_process_details(request, db, skip, limit, sort_by, ascending, search_text):
    try:
        offset = skip * limit

        query = (
            select(ProcessDetail)
           
            .options(
                selectinload(ProcessDetail.process_weights).selectinload(ProcessWeight.device),
                selectinload(ProcessDetail.created_user),
                selectinload(ProcessDetail.material),
                selectinload(ProcessDetail.driver),
                selectinload(ProcessDetail.customer),
                selectinload(ProcessDetail.vehicle),
                selectinload(ProcessDetail.attachments)
            )
        )

        if search_text:
            query = query.join(ProcessDetail.material, isouter=True).join(
                ProcessDetail.driver, isouter=True
            ).join(ProcessDetail.customer, isouter=True).join(ProcessDetail.vehicle, isouter=True).where(or_(
                ProcessDetail.remarks.ilike(f"%{search_text}%"),
                Vehicles.vehicle_no.ilike(f"%{search_text}%"),
                ProcessDetail.material.has(material_code=search_text),
                ProcessDetail.driver.has(driver_code=search_text),
                ProcessDetail.customer.has(customer_code=search_text)
            ))

        if sort_by:
            sort_column_map = {
                ProcessDetailSortField.ID: ProcessDetail.id,
                ProcessDetailSortField.SR_NO: ProcessDetail.id,
                ProcessDetailSortField.VEHICLE_NO: Vehicles.vehicle_no,
                ProcessDetailSortField.MATERIAL_ID: ProcessDetail.material_id,
                ProcessDetailSortField.DRIVER_ID: ProcessDetail.driver_id,
                ProcessDetailSortField.CUSTOMER_ID: ProcessDetail.customer_id,
                ProcessDetailSortField.QUANTITY: ProcessDetail.quantity,
                ProcessDetailSortField.CREATED_AT: ProcessDetail.created_at,
                ProcessDetailSortField.UPDATED_AT: ProcessDetail.updated_at,
                ProcessDetailSortField.CREATED_BY_USERNAME: User.username,
                ProcessDetailSortField.CUSTOMER_NAME: Customers.name,
                ProcessDetailSortField.DRIVER_NAME: Drivers.name,
                ProcessDetailSortField.MATERIAL_NAME: Materials.name,
            }

            if sort_by in (
                ProcessDetailSortField.CREATED_BY_USERNAME,
                ProcessDetailSortField.VEHICLE_NO,
                ProcessDetailSortField.CUSTOMER_NAME,
                ProcessDetailSortField.DRIVER_NAME,
                ProcessDetailSortField.MATERIAL_NAME,
            ):
                query = (
                    query
                    .outerjoin(User, ProcessDetail.created_by == User.id)
                    .outerjoin(Vehicles, ProcessDetail.vehicle_id == Vehicles.id)
                    .outerjoin(Customers, ProcessDetail.customer_id == Customers.id)
                    .outerjoin(Drivers, ProcessDetail.driver_id == Drivers.id)
                    .outerjoin(Materials, ProcessDetail.material_id == Materials.id)
                )

            sort_column = sort_column_map.get(sort_by, ProcessDetail.updated_at)
            if ascending:
                query = query.order_by(sort_column.asc().nullslast())
            else:
                query = query.order_by(sort_column.desc().nullslast())

        count_query = select(func.count()).select_from(query.subquery())
        result_count = await db.execute(count_query)
        total_count = result_count.scalar_one()

        query = query.offset(offset).limit(limit)

        result = await db.execute(query)
        rows = result.all()

        process_detail_outs = []
        for row in rows:
            pd = row[0]
            # Build process weights with balance_id and sr_no, applying precision formatting
            process_weights_with_balance = []
            for weight in pd.process_weights:
                weight_dict = {
                    "id": weight.id,
                    "tenant_id": weight.tenant_id,
                    "process_detail_id": weight.process_detail_id,
                    "device_id": weight.device_id,
                    "gross_weight": format_weight_by_precision(weight.gross_weight, weight.device),
                    "tare_weight": format_weight_by_precision(weight.tare_weight, weight.device),
                    "net_weight": format_weight_by_precision(weight.net_weight, weight.device),
                    "uom": weight.uom,
                    "capture_time": weight.capture_time,
                    "created_at": weight.created_at,
                    "updated_at": weight.updated_at,
                    "balance_id": weight.device.balance_id if weight.device else None,
                    "sr_no": f"0{pd.id}"
                }
                process_weights_with_balance.append(weight_dict)
            
            pd_dict = {
                "id": pd.id,
                "tenant_id": pd.tenant_id,
                "vehicle_id": pd.vehicle_id,
                "vehicle_no": pd.vehicle.vehicle_no if getattr(pd, 'vehicle', None) else None,
                "created_by_username": pd.created_user.username if getattr(pd, 'created_user', None) else None,
                "material_id": pd.material_id,
                "driver_id": pd.driver_id,
                "customer_id": pd.customer_id,
                "quantity": pd.quantity,
                "remarks": pd.remarks,
                "created_at": pd.created_at,
                "updated_at": pd.updated_at,
                "sr_no": f"0{pd.id}",
                "material_code": pd.material.material_code if pd.material else None,
                "material_name": pd.material.name if pd.material else None,
                "driver_code": pd.driver.driver_code if pd.driver else None,
                "driver_name": pd.driver.name if pd.driver else None,
                "customer_code": pd.customer.customer_code if pd.customer else None,
                "customer_name": pd.customer.name if pd.customer else None,
                "process_weights": process_weights_with_balance,
                "process_attachment": [attachment.file_path for attachment in getattr(pd, 'attachments', [])]
            }
            process_detail_outs.append(ProcessDetailOut.model_validate(pd_dict))

        response = ProcessDetailListData(
            process_details=process_detail_outs,
            total=total_count,
            skip=skip,
            limit=limit,
            msg=_build_filter_message(
                PROCESS_DETAIL_LIST_FETCHED,
                search=search_text,
                sort_by=sort_by.value if sort_by else None,
                ascending=ascending
            )
        )

        return response
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="Failed to fetch process details data",
            status_code=500,
            details=f"Failed to fetch process details data: {str(e)}",
            msg=f"{PROCESS_DETAIL_LIST_FETCHED} but failed to fetch process details data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def create_process_detail(request, process_data: ProcessDetailIn, db):
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        tenant_id = int(user.get("tenant_id"))

        if process_data.remarks is not None and len(process_data.remarks) > _PROCESS_REMARKS_MAX_LEN:
            raise BadRequestAPIError(
                message="Remarks too long",
                msg=f"Remarks must be at most {_PROCESS_REMARKS_MAX_LEN} characters",
                error_code="REMARKS_TOO_LONG"
            )

        process_detail_data = process_data.create_new()
        new_process_detail = ProcessDetail(**process_detail_data)
        new_process_detail.created_by = user_id
        new_process_detail.updated_by = user_id
        new_process_detail.tenant_id = tenant_id

        db.add(new_process_detail)
        await db.flush()

        if process_data.process_weights:
            for weight_data in process_data.process_weights:
                weight_dict = weight_data.create_new()
                new_weight = ProcessWeight(**weight_dict)
                new_weight.tenant_id = tenant_id
                new_weight.process_detail_id = new_process_detail.id
                new_weight.created_by = user_id
                new_weight.updated_by = user_id
                new_weight.capture_time = get_capture_time(weight_data.capture_time)
                print(new_weight)
                db.add(new_weight)

        # Handle attachments
        if process_data.process_attachment:
            for attachment_path in process_data.process_attachment:
                # Extract file name from path
                file_name = attachment_path.split('/')[-1] if '/' in attachment_path else attachment_path
                file_type = file_name.split('.')[-1].lower() if '.' in file_name else 'unknown'
                
                new_attachment = ProcessAttachment(
                    process_detail_id=new_process_detail.id,
                    file_path=attachment_path,
                    file_name=file_name,
                    file_type=file_type
                )
                db.add(new_attachment)

        await db.commit()
        await db.refresh(new_process_detail)

        process_detail_out = await get_process_detail_by_id(request, new_process_detail.id, db)
        return {"msg": PROCESS_DETAIL_CREATED(sr_no=getattr(process_detail_out, 'sr_no', None)), "data": process_detail_out}
    except Exception as e:
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError)):
            raise e
        raise APIError(
            message="Failed to create process detail",
            status_code=500,
            details=f"Failed to create process detail: {str(e)}",
            msg=f"{CLICKED_ADD_PROCESS_DETAIL} but failed to create process detail: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def update_process_detail(request, id: int, process_data: ProcessDetailIn, db):
    try:
        user = request.state.user
        user_id = int(user.get("sub"))

        if process_data.remarks is not None and len(process_data.remarks) > _PROCESS_REMARKS_MAX_LEN:
            raise BadRequestAPIError(
                message="Remarks too long",
                msg=f"Remarks must be at most {_PROCESS_REMARKS_MAX_LEN} characters",
                error_code="REMARKS_TOO_LONG"
            )

        existing_process = await db.execute(select(ProcessDetail).where(ProcessDetail.id == id))
        process_detail = existing_process.scalar_one_or_none()
        if not process_detail:
            raise NotFoundAPIError(
                message=f"Process detail with id {id} not found",
                msg=PROCESS_DETAIL_NOT_FOUND(),
                error_code="PROCESS_DETAIL_NOT_FOUND"
            )

        update_data = process_data.update_existing()
        update_data["updated_by"] = user_id

        for key, value in update_data.items():
            setattr(process_detail, key, value)

        if process_data.process_weights is not None:
            await db.execute(
                select(ProcessWeight).where(ProcessWeight.process_detail_id == id)
            )
            existing_weights = await db.execute(
                select(ProcessWeight).where(ProcessWeight.process_detail_id == id)
            )
            for weight in existing_weights.scalars().all():
                await db.delete(weight)

            for weight_data in process_data.process_weights:
                weight_dict = weight_data.create_new()
                new_weight = ProcessWeight(**weight_dict)
                new_weight.tenant_id = process_detail.tenant_id
                new_weight.process_detail_id = process_detail.id
                new_weight.created_by = user_id
                new_weight.updated_by = user_id
                new_weight.capture_time = get_capture_time(weight_data.capture_time)
                db.add(new_weight)

        # Handle attachments
        if process_data.process_attachment is not None:
            # Delete existing attachments
            existing_attachments = await db.execute(
                select(ProcessAttachment).where(ProcessAttachment.process_detail_id == id)
            )
            for attachment in existing_attachments.scalars().all():
                await db.delete(attachment)

            # Add new attachments
            for attachment_path in process_data.process_attachment:
                # Extract file name from path
                file_name = attachment_path.split('/')[-1] if '/' in attachment_path else attachment_path
                file_type = file_name.split('.')[-1].lower() if '.' in file_name else 'unknown'
                
                new_attachment = ProcessAttachment(
                    process_detail_id=process_detail.id,
                    file_path=attachment_path,
                    file_name=file_name,
                    file_type=file_type
                )
                db.add(new_attachment)

        await db.commit()
        await db.refresh(process_detail)

        process_detail_out = await get_process_detail_by_id(request, process_detail.id, db)
        return {"msg": PROCESS_DETAIL_UPDATED(sr_no=getattr(process_detail_out, 'sr_no', None)), "data": process_detail_out}
    except Exception as e:
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError)):
            raise e
        raise APIError(
            message="Failed to update process detail",
            status_code=500,
            details=f"Failed to update process detail: {str(e)}",
            msg=f"{CLICKED_EDIT_PROCESS_DETAIL} but failed to update process detail: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def delete_process_detail(request, id: int, db):
    try:
        existing_process = await db.execute(select(ProcessDetail).where(ProcessDetail.id == id))
        process_detail = existing_process.scalar_one_or_none()
        if not process_detail:
            raise NotFoundAPIError(
                message=f"Process detail with id {id} not found",
                msg=PROCESS_DETAIL_NOT_FOUND(),
                error_code="PROCESS_DETAIL_NOT_FOUND"
            )

        sr_no = f"TCK-D0{process_detail.id}"

        # BEFORE for audit
        before_dict = serialize_model(process_detail)

        # Delete related process weights first
        existing_weights = await db.execute(
            select(ProcessWeight).where(ProcessWeight.process_detail_id == id)
        )
        for weight in existing_weights.scalars().all():
            await db.delete(weight)

        # Delete related attachments first
        existing_attachments = await db.execute(
            select(ProcessAttachment).where(ProcessAttachment.process_detail_id == id)
        )
        for attachment in existing_attachments.scalars().all():
            await db.delete(attachment)

        # Now delete the process detail
        await db.delete(process_detail)
        await db.commit()

        # Audit: DELETE
        try:
            actor = getattr(request.state, 'user', {}) or {}
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=int(actor.get('tenant_id')) if actor.get('tenant_id') else None,
                user_id=int(actor.get("sub")) if actor.get("sub") else None,
                username=actor.get("username"),
                entity_name="ProcessDetail",
                entity_pk=str(id),
                operation="DELETE",
                before_json=before_dict,
                after_json=None,
                changed_keys=list(before_dict.keys()) if before_dict else None,
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass

        return {
            "message": "Process detail deleted successfully",
            "msg": PROCESS_DETAIL_DELETED(sr_no=sr_no)
        }
    except Exception as e:
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError)):
            raise e
        raise APIError(
            message="Failed to delete process detail",
            status_code=500,
            details=f"Failed to delete process detail: {str(e)}",
            msg=f"{CLICKED_DELETE_PROCESS_DETAIL} but failed to delete process detail: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
