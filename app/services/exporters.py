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
            writer.writerow(header)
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
