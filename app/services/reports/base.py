"""Report skeleton.

Pattern: **Template Method** — ``BaseReport.generate()`` fixes the algorithm of every
report: resolve the period -> collect raw data -> aggregate rows -> build the summary
-> assemble the result. Subclasses override only the variable steps
(``collect``, ``aggregate``, ``summarize``) and optionally ``csv_tables``.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError

DEFAULT_PERIOD_DAYS = 30


@dataclass(frozen=True)
class Period:
    date_from: date
    date_to: date

    @property
    def start(self) -> datetime:
        return datetime.combine(self.date_from, time.min)

    @property
    def end(self) -> datetime:
        """Exclusive upper bound (midnight after ``date_to``)."""
        return datetime.combine(self.date_to + timedelta(days=1), time.min)

    @property
    def days(self) -> int:
        return (self.date_to - self.date_from).days + 1

    @property
    def hours(self) -> float:
        return self.days * 24.0

    def iter_days(self):
        for i in range(self.days):
            yield self.date_from + timedelta(days=i)

    def as_dict(self) -> dict[str, str]:
        return {"date_from": self.date_from.isoformat(), "date_to": self.date_to.isoformat()}


Table = tuple[str, list[dict[str, Any]]]


class BaseReport(ABC):
    name: str = "report"
    title: str = "Звіт"

    def __init__(self, session: Session):
        self.session = session

    # ---- template method --------------------------------------------------
    def generate(self, date_from: date | None = None, date_to: date | None = None) -> dict[str, Any]:
        period = self.resolve_period(date_from, date_to)
        data = self.collect(period)
        sections = self.aggregate(data, period)
        summary = self.summarize(data, sections, period)
        return self.build_result(period, sections, summary)

    # ---- fixed steps ------------------------------------------------------
    def resolve_period(self, date_from: date | None, date_to: date | None) -> Period:
        date_to = date_to or date.today()
        date_from = date_from or (date_to - timedelta(days=DEFAULT_PERIOD_DAYS - 1))
        if date_from > date_to:
            raise BadRequestError("Дата початку періоду не може бути пізніше дати завершення")
        return Period(date_from, date_to)

    def build_result(self, period: Period, sections: dict[str, Any], summary: dict[str, Any]) -> dict[str, Any]:
        return {"period": period.as_dict(), **sections, "summary": summary}

    # ---- variable steps (primitive operations) ----------------------------
    @abstractmethod
    def collect(self, period: Period) -> Any: ...

    @abstractmethod
    def aggregate(self, data: Any, period: Period) -> dict[str, Any]: ...

    @abstractmethod
    def summarize(self, data: Any, sections: dict[str, Any], period: Period) -> dict[str, Any]: ...

    # ---- hook -------------------------------------------------------------
    def csv_tables(self, result: dict[str, Any]) -> list[Table]:
        """Flat tables for CSV export (hook, may be overridden)."""
        return [("Дані", result.get("items", [])), ("Підсумок", [result["summary"]])]
