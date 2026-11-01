from datetime import date

from sqlalchemy import func, select

from app.models import MaintenanceRecord
from app.models.enums import MaintenanceStatus
from app.repositories.base import BaseRepository


class MaintenanceRepository(BaseRepository[MaintenanceRecord]):
    model = MaintenanceRecord

    def filter(
        self, status: MaintenanceStatus | None = None, vehicle_id: int | None = None
    ) -> list[MaintenanceRecord]:
        stmt = (
            self.query()
            .where_eq(MaintenanceRecord.status, status)
            .where_eq(MaintenanceRecord.vehicle_id, vehicle_id)
            .order_by(MaintenanceRecord.scheduled_date.desc())
            .build()
        )
        return self.list(stmt)

    def upcoming(self, limit: int = 5) -> list[MaintenanceRecord]:
        stmt = (
            self.query()
            .where_eq(MaintenanceRecord.status, MaintenanceStatus.SCHEDULED)
            .order_by(MaintenanceRecord.scheduled_date.asc())
            .limit(limit)
            .build()
        )
        return self.list(stmt)

    def scheduled_until(self, day: date) -> list[MaintenanceRecord]:
        stmt = (
            select(MaintenanceRecord)
            .where(MaintenanceRecord.status == MaintenanceStatus.SCHEDULED)
            .where(MaintenanceRecord.scheduled_date <= day)
        )
        return self.list(stmt)

    def last_service_mileage(self, vehicle_id: int) -> int | None:
        stmt = (
            select(func.max(MaintenanceRecord.mileage_at_service))
            .where(MaintenanceRecord.vehicle_id == vehicle_id)
            .where(MaintenanceRecord.status == MaintenanceStatus.COMPLETED)
        )
        return self.session.scalar(stmt)
