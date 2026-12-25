from datetime import date

from pydantic import BaseModel, Field

from app.models.enums import DriverStatus
from app.schemas.common import ORMModel


class DriverCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=128)
    phone: str = Field(min_length=3, max_length=32)
    license_number: str = Field(min_length=3, max_length=32)
    license_categories: str = Field(min_length=1, max_length=32)
    license_expiry: date
    experience_years: int = Field(default=0, ge=0, le=80)
    medical_check_date: date
    medical_check_expiry: date
    status: DriverStatus = DriverStatus.ACTIVE


class DriverUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=128)
    phone: str | None = Field(default=None, min_length=3, max_length=32)
    license_number: str | None = Field(default=None, min_length=3, max_length=32)
    license_categories: str | None = Field(default=None, min_length=1, max_length=32)
    license_expiry: date | None = None
    experience_years: int | None = Field(default=None, ge=0, le=80)
    medical_check_date: date | None = None
    medical_check_expiry: date | None = None
    status: DriverStatus | None = None


class DriverOut(ORMModel):
    id: int
    full_name: str
    phone: str
    license_number: str
    license_categories: str
    license_expiry: date
    experience_years: int
    medical_check_date: date
    medical_check_expiry: date
    status: DriverStatus
