from datetime import date, datetime

from sqlalchemy import or_, select

from app.models import Trip
from app.models.enums import TripStatus
from app.repositories.base import BaseRepository


class TripRepository(BaseRepository[Trip]):
    model = Trip

    def filter(
        self,
        status: TripStatus | None = None,
        vehicle_id: int | None = None,
        driver_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Trip]:
        stmt = (
            self.query()
            .where_eq(Trip.status, status)
            .where_eq(Trip.vehicle_id, vehicle_id)
            .where_eq(Trip.driver_id, driver_id)
            .date_range(Trip.departure_at, date_from, date_to)
            .order_by(Trip.departure_at.desc())
            .build()
        )
        return self.list(stmt)

    def active_for(self, vehicle_id: int | None = None, driver_id: int | None = None) -> list[Trip]:
        """Trips currently in progress for the given vehicle or driver."""
        conds = []
        if vehicle_id is not None:
            conds.append(Trip.vehicle_id == vehicle_id)
        if driver_id is not None:
            conds.append(Trip.driver_id == driver_id)
        if not conds:
            return []
        stmt = select(Trip).where(Trip.status == TripStatus.IN_PROGRESS).where(or_(*conds))
        return self.list(stmt)

    def overlapping_period(self, start: datetime, end: datetime) -> list[Trip]:
        """Started/completed trips whose time span intersects ``[start, end)``."""
        stmt = (
            select(Trip)
            .where(Trip.status.in_([TripStatus.IN_PROGRESS, TripStatus.COMPLETED]))
            .where(Trip.departure_at < end)
            .where(or_(Trip.return_at.is_(None), Trip.return_at >= start))
        )
        return self.list(stmt)

    def departed_between(self, start: datetime, end: datetime) -> list[Trip]:
        stmt = (
            select(Trip)
            .where(Trip.departure_at >= start)
            .where(Trip.departure_at < end)
            .order_by(Trip.departure_at)
        )
        return self.list(stmt)

    def count_in_progress(self) -> int:
        return self.count(Trip.status == TripStatus.IN_PROGRESS)
