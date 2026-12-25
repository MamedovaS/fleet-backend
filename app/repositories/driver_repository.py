from app.models import Driver
from app.models.enums import DriverStatus
from app.repositories.base import BaseRepository


class DriverRepository(BaseRepository[Driver]):
    model = Driver

    def filter(self, status: DriverStatus | None = None, search: str | None = None) -> list[Driver]:
        stmt = (
            self.query()
            .where_eq(Driver.status, status)
            .search([Driver.full_name, Driver.phone, Driver.license_number], search)
            .order_by(Driver.full_name)
            .build()
        )
        return self.list(stmt)

    def active(self) -> list[Driver]:
        return self.filter(status=DriverStatus.ACTIVE)
