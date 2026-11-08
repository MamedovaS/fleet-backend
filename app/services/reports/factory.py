"""Report creation.

Pattern: **Factory Method** (registry-based simple factory) — ``ReportFactory.create``
returns the concrete ``BaseReport`` subclass by its public name. Concrete reports
register themselves with the ``@ReportFactory.register`` decorator, so the API layer
never references concrete report classes (Low Coupling, Open/Closed).
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.services.reports.base import BaseReport


class ReportFactory:
    _registry: dict[str, type[BaseReport]] = {}

    @classmethod
    def register(cls, report_cls: type[BaseReport]) -> type[BaseReport]:
        cls._registry[report_cls.name] = report_cls
        return report_cls

    @classmethod
    def create(cls, name: str, session: Session) -> BaseReport:
        try:
            report_cls = cls._registry[name]
        except KeyError:
            raise NotFoundError(f"Звіт '{name}' не існує") from None
        return report_cls(session)

    @classmethod
    def available(cls) -> list[str]:
        return sorted(cls._registry)
