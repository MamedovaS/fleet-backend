"""Fluent filter builder for list endpoints.

Pattern: **Builder** — ``QueryBuilder`` assembles a SQLAlchemy ``Select`` step by step
(equality filters, text search, date ranges, ordering). Every step silently ignores
``None`` values, so repositories can pass optional query parameters straight through
without a cascade of ``if`` statements. ``build()`` returns the finished product.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import InstrumentedAttribute

T = TypeVar("T")


class QueryBuilder(Generic[T]):
    def __init__(self, model: type[T]):
        self._model = model
        self._stmt: Select = select(model)

    def where_eq(self, column: InstrumentedAttribute, value: Any) -> QueryBuilder[T]:
        if value is not None:
            self._stmt = self._stmt.where(column == value)
        return self

    def where_true(self, condition: Any, enabled: bool = True) -> QueryBuilder[T]:
        if enabled:
            self._stmt = self._stmt.where(condition)
        return self

    def search(self, columns: list[InstrumentedAttribute], term: str | None) -> QueryBuilder[T]:
        if term:
            pattern = f"%{term.strip()}%"
            self._stmt = self._stmt.where(or_(*(col.ilike(pattern) for col in columns)))
        return self

    def date_range(
        self, column: InstrumentedAttribute, date_from: date | None, date_to: date | None
    ) -> QueryBuilder[T]:
        """Inclusive range; works for both ``Date`` and ``DateTime`` columns."""
        is_datetime = getattr(column.type, "python_type", None) is datetime
        if date_from is not None:
            lower = datetime.combine(date_from, time.min) if is_datetime else date_from
            self._stmt = self._stmt.where(column >= lower)
        if date_to is not None:
            if is_datetime:
                self._stmt = self._stmt.where(column < datetime.combine(date_to + timedelta(days=1), time.min))
            else:
                self._stmt = self._stmt.where(column <= date_to)
        return self

    def order_by(self, *clauses: Any) -> QueryBuilder[T]:
        self._stmt = self._stmt.order_by(*clauses)
        return self

    def limit(self, n: int | None) -> QueryBuilder[T]:
        if n is not None:
            self._stmt = self._stmt.limit(n)
        return self

    def build(self) -> Select:
        return self._stmt
