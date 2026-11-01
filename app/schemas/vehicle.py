from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.models.enums import FuelType, TechnicalCondition, VehicleStatus
from app.schemas.common import ORMModel


class VehicleBase(BaseModel):
    make: str = Field(min_length=1, max_length=64)
    model: str = Field(min_length=1, max_length=64)
    year: int = Field(ge=1950, le=2100)
    vin: str = Field(min_length=17, max_length=17)
    license_plate: str = Field(min_length=2, max_length=16)
    fuel_type: FuelType
    technical_condition: TechnicalCondition = TechnicalCondition.GOOD
    status: VehicleStatus = VehicleStatus.AVAILABLE
    mileage: int = Field(default=0, ge=0)
    fuel_consumption: float = Field(default=0.0, ge=0)
    purchase_date: date | None = None
    notes: str | None = None

    @field_validator("vin", "license_plate")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    make: str | None = Field(default=None, min_length=1, max_length=64)
    model: str | None = Field(default=None, min_length=1, max_length=64)
    year: int | None = Field(default=None, ge=1950, le=2100)
    vin: str | None = Field(default=None, min_length=17, max_length=17)
    license_plate: str | None = Field(default=None, min_length=2, max_length=16)
    fuel_type: FuelType | None = None
    technical_condition: TechnicalCondition | None = None
    status: VehicleStatus | None = None
    mileage: int | None = Field(default=None, ge=0)
    fuel_consumption: float | None = Field(default=None, ge=0)
    purchase_date: date | None = None
    notes: str | None = None

    @field_validator("vin", "license_plate")
    @classmethod
    def _upper(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else v


class VehicleOut(ORMModel):
    id: int
    make: str
    model: str
    year: int
    vin: str
    license_plate: str
    fuel_type: FuelType
    technical_condition: TechnicalCondition
    status: VehicleStatus
    mileage: int
    fuel_consumption: float
    purchase_date: date | None
    notes: str | None
