from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import PolicyType
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(128))
    policy_number: Mapped[str] = mapped_column(String(64))
    policy_type: Mapped[PolicyType] = mapped_column(enum_column(PolicyType))
    start_date: Mapped[date]
    end_date: Mapped[date] = mapped_column(index=True)
    cost: Mapped[float] = mapped_column(default=0.0)

    vehicle: Mapped[Vehicle] = relationship(back_populates="insurance_policies")
