from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domain.events import EventBus, MaintenanceCompleted, MaintenanceStarted
from app.models import MaintenanceRecord
from app.models.enums import MaintenanceStatus, VehicleStatus
from app.repositories import MaintenanceRepository, VehicleRepository
from app.schemas.maintenance import MaintenanceComplete, MaintenanceCreate, MaintenanceUpdate
from app.services.notifications.checkers import MAINTENANCE_TYPE_UA


class MaintenanceService:
    def __init__(
        self,
        session: Session,
        maintenance: MaintenanceRepository,
        vehicles: VehicleRepository,
        events: EventBus,
    ):
        self._session = session
        self._maintenance = maintenance
        self._vehicles = vehicles
        self._events = events

    def list(self, status: MaintenanceStatus | None = None, vehicle_id: int | None = None):
        return self._maintenance.filter(status=status, vehicle_id=vehicle_id)

    def get(self, record_id: int) -> MaintenanceRecord:
        rec = self._maintenance.get(record_id)
        if rec is None:
            raise NotFoundError("Запис ТО не знайдено")
        return rec

    def _ensure_vehicle(self, vehicle_id: int) -> None:
        if self._vehicles.get(vehicle_id) is None:
            raise NotFoundError("Автомобіль не знайдено")

    def create(self, data: MaintenanceCreate) -> MaintenanceRecord:
        self._ensure_vehicle(data.vehicle_id)
        payload = data.model_dump()
        status = payload.pop("status")
        rec = self._maintenance.add(MaintenanceRecord(**payload, status=MaintenanceStatus.SCHEDULED))
        self._session.flush()
        # allow creating an already started/finished record through the state transitions
        if status == MaintenanceStatus.IN_PROGRESS:
            return self.start(rec.id)
        if status == MaintenanceStatus.COMPLETED:
            return self.complete(rec.id, MaintenanceComplete())
        if status == MaintenanceStatus.CANCELLED:
            rec.status = MaintenanceStatus.CANCELLED
        self._session.commit()
        return rec

    def update(self, record_id: int, data: MaintenanceUpdate) -> MaintenanceRecord:
        rec = self.get(record_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if "vehicle_id" in changes:
            self._ensure_vehicle(changes["vehicle_id"])
        new_status = changes.pop("status", None)
        self._maintenance.update(rec, changes)
        if new_status is not None and new_status != rec.status:
            if rec.status in (MaintenanceStatus.COMPLETED, MaintenanceStatus.CANCELLED):
                raise ConflictError("Статус завершеного або скасованого ТО змінити не можна")
            if new_status == MaintenanceStatus.IN_PROGRESS:
                return self.start(rec.id)
            if new_status == MaintenanceStatus.COMPLETED:
                return self.complete(rec.id, MaintenanceComplete())
            self._release_vehicle(rec)  # cancelled or back to scheduled
            rec.status = new_status
        self._session.commit()
        self._session.refresh(rec)
        return rec

    def delete(self, record_id: int) -> None:
        rec = self.get(record_id)
        if rec.status == MaintenanceStatus.IN_PROGRESS:
            self._release_vehicle(rec)
        self._maintenance.delete(rec)
        self._session.commit()

    def _release_vehicle(self, rec: MaintenanceRecord) -> None:
        if rec.vehicle.status == VehicleStatus.MAINTENANCE:
            rec.vehicle.status = VehicleStatus.AVAILABLE

    def start(self, record_id: int) -> MaintenanceRecord:
        rec = self.get(record_id)
        if rec.status != MaintenanceStatus.SCHEDULED:
            raise ConflictError("Розпочати можна лише заплановане ТО")
        if rec.vehicle.status == VehicleStatus.IN_TRIP:
            raise ConflictError(f"Автомобіль {rec.vehicle.display_name} зараз у поїздці")
        if rec.vehicle.status == VehicleStatus.DECOMMISSIONED:
            raise ConflictError(f"Автомобіль {rec.vehicle.display_name} списано")
        rec.status = MaintenanceStatus.IN_PROGRESS
        rec.vehicle.status = VehicleStatus.MAINTENANCE
        self._events.publish(MaintenanceStarted(record_id=rec.id, vehicle_id=rec.vehicle_id))
        self._session.commit()
        return rec

    def complete(self, record_id: int, data: MaintenanceComplete) -> MaintenanceRecord:
        rec = self.get(record_id)
        if rec.status not in (MaintenanceStatus.SCHEDULED, MaintenanceStatus.IN_PROGRESS):
            raise ConflictError("ТО вже завершене або скасоване")
        rec.completed_date = data.completed_date or rec.completed_date or date.today()
        if data.cost is not None:
            rec.cost = data.cost
        if data.mileage_at_service is not None:
            rec.mileage_at_service = data.mileage_at_service
        elif rec.mileage_at_service is None:
            rec.mileage_at_service = rec.vehicle.mileage
        rec.status = MaintenanceStatus.COMPLETED
        self._release_vehicle(rec)
        self._events.publish(
            MaintenanceCompleted(
                record_id=rec.id,
                vehicle_id=rec.vehicle_id,
                cost=rec.cost or 0.0,
                completed_date=rec.completed_date,
                mileage_at_service=rec.mileage_at_service,
                description=rec.description or MAINTENANCE_TYPE_UA.get(rec.type.value, rec.type.value),
            )
        )
        self._session.commit()
        return rec
