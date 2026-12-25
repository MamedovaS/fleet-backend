from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import FuelType, TechnicalCondition, VehicleStatus
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.expense import Expense
    from app.models.insurance import InsurancePolicy
    from app.models.maintenance import MaintenanceRecord
    from app.models.trip import Trip


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    make: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(64))
    year: Mapped[int]
    vin: Mapped[str] = mapped_column(String(17), unique=True, index=True)
    license_plate: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    fuel_type: Mapped[FuelType] = mapped_column(enum_column(FuelType))
    technical_condition: Mapped[TechnicalCondition] = mapped_column(
        enum_column(TechnicalCondition), default=TechnicalCondition.GOOD
    )
    status: Mapped[VehicleStatus] = mapped_column(
        enum_column(VehicleStatus), default=VehicleStatus.AVAILABLE
    )
    mileage: Mapped[int] = mapped_column(default=0)
    fuel_consumption: Mapped[float] = mapped_column(default=0.0)
    purchase_date: Mapped[date | None]
    notes: Mapped[str | None] = mapped_column(Text)

    trips: Mapped[list[Trip]] = relationship(back_populates="vehicle", cascade="all, delete-orphan")
    maintenance_records: Mapped[list[MaintenanceRecord]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )
    expenses: Mapped[list[Expense]] = relationship(back_populates="vehicle", cascade="all, delete-orphan")
    insurance_policies: Mapped[list[InsurancePolicy]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )

    # --- GRASP Information Expert: the vehicle knows its own availability rules ---
    @property
    def display_name(self) -> str:
        return f"{self.make} {self.model} ({self.license_plate})"

    @property
    def is_operational(self) -> bool:
        return self.status not in (VehicleStatus.DECOMMISSIONED, VehicleStatus.MAINTENANCE)
