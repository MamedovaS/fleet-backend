from app.models import Vehicle
from app.models.enums import VehicleStatus
from app.repositories.base import BaseRepository


class VehicleRepository(BaseRepository[Vehicle]):
    model = Vehicle

    def filter(self, status: VehicleStatus | None = None, search: str | None = None) -> list[Vehicle]:
        stmt = (
            self.query()
            .where_eq(Vehicle.status, status)
            .search([Vehicle.make, Vehicle.model, Vehicle.license_plate, Vehicle.vin], search)
            .order_by(Vehicle.id)
            .build()
        )
        return self.list(stmt)

    def count_by_status(self) -> dict[str, int]:
        result = {s.value: 0 for s in VehicleStatus}
        for vehicle in self.list():
            result[vehicle.status.value] += 1
        return result
