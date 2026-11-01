import datetime as dt

from pydantic import BaseModel, Field

from app.models.enums import ExpenseCategory
from app.schemas.common import ORMModel, VehicleShort


class ExpenseCreate(BaseModel):
    vehicle_id: int
    category: ExpenseCategory
    amount: float = Field(gt=0)
    date: dt.date
    description: str | None = Field(default=None, max_length=255)
    liters: float | None = Field(default=None, gt=0)
    odometer: int | None = Field(default=None, ge=0)


class ExpenseUpdate(BaseModel):
    vehicle_id: int | None = None
    category: ExpenseCategory | None = None
    amount: float | None = Field(default=None, gt=0)
    date: dt.date | None = None
    description: str | None = Field(default=None, max_length=255)
    liters: float | None = Field(default=None, gt=0)
    odometer: int | None = Field(default=None, ge=0)


class ExpenseOut(ORMModel):
    id: int
    vehicle_id: int
    category: ExpenseCategory
    amount: float
    date: dt.date
    description: str | None
    liters: float | None
    odometer: int | None
    vehicle: VehicleShort
