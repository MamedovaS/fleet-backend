from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import NotificationType, Severity
from app.schemas.common import ORMModel
from app.schemas.expense import ExpenseOut
from app.schemas.insurance import InsuranceOut
from app.schemas.maintenance import MaintenanceOut
from app.schemas.trip import TripOut
from app.schemas.vehicle import VehicleOut


class NotificationOut(ORMModel):
    id: int
    type: NotificationType
    severity: Severity
    title: str
    message: str
    entity_type: str
    entity_id: int
    due_date: date | None
    is_read: bool
    created_at: datetime


class SettingsOut(BaseModel):
    maintenance_interval_km: int = 10000
    maintenance_reminder_days: int = 14
    insurance_reminder_days: int = 30
    license_reminder_days: int = 30
    medical_reminder_days: int = 30


class SettingsUpdate(BaseModel):
    maintenance_interval_km: int | None = Field(default=None, ge=100)
    maintenance_reminder_days: int | None = Field(default=None, ge=0, le=365)
    insurance_reminder_days: int | None = Field(default=None, ge=0, le=365)
    license_reminder_days: int | None = Field(default=None, ge=0, le=365)
    medical_reminder_days: int | None = Field(default=None, ge=0, le=365)


class VehicleHistoryOut(BaseModel):
    vehicle: VehicleOut
    trips: list[TripOut]
    maintenance: list[MaintenanceOut]
    expenses: list[ExpenseOut]
    insurance: list[InsuranceOut]


class DashboardOut(BaseModel):
    vehicles_total: int
    vehicles_by_status: dict[str, int]
    drivers_active: int
    trips_in_progress: int
    trips_this_month: int
    expenses_this_month: float
    unread_notifications: int
    upcoming_maintenance: list[MaintenanceOut]
