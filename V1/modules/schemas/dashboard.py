from pydantic import BaseModel
from typing import Optional


class DashboardCountsOut(BaseModel):
    material_count: int
    customer_count: int
    device_count: int
    vehicle_count: int
    process_count: int
    process_weight_count: int
    msg: Optional[str] = None

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
