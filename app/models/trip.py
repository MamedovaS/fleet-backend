from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import TripStatus
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.driver import Driver
    from app.models.vehicle import Vehicle


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), index=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id", ondelete="CASCADE"), index=True)
    departure_at: Mapped[datetime] = mapped_column(index=True)
    return_at: Mapped[datetime | None]
    route_from: Mapped[str] = mapped_column(String(128))
    route_to: Mapped[str] = mapped_column(String(128))
    purpose: Mapped[str | None] = mapped_column(String(255))
    start_mileage: Mapped[int | None]
    end_mileage: Mapped[int | None]
    status: Mapped[TripStatus] = mapped_column(enum_column(TripStatus), default=TripStatus.PLANNED)

    vehicle: Mapped[Vehicle] = relationship(back_populates="trips")
    driver: Mapped[Driver] = relationship(back_populates="trips")

    # --- GRASP Information Expert: the trip computes its own distance/duration ---
    @property
    def distance_km(self) -> int | None:
        if self.start_mileage is None or self.end_mileage is None:
            return None
        return self.end_mileage - self.start_mileage

    @property
    def duration_hours(self) -> float | None:
        if self.return_at is None:
            return None
        return (self.return_at - self.departure_at).total_seconds() / 3600

    @property
    def route(self) -> str:
        return f"{self.route_from} → {self.route_to}"
