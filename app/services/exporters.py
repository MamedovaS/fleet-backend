"""Report exporters.

Pattern: **Strategy** — ``JsonExporter`` and ``CsvExporter`` implement the common
``ReportExporter`` interface; the API picks one at runtime by ``?format=``.

Pattern: **Factory Method** — ``ExporterFactory.create(fmt)`` hides which concrete
exporter class is instantiated.
"""
from __future__ import annotations

import csv
import io
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from app.core.exceptions import BadRequestError
from app.services.reports.base import BaseReport


@dataclass(frozen=True)
class ExportResult:
    content: str
    media_type: str
    filename: str | None = None


class ReportExporter(ABC):
    format: str

    @abstractmethod
    def export(self, report: BaseReport, result: dict[str, Any]) -> ExportResult: ...


class JsonExporter(ReportExporter):
    format = "json"

    def export(self, report: BaseReport, result: dict[str, Any]) -> ExportResult:
        return ExportResult(json.dumps(result, ensure_ascii=False, default=str), "application/json")


# Ukrainian column titles for CSV export (unknown keys are written as is).
CSV_HEADERS_UA: dict[str, str] = {
    "vehicle_id": "ID автомобіля",
    "vehicle": "Автомобіль",
    "driver_id": "ID водія",
    "driver": "Водій",
    "date": "Дата",
    "route": "Маршрут",
    "trips_count": "Рейсів",
    "total_trips": "Усього рейсів",
    "distance_km": "Пробіг, км",
    "total_distance_km": "Пробіг, км",
    "hours_in_use": "Годин у використанні",
    "utilization_percent": "Завантаженість, %",
    "avg_utilization_percent": "Середня завантаженість, %",
    "avg_trip_distance_km": "Середня відстань рейсу, км",
    "avg_trip_duration_hours": "Середня тривалість рейсу, год",
    "fuel": "Паливо, грн",
    "repair": "Ремонт, грн",
    "insurance": "Страхування, грн",
    "maintenance": "Техобслуговування, грн",
    "other": "Інше, грн",
    "total": "Разом, грн",
    "cost_per_km": "Грн/км",
}


class CsvExporter(ReportExporter):
    """Writes every table returned by ``report.csv_tables`` as a CSV section.

    A UTF-8 BOM is prepended so that Excel opens Cyrillic text correctly.
    """

    format = "csv"

    def export(self, report: BaseReport, result: dict[str, Any]) -> ExportResult:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        period = result["period"]
        writer.writerow([report.title, f"{period['date_from']} — {period['date_to']}"])
        for title, rows in report.csv_tables(result):
            writer.writerow([])
            writer.writerow([title])
            if not rows:
                writer.writerow(["(немає даних)"])
                continue
            header = list(rows[0].keys())
            writer.writerow([CSV_HEADERS_UA.get(h, h) for h in header])
            for row in rows:
                writer.writerow(["" if row.get(h) is None else row.get(h) for h in header])
        filename = f"{report.name}_{period['date_from']}_{period['date_to']}.csv"
        return ExportResult("﻿" + buf.getvalue(), "text/csv; charset=utf-8", filename)


class ExporterFactory:
    _exporters: dict[str, type[ReportExporter]] = {"json": JsonExporter, "csv": CsvExporter}

    @classmethod
    def create(cls, fmt: str) -> ReportExporter:
        try:
            return cls._exporters[fmt.lower()]()
        except KeyError:
            raise BadRequestError(f"Непідтримуваний формат '{fmt}' (доступні: json, csv)") from None
