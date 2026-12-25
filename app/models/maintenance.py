from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import MaintenanceStatus, MaintenanceType
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), index=True)
    type: Mapped[MaintenanceType] = mapped_column(enum_column(MaintenanceType))
    description: Mapped[str | None] = mapped_column(Text)
    scheduled_date: Mapped[date]
    completed_date: Mapped[date | None]
    mileage_at_service: Mapped[int | None]
    cost: Mapped[float] = mapped_column(default=0.0)
    status: Mapped[MaintenanceStatus] = mapped_column(
        enum_column(MaintenanceStatus), default=MaintenanceStatus.SCHEDULED
    )
    service_provider: Mapped[str | None] = mapped_column(String(128))

    vehicle: Mapped[Vehicle] = relationship(back_populates="maintenance_records")
