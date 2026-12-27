from datetime import date

from sqlalchemy.orm import Session

from app.services.exporters import ExporterFactory, ExportResult
from app.services.reports import ReportFactory


class ReportService:
    """Coordinates report generation (Factory Method) and export (Strategy)."""

    def __init__(self, session: Session):
        self._session = session

    def build(self, name: str, date_from: date | None, date_to: date | None, fmt: str = "json") -> ExportResult:
        exporter = ExporterFactory.create(fmt)
        report = ReportFactory.create(name, self._session)
        result = report.generate(date_from, date_to)
        return exporter.export(report, result)
