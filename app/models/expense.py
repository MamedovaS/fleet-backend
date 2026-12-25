from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ExpenseCategory
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), index=True)
    category: Mapped[ExpenseCategory] = mapped_column(enum_column(ExpenseCategory), index=True)
    amount: Mapped[float]
    date: Mapped[dt.date] = mapped_column(index=True)
    description: Mapped[str | None] = mapped_column(String(255))
    liters: Mapped[float | None]
    odometer: Mapped[int | None]

    vehicle: Mapped[Vehicle] = relationship(back_populates="expenses")
