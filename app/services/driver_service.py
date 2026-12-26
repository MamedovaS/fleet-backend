from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Driver
from app.models.enums import DriverStatus
from app.repositories import DriverRepository, NotificationRepository, TripRepository
from app.schemas.driver import DriverCreate, DriverUpdate


class DriverService:
    def __init__(
        self,
        session: Session,
        drivers: DriverRepository,
        trips: TripRepository,
        notifications: NotificationRepository,
    ):
        self._session = session
        self._drivers = drivers
        self._trips = trips
        self._notifications = notifications

    def list(self, status: DriverStatus | None = None, search: str | None = None) -> list[Driver]:
        return self._drivers.filter(status=status, search=search)

    def get(self, driver_id: int) -> Driver:
        driver = self._drivers.get(driver_id)
        if driver is None:
            raise NotFoundError("Водія не знайдено")
        return driver

    def _ensure_unique(self, license_number: str | None, exclude_id: int | None = None) -> None:
        if license_number and self._drivers.exists_by(Driver.license_number, license_number, exclude_id):
            raise ConflictError(f"Водій з посвідченням {license_number} вже існує")

    def create(self, data: DriverCreate) -> Driver:
        self._ensure_unique(data.license_number)
        driver = self._drivers.add(Driver(**data.model_dump()))
        self._session.commit()
        return driver

    def update(self, driver_id: int, data: DriverUpdate) -> Driver:
        driver = self.get(driver_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        self._ensure_unique(changes.get("license_number"), exclude_id=driver_id)
        self._drivers.update(driver, changes)
        self._session.commit()
        return driver

    def delete(self, driver_id: int) -> None:
        driver = self.get(driver_id)
        if self._trips.active_for(driver_id=driver_id):
            raise ConflictError("Неможливо видалити водія, який перебуває в поїздці")
        self._notifications.delete_for_entity("driver", driver_id)
        self._drivers.delete(driver)
        self._session.commit()
