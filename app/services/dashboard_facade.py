"""Dashboard.

Pattern: **Facade** — ``DashboardFacade`` offers one simple method ``overview()``
over several subsystems (vehicle, driver, trip, maintenance and expense repositories
plus the notification service). The ``/dashboard`` controller calls only the facade
and knows nothing about the subsystems behind it.
"""
from datetime import date, datetime, time, timedelta

from app.repositories import (
    DriverRepository,
    ExpenseRepository,
    MaintenanceRepository,
    TripRepository,
    VehicleRepository,
)
from app.services.notifications.service import NotificationService


class DashboardFacade:
    UPCOMING_MAINTENANCE_LIMIT = 5

    def __init__(
        self,
        vehicles: VehicleRepository,
        drivers: DriverRepository,
        trips: TripRepository,
        maintenance: MaintenanceRepository,
        expenses: ExpenseRepository,
        notifications: NotificationService,
    ):
        self._vehicles = vehicles
        self._drivers = drivers
        self._trips = trips
        self._maintenance = maintenance
        self._expenses = expenses
        self._notifications = notifications

    @staticmethod
    def _month_bounds(today: date) -> tuple[date, date]:
        first = today.replace(day=1)
        next_month = (first + timedelta(days=32)).replace(day=1)
        return first, next_month - timedelta(days=1)

    def overview(self, today: date | None = None) -> dict:
        today = today or date.today()
        month_start, month_end = self._month_bounds(today)
        by_status = self._vehicles.count_by_status()
        trips_this_month = self._trips.departed_between(
            datetime.combine(month_start, time.min),
            datetime.combine(month_end + timedelta(days=1), time.min),
        )
        return {
            "vehicles_total": sum(by_status.values()),
            "vehicles_by_status": by_status,
            "drivers_active": len(self._drivers.active()),
            "trips_in_progress": self._trips.count_in_progress(),
            "trips_this_month": len(trips_this_month),
            "expenses_this_month": round(self._expenses.total_between(month_start, month_end), 2),
            "unread_notifications": self._notifications.unread_count(),
            "upcoming_maintenance": self._maintenance.upcoming(self.UPCOMING_MAINTENANCE_LIMIT),
        }
