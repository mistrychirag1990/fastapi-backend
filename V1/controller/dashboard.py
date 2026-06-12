from sqlalchemy import select, func
from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
import traceback

from V1.modules.models.meterials import Materials
from V1.modules.models.customers import Customers
from V1.modules.models.device import Device
from V1.modules.models.vehicles import Vehicles
from V1.modules.models.process import ProcessDetail, ProcessWeight
from V1.modules.schemas.dashboard import DashboardCountsOut


async def get_dashboard_counts(request, db):
    try:
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))

        material_count_q = select(func.count()).select_from(Materials).where(Materials.tenant_id == tenant_id)
        customer_count_q = select(func.count()).select_from(Customers).where(Customers.tenant_id == tenant_id)
        device_count_q = select(func.count()).select_from(Device).where(Device.tenant_id == tenant_id)
        vehicle_count_q = select(func.count()).select_from(Vehicles).where(Vehicles.tenant_id == tenant_id)
        process_count_q = select(func.count()).select_from(ProcessDetail).where(ProcessDetail.tenant_id == tenant_id)
        process_weight_count_q = select(func.count()).select_from(ProcessWeight).where(ProcessWeight.tenant_id == tenant_id)

        material_count = (await db.execute(material_count_q)).scalar_one()
        customer_count = (await db.execute(customer_count_q)).scalar_one()
        device_count = (await db.execute(device_count_q)).scalar_one()
        vehicle_count = (await db.execute(vehicle_count_q)).scalar_one()
        process_count = (await db.execute(process_count_q)).scalar_one()
        process_weight_count = (await db.execute(process_weight_count_q)).scalar_one()

        return DashboardCountsOut(
            material_count=material_count,
            customer_count=customer_count,
            device_count=device_count,
            vehicle_count=vehicle_count,
            process_count=process_count,
            process_weight_count=process_weight_count,
            msg="Dashboard data fetched"
        )
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to fetch dashboard counts: {str(e)}",
            msg=f"Failed to fetch dashboard counts: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
