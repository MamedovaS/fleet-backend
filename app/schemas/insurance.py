from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models.enums import PolicyType
from app.schemas.common import ORMModel, VehicleShort


class InsuranceCreate(BaseModel):
    vehicle_id: int
    provider: str = Field(min_length=1, max_length=128)
    policy_number: str = Field(min_length=1, max_length=64)
    policy_type: PolicyType
    start_date: date
    end_date: date
    cost: float = Field(default=0.0, ge=0)

    @model_validator(mode="after")
    def _check_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must not be earlier than start_date")
        return self


class InsuranceUpdate(BaseModel):
    vehicle_id: int | None = None
    provider: str | None = Field(default=None, min_length=1, max_length=128)
    policy_number: str | None = Field(default=None, min_length=1, max_length=64)
    policy_type: PolicyType | None = None
    start_date: date | None = None
    end_date: date | None = None
    cost: float | None = Field(default=None, ge=0)


class InsuranceOut(ORMModel):
    id: int
    vehicle_id: int
    provider: str
    policy_number: str
    policy_type: PolicyType
    start_date: date
    end_date: date
    cost: float
    vehicle: VehicleShort
