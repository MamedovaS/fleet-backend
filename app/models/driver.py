from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import DriverStatus
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.trip import Trip


class Driver(Base):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(128))
    phone: Mapped[str] = mapped_column(String(32))
    license_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    license_categories: Mapped[str] = mapped_column(String(32))
    license_expiry: Mapped[date]
    experience_years: Mapped[int] = mapped_column(default=0)
    medical_check_date: Mapped[date]
    medical_check_expiry: Mapped[date]
    status: Mapped[DriverStatus] = mapped_column(enum_column(DriverStatus), default=DriverStatus.ACTIVE)

    trips: Mapped[list[Trip]] = relationship(back_populates="driver", cascade="all, delete-orphan")

    # --- GRASP Information Expert: the driver knows whether his documents are valid ---
    @property
    def is_active(self) -> bool:
        return self.status == DriverStatus.ACTIVE

    def license_valid_on(self, day: date) -> bool:
        return self.license_expiry >= day

    def medical_valid_on(self, day: date) -> bool:
        return self.medical_check_expiry >= day
