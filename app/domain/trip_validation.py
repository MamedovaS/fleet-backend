"""Trip creation rules.

Pattern: **Chain of Responsibility** — each business rule is a separate handler
(``TripValidator`` subclass). A handler checks one condition and either raises
``ConflictError`` (HTTP 409, Ukrainian message) or passes the request on to the next
handler. ``build_trip_validation_chain()`` assembles the default chain; new rules can
be inserted without touching existing ones (Open/Closed, Single Responsibility).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from app.core.exceptions import ConflictError
from app.models import Driver, Vehicle
from app.models.enums import TechnicalCondition, VehicleStatus
from app.repositories.trip_repository import TripRepository


@dataclass
class TripValidationContext:
    vehicle: Vehicle | None
    driver: Driver | None
    departure_date: date
    trip_id: int | None = None  # trip being edited/started (excluded from conflict checks)


class TripValidator(ABC):
    def __init__(self) -> None:
        self._next: TripValidator | None = None

    def set_next(self, handler: TripValidator) -> TripValidator:
        self._next = handler
        return handler

    def validate(self, ctx: TripValidationContext) -> None:
        self.check(ctx)
        if self._next is not None:
            self._next.validate(ctx)

    @abstractmethod
    def check(self, ctx: TripValidationContext) -> None: ...


class VehicleAvailableValidator(TripValidator):
    def check(self, ctx: TripValidationContext) -> None:
        v = ctx.vehicle
        if v is None:
            raise ConflictError("Автомобіль не знайдено")
        if v.status == VehicleStatus.DECOMMISSIONED:
            raise ConflictError(f"Автомобіль {v.display_name} списано і не може виконувати поїздки")
        if v.status == VehicleStatus.MAINTENANCE:
            raise ConflictError(f"Автомобіль {v.display_name} перебуває на технічному обслуговуванні")


class VehicleConditionValidator(TripValidator):
    def check(self, ctx: TripValidationContext) -> None:
        assert ctx.vehicle is not None
        if ctx.vehicle.technical_condition == TechnicalCondition.POOR:
            raise ConflictError(
                f"Технічний стан автомобіля {ctx.vehicle.display_name} поганий — поїздка заборонена"
            )


class DriverActiveValidator(TripValidator):
    def check(self, ctx: TripValidationContext) -> None:
        d = ctx.driver
        if d is None:
            raise ConflictError("Водія не знайдено")
        if not d.is_active:
            raise ConflictError(f"Водій {d.full_name} не активний (відпустка або звільнений)")


class DriverLicenseValidator(TripValidator):
    def check(self, ctx: TripValidationContext) -> None:
        assert ctx.driver is not None
        if not ctx.driver.license_valid_on(ctx.departure_date):
            raise ConflictError(
                f"Посвідчення водія {ctx.driver.full_name} прострочене "
                f"(дійсне до {ctx.driver.license_expiry:%d.%m.%Y})"
            )


class DriverMedicalValidator(TripValidator):
    def check(self, ctx: TripValidationContext) -> None:
        assert ctx.driver is not None
        if not ctx.driver.medical_valid_on(ctx.departure_date):
            raise ConflictError(
                f"Медогляд водія {ctx.driver.full_name} прострочений "
                f"(дійсний до {ctx.driver.medical_check_expiry:%d.%m.%Y})"
            )


class NoActiveTripValidator(TripValidator):
    def __init__(self, trips: TripRepository) -> None:
        super().__init__()
        self._trips = trips

    def check(self, ctx: TripValidationContext) -> None:
        assert ctx.vehicle is not None and ctx.driver is not None
        for trip in self._trips.active_for(vehicle_id=ctx.vehicle.id, driver_id=ctx.driver.id):
            if trip.id == ctx.trip_id:
                continue
            if trip.vehicle_id == ctx.vehicle.id:
                raise ConflictError(f"Автомобіль {ctx.vehicle.display_name} вже перебуває в поїздці #{trip.id}")
            raise ConflictError(f"Водій {ctx.driver.full_name} вже перебуває в поїздці #{trip.id}")


def build_trip_validation_chain(trips: TripRepository) -> TripValidator:
    head = VehicleAvailableValidator()
    (
        head.set_next(VehicleConditionValidator())
        .set_next(DriverActiveValidator())
        .set_next(DriverLicenseValidator())
        .set_next(DriverMedicalValidator())
        .set_next(NoActiveTripValidator(trips))
    )
    return head
