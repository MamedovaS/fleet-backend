from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import TripStatus
from app.schemas.common import DriverShort, ORMModel, VehicleShort


class TripCreate(BaseModel):
    vehicle_id: int
    driver_id: int
    departure_at: datetime
    route_from: str = Field(min_length=1, max_length=128)
    route_to: str = Field(min_length=1, max_length=128)
    purpose: str | None = Field(default=None, max_length=255)


class TripUpdate(BaseModel):
    vehicle_id: int | None = None
    driver_id: int | None = None
    departure_at: datetime | None = None
    return_at: datetime | None = None
    route_from: str | None = Field(default=None, min_length=1, max_length=128)
    route_to: str | None = Field(default=None, min_length=1, max_length=128)
    purpose: str | None = Field(default=None, max_length=255)


class TripComplete(BaseModel):
    end_mileage: int = Field(ge=0)
    return_at: datetime | None = None


class TripOut(ORMModel):
    id: int
    vehicle_id: int
    driver_id: int
    departure_at: datetime
    return_at: datetime | None
    route_from: str
    route_to: str
    purpose: str | None
    start_mileage: int | None
    end_mileage: int | None
    distance_km: int | None
    status: TripStatus
    vehicle: VehicleShort
    driver: DriverShort
