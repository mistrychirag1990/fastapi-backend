from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_
from V1.modules.models.customers import Customers
from V1.modules.models.process import ProcessDetail
from V1.modules.schemas.customers import (
    CustomerIn,
    CustomerOut, 
    CustomerListData
)
from datetime import datetime, timezone
import traceback
from typing import Optional
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    CUSTOMER_CREATED, CUSTOMER_UPDATED, CUSTOMER_DELETED, 
    CUSTOMER_FETCHED, CUSTOMER_LIST_FETCHED, CUSTOMER_NOT_FOUND,
    CLICKED_ADD_CUSTOMER, CLICKED_EDIT_CUSTOMER, CLICKED_DELETE_CUSTOMER
)

def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []
    
    # Add search filter
    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")

    if filters.get('active') is not None:
        filter_parts.append(f"active={filters['active']}")
    
    # Build final message
    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg


async def create_customers(request, customers_data: CustomerIn, db):
    """
    Create a new customer
    """
    try:
        user = request.state.user
        tenant_id = int(user.get('tenant_id'))
        # Check if customer with same email already exists (if email is provided)
        if customers_data.contact_email:
            result = await db.execute(
                select(Customers).where(Customers.contact_email == customers_data.contact_email)
            )
            existing_customers = result.scalar_one_or_none()
            
            if existing_customers:
                raise BadRequestAPIError(
                    message="Customer with this email already exists",
                    msg=f"{CLICKED_ADD_CUSTOMER} but customer with email '{customers_data.contact_email}' already exists"
                )
        
        # Check if customer code already exists (if provided)
        if customers_data.customer_code:
            result = await db.execute(
                select(Customers).where(Customers.customer_code == customers_data.customer_code)
            )
            existing_code = result.scalar_one_or_none()
            
            if existing_code:
                raise BadRequestAPIError(
                    message="Customer with this code already exists",
                    msg=f"{CLICKED_ADD_CUSTOMER} but customer with code '{customers_data.customer_code}' already exists"
                )
        
        # Create new customer using schema method
        customer_dict = customers_data.create_new()
        customer_dict['tenant_id'] = tenant_id
        new_customers = Customers(**customer_dict)
        
        db.add(new_customers)
        await db.commit()
        await db.refresh(new_customers)
        
        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_customers)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Customers",
                entity_pk=str(new_customers.id),
                operation="CREATE",
                before_json=None,
                after_json=after_dict,
                changed_keys=list(after_dict.keys()) if after_dict else None,
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Convert ORM object to Pydantic model
        customers_out = CustomerOut.model_validate(new_customers)
        return {
            "msg": CUSTOMER_CREATED(customer_name=new_customers.name),
            "data": customers_out
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to create customer: {str(e)}",
            msg=f"{CLICKED_ADD_CUSTOMER} but failed to create customer: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_customers_by_id(request, customers_id: int, db):
    """
    Get a customer by ID
    """
    try:
        result = await db.execute(
            select(Customers).where(Customers.id == customers_id)
        )
        customer = result.scalar_one_or_none()
        
        if not customer:
            raise NotFoundAPIError(
                message=f"Customer with id {customers_id} not found",
                msg=CUSTOMER_NOT_FOUND()
            )
        
        # Convert ORM model to Pydantic schema
        customers_out = CustomerOut.model_validate(customer)
        customers_out.msg = CUSTOMER_FETCHED(customer_name=customer.name)
        return customers_out
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to fetch customer data: {str(e)}",
            msg=f"{CUSTOMER_FETCHED()} but failed to fetch customer data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_all_customers(request, db, skip: int = 0, limit: int = 100, search_text: Optional[str] = None, active: Optional[bool] = None):
    """
    Get all customers with optional search and pagination
    """
    try:
        # Build base query with filters
        query = select(Customers)

        if active is not None:
            query = query.where(Customers.is_active == active)
        
        # Build search conditions once
        search_conditions = None
        if search_text:
            search_conditions = (
                (Customers.name.ilike(f"%{search_text}%")) |
                (Customers.customer_code.ilike(f"%{search_text}%")) |
                (Customers.contact_email.ilike(f"%{search_text}%")) |
                (Customers.contact_phone.ilike(f"%{search_text}%"))
            )
            query = query.where(search_conditions)
        
        # Get total count using the same search conditions
        count_query = select(func.count()).select_from(Customers)
        if active is not None:
            count_query = count_query.where(Customers.is_active == active)
        if search_conditions is not None:
            count_query = count_query.where(search_conditions)
        
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()
        
        offset = skip * limit
        
        # Apply pagination and ordering
        query = query.order_by(Customers.created_at.desc()).offset(offset).limit(limit)
        
        result = await db.execute(query)
        customers = result.scalars().all()
        
        # Convert ORM objects to Pydantic models
        customers_data = [CustomerOut.model_validate(customer) for customer in customers]
        
        # Build dynamic message based on applied filters
        dynamic_msg = _build_filter_message(
            CUSTOMER_LIST_FETCHED,
            search=search_text,
            active=active
        )
        
        list_data = CustomerListData(
            customers=customers_data,
            total=total_count,
            skip=skip,
            limit=limit,
            msg = dynamic_msg
        )
        
        
    
        return list_data
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to fetch customers list",
            status_code=500,
            details=f"Failed to fetch customers list: {str(e)}",
            msg=f"{CUSTOMER_LIST_FETCHED} but failed to fetch customers list: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def update_customers(request, customers_id: int, customer_data: CustomerIn, db):
    """
    Update a customer by ID
    """
    try:
        # Find customer
        result = await db.execute(
            select(Customers).where(Customers.id == customers_id)
        )
        customer = result.scalar_one_or_none()
        
        if not customer:
            raise NotFoundAPIError(
                message=f"Customer with id {customers_id} not found",
                msg=CUSTOMER_NOT_FOUND()
            )
        
        # Check if email is being updated and if it already exists
        if customer_data.contact_email and customer_data.contact_email != customer.contact_email:
            email_check = await db.execute(
                select(Customers).where(Customers.contact_email == customer_data.contact_email)
            )
            existing_customer = email_check.scalar_one_or_none()
            if existing_customer:
                raise BadRequestAPIError(
                    message="Customer with this email already exists",
                    msg=f"{CLICKED_EDIT_CUSTOMER} but another customer with email '{customer_data.contact_email}' already exists"
                )
        
        # Check if customer code is being updated and if it already exists
        if customer_data.customer_code and customer_data.customer_code != customer.customer_code:
            code_check = await db.execute(
                select(Customers).where(Customers.customer_code == customer_data.customer_code)
            )
            existing_code = code_check.scalar_one_or_none()
            if existing_code:
                raise BadRequestAPIError(
                    message="Customer with this code already exists",
                    msg=f"{CLICKED_EDIT_CUSTOMER} but another customer with code '{customer_data.customer_code}' already exists"
                )
        
        # Audit: UPDATE - capture before state
        user = request.state.user
        tenant_id = int(user.get('tenant_id'))
        before_dict = serialize_model(customer)
        
        # Get update data using schema method
        update_data = customer_data.update_existing()
        
        # Update the customer attributes
        for key, value in update_data.items():
            setattr(customer, key, value)
        
        await db.commit()
        await db.refresh(customer)
        
        # Audit: UPDATE - capture after state and log
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(customer)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Customers",
                entity_pk=str(customers_id),
                operation="UPDATE",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Convert ORM object to Pydantic model
        customers_out = CustomerOut.model_validate(customer)
        return {
            "msg": CUSTOMER_UPDATED(customer_name=customer.name),
            "data": customers_out
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to update customer: {str(e)}",
            msg=f"{CLICKED_EDIT_CUSTOMER} but failed to update customer: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def delete_customers(request, customers_id: int, db):
    """
    Delete a customer by ID (hard delete - also deletes associated devices due to CASCADE)
    """
    try:
        # Find customer
        result = await db.execute(
            select(Customers).where(Customers.id == customers_id)
        )
        customer = result.scalar_one_or_none()
        
        if not customer:
            raise NotFoundAPIError(
                message=f"Customer with id {customers_id} not found",
                msg=CUSTOMER_NOT_FOUND()
            )
        
        customer_name = customer.name

        # Prevent delete if customer is used in process details
        in_use_result = await db.execute(
            select(func.count()).select_from(ProcessDetail).where(ProcessDetail.customer_id == customers_id)
        )
        in_use_count = in_use_result.scalar_one()
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="Customer is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_CUSTOMER} but cannot delete customer '{customer_name}' because it is used in process details",
                details={"customer_id": customers_id, "customer_name": customer_name}
            )
        
        # BEFORE for audit
        before_dict = serialize_model(customer)
        
        # Hard delete the customer (CASCADE will delete associated devices)
        await db.delete(customer)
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
                entity_name="Customers",
                entity_pk=str(customers_id),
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
            "message": f"Customer deleted successfully",
            "msg": CUSTOMER_DELETED(customer_name=customer_name)
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to delete customer: {str(e)}",
            msg=f"{CLICKED_DELETE_CUSTOMER} but failed to delete customer: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
