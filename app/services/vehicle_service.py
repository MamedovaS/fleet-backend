from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Vehicle
from app.models.enums import VehicleStatus
from app.repositories import (
    ExpenseRepository,
    InsuranceRepository,
    MaintenanceRepository,
    NotificationRepository,
    TripRepository,
    VehicleRepository,
)
from app.schemas.vehicle import VehicleCreate, VehicleUpdate


class VehicleService:
    """Vehicle registry use cases (GRASP Controller for the vehicle aggregate)."""

    def __init__(
        self,
        session: Session,
        vehicles: VehicleRepository,
        trips: TripRepository,
        maintenance: MaintenanceRepository,
        expenses: ExpenseRepository,
        insurance: InsuranceRepository,
        notifications: NotificationRepository,
    ):
        self._session = session
        self._vehicles = vehicles
        self._trips = trips
        self._maintenance = maintenance
        self._expenses = expenses
        self._insurance = insurance
        self._notifications = notifications

    def list(self, status: VehicleStatus | None = None, search: str | None = None) -> list[Vehicle]:
        return self._vehicles.filter(status=status, search=search)

    def get(self, vehicle_id: int) -> Vehicle:
        vehicle = self._vehicles.get(vehicle_id)
        if vehicle is None:
            raise NotFoundError("Автомобіль не знайдено")
        return vehicle

    def _ensure_unique(self, vin: str | None, plate: str | None, exclude_id: int | None = None) -> None:
        if vin and self._vehicles.exists_by(Vehicle.vin, vin, exclude_id):
            raise ConflictError(f"Автомобіль з VIN {vin} вже існує")
        if plate and self._vehicles.exists_by(Vehicle.license_plate, plate, exclude_id):
            raise ConflictError(f"Автомобіль з номером {plate} вже існує")

    def create(self, data: VehicleCreate) -> Vehicle:
        self._ensure_unique(data.vin, data.license_plate)
        vehicle = self._vehicles.add(Vehicle(**data.model_dump()))
        self._session.commit()
        return vehicle

    def update(self, vehicle_id: int, data: VehicleUpdate) -> Vehicle:
        vehicle = self.get(vehicle_id)
        changes = data.model_dump(exclude_unset=True)
        self._ensure_unique(changes.get("vin"), changes.get("license_plate"), exclude_id=vehicle_id)
        nullable = {"notes", "purchase_date"}
        changes = {k: v for k, v in changes.items() if v is not None or k in nullable}
        self._vehicles.update(vehicle, changes)
        self._session.commit()
        return vehicle

    def delete(self, vehicle_id: int) -> None:
        vehicle = self.get(vehicle_id)
        if vehicle.status == VehicleStatus.IN_TRIP:
            raise ConflictError("Неможливо видалити автомобіль, який перебуває в поїздці")
        self._notifications.delete_for_entity("vehicle", vehicle_id)
        self._vehicles.delete(vehicle)
        self._session.commit()

    def history(self, vehicle_id: int) -> dict:
        vehicle = self.get(vehicle_id)
        return {
            "vehicle": vehicle,
            "trips": self._trips.filter(vehicle_id=vehicle_id),
            "maintenance": self._maintenance.filter(vehicle_id=vehicle_id),
            "expenses": self._expenses.filter(vehicle_id=vehicle_id),
            "insurance": self._insurance.filter(vehicle_id=vehicle_id),
        }
