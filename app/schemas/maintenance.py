from datetime import date

from pydantic import BaseModel, Field

from app.models.enums import MaintenanceStatus, MaintenanceType
from app.schemas.common import ORMModel, VehicleShort


class MaintenanceCreate(BaseModel):
    vehicle_id: int
    type: MaintenanceType
    description: str | None = None
    scheduled_date: date
    completed_date: date | None = None
    mileage_at_service: int | None = Field(default=None, ge=0)
    cost: float = Field(default=0.0, ge=0)
    status: MaintenanceStatus = MaintenanceStatus.SCHEDULED
    service_provider: str | None = Field(default=None, max_length=128)


class MaintenanceUpdate(BaseModel):
    vehicle_id: int | None = None
    type: MaintenanceType | None = None
    description: str | None = None
    scheduled_date: date | None = None
    completed_date: date | None = None
    mileage_at_service: int | None = Field(default=None, ge=0)
    cost: float | None = Field(default=None, ge=0)
    status: MaintenanceStatus | None = None
    service_provider: str | None = Field(default=None, max_length=128)


class MaintenanceComplete(BaseModel):
    completed_date: date | None = None
    cost: float | None = Field(default=None, ge=0)
    mileage_at_service: int | None = Field(default=None, ge=0)


class MaintenanceOut(ORMModel):
    id: int
    vehicle_id: int
    type: MaintenanceType
    description: str | None
    scheduled_date: date
    completed_date: date | None
    mileage_at_service: int | None
    cost: float
    status: MaintenanceStatus
    service_provider: str | None
    vehicle: VehicleShort
