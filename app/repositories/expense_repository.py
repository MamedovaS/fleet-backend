from datetime import date

from sqlalchemy import func, select

from app.models import Expense
from app.models.enums import ExpenseCategory
from app.repositories.base import BaseRepository


class ExpenseRepository(BaseRepository[Expense]):
    model = Expense

    def filter(
        self,
        category: ExpenseCategory | None = None,
        vehicle_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Expense]:
        stmt = (
            self.query()
            .where_eq(Expense.category, category)
            .where_eq(Expense.vehicle_id, vehicle_id)
            .date_range(Expense.date, date_from, date_to)
            .order_by(Expense.date.desc(), Expense.id.desc())
            .build()
        )
        return self.list(stmt)

    def total_between(self, date_from: date, date_to: date) -> float:
        stmt = select(func.coalesce(func.sum(Expense.amount), 0.0)).where(
            Expense.date >= date_from, Expense.date <= date_to
        )
        return float(self.session.scalar(stmt) or 0.0)
