from typing import Any

from app.models import Expense, Trip, Vehicle
from app.models.enums import ExpenseCategory, TripStatus, VehicleStatus
from app.repositories import ExpenseRepository, TripRepository, VehicleRepository
from app.services.reports.base import BaseReport, Period
from app.services.reports.factory import ReportFactory

CATEGORIES = [c.value for c in ExpenseCategory]


@ReportFactory.register
class CostsReport(BaseReport):
    """Витрати на утримання автопарку за категоріями."""

    name = "costs"
    title = "Витрати на утримання автопарку"

    def collect(self, period: Period) -> tuple[list[Vehicle], list[Expense], list[Trip]]:
        vehicles = VehicleRepository(self.session).list()
        expenses = ExpenseRepository(self.session).filter(date_from=period.date_from, date_to=period.date_to)
        trips = TripRepository(self.session).departed_between(period.start, period.end)
        return vehicles, expenses, trips

    def aggregate(self, data, period: Period) -> dict[str, Any]:
        vehicles, expenses, trips = data
        sums: dict[int, dict[str, float]] = {v.id: dict.fromkeys(CATEGORIES, 0.0) for v in vehicles}
        for e in expenses:
            sums.setdefault(e.vehicle_id, dict.fromkeys(CATEGORIES, 0.0))[e.category.value] += e.amount
        distance: dict[int, int] = {}
        for t in trips:
            if t.status == TripStatus.COMPLETED:
                distance[t.vehicle_id] = distance.get(t.vehicle_id, 0) + (t.distance_km or 0)
        items = []
        for v in vehicles:
            row = sums[v.id]
            total = sum(row.values())
            if v.status == VehicleStatus.DECOMMISSIONED and total == 0:
                continue
            km = distance.get(v.id, 0)
            items.append(
                {
                    "vehicle_id": v.id,
                    "vehicle": v.display_name,
                    **{c: round(row[c], 2) for c in CATEGORIES},
                    "total": round(total, 2),
                    "cost_per_km": round(total / km, 2) if km else None,
                }
            )
        items.sort(key=lambda i: i["total"], reverse=True)
        return {"items": items}

    def summarize(self, data, sections: dict[str, Any], period: Period) -> dict[str, Any]:
        items = sections["items"]
        summary = {c: round(sum(i[c] for i in items), 2) for c in CATEGORIES}
        summary["total"] = round(sum(i["total"] for i in items), 2)
        return summary
