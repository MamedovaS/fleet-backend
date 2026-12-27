from collections import Counter
from typing import Any

from app.models import Trip
from app.models.enums import TripStatus
from app.repositories import TripRepository
from app.services.reports.base import BaseReport, Period, Table
from app.services.reports.factory import ReportFactory

TOP_ROUTES_LIMIT = 10


@ReportFactory.register
class UsageAnalyticsReport(BaseReport):
    """Аналітика використання транспорту за період (по днях, водіях, маршрутах)."""

    name = "usage-analytics"
    title = "Аналітика використання транспорту"

    def collect(self, period: Period) -> list[Trip]:
        trips = TripRepository(self.session).departed_between(period.start, period.end)
        return [t for t in trips if t.status in (TripStatus.IN_PROGRESS, TripStatus.COMPLETED)]

    def aggregate(self, trips: list[Trip], period: Period) -> dict[str, Any]:
        by_day = {d: {"date": d.isoformat(), "trips_count": 0, "distance_km": 0} for d in period.iter_days()}
        by_driver: dict[int, dict[str, Any]] = {}
        routes: Counter[str] = Counter()
        for t in trips:
            km = t.distance_km or 0
            day = by_day[t.departure_at.date()]
            day["trips_count"] += 1
            day["distance_km"] += km
            drv = by_driver.setdefault(
                t.driver_id,
                {"driver_id": t.driver_id, "driver": t.driver.full_name, "trips_count": 0, "distance_km": 0},
            )
            drv["trips_count"] += 1
            drv["distance_km"] += km
            routes[t.route] += 1
        return {
            "by_day": list(by_day.values()),
            "by_driver": sorted(by_driver.values(), key=lambda d: (-d["trips_count"], -d["distance_km"])),
            "top_routes": [
                {"route": route, "trips_count": cnt} for route, cnt in routes.most_common(TOP_ROUTES_LIMIT)
            ],
        }

    def summarize(self, trips: list[Trip], sections: dict[str, Any], period: Period) -> dict[str, Any]:
        completed = [t for t in trips if t.status == TripStatus.COMPLETED]
        total_km = sum(t.distance_km or 0 for t in completed)
        durations = [t.duration_hours for t in completed if t.duration_hours is not None]
        return {
            "total_trips": len(trips),
            "total_distance_km": total_km,
            "avg_trip_distance_km": round(total_km / len(completed), 2) if completed else 0.0,
            "avg_trip_duration_hours": round(sum(durations) / len(durations), 2) if durations else 0.0,
        }

    def csv_tables(self, result: dict[str, Any]) -> list[Table]:
        return [
            ("По днях", result["by_day"]),
            ("По водіях", result["by_driver"]),
            ("Популярні маршрути", result["top_routes"]),
            ("Підсумок", [result["summary"]]),
        ]
