from datetime import datetime
from typing import Any

from app.models import Trip, Vehicle
from app.models.enums import TripStatus, VehicleStatus
from app.repositories import TripRepository, VehicleRepository
from app.services.reports.base import BaseReport, Period
from app.services.reports.factory import ReportFactory


@ReportFactory.register
class UtilizationReport(BaseReport):
    """Завантаженість автомобілів: години в поїздках / години періоду."""

    name = "utilization"
    title = "Завантаженість автомобілів"

    def collect(self, period: Period) -> tuple[list[Vehicle], list[Trip]]:
        vehicles = VehicleRepository(self.session).list()
        trips = TripRepository(self.session).overlapping_period(period.start, period.end)
        return vehicles, trips

    def aggregate(self, data: tuple[list[Vehicle], list[Trip]], period: Period) -> dict[str, Any]:
        vehicles, trips = data
        now = datetime.now()
        stats: dict[int, dict[str, float]] = {v.id: {"trips": 0, "km": 0, "hours": 0.0} for v in vehicles}
        for t in trips:
            s = stats.setdefault(t.vehicle_id, {"trips": 0, "km": 0, "hours": 0.0})
            end = t.return_at or min(now, period.end)
            overlap = (min(end, period.end) - max(t.departure_at, period.start)).total_seconds() / 3600
            s["hours"] += max(overlap, 0.0)
            if period.start <= t.departure_at < period.end:
                s["trips"] += 1
                if t.status == TripStatus.COMPLETED:
                    s["km"] += t.distance_km or 0
        items = []
        for v in vehicles:
            s = stats[v.id]
            if v.status == VehicleStatus.DECOMMISSIONED and not s["trips"] and not s["hours"]:
                continue
            items.append(
                {
                    "vehicle_id": v.id,
                    "vehicle": v.display_name,
                    "trips_count": int(s["trips"]),
                    "total_distance_km": int(s["km"]),
                    "hours_in_use": round(s["hours"], 2),
                    "utilization_percent": round(s["hours"] / period.hours * 100, 2),
                }
            )
        items.sort(key=lambda i: i["utilization_percent"], reverse=True)
        return {"items": items}

    def summarize(self, data, sections: dict[str, Any], period: Period) -> dict[str, Any]:
        items = sections["items"]
        avg = sum(i["utilization_percent"] for i in items) / len(items) if items else 0.0
        return {
            "avg_utilization_percent": round(avg, 2),
            "total_distance_km": sum(i["total_distance_km"] for i in items),
            "total_trips": sum(i["trips_count"] for i in items),
        }
