"""Trip use cases.

Collaboration of patterns:
* creation is validated by the **Chain of Responsibility** (``trip_validation``);
* status changes are delegated to the **State** machine (``trip_states``);
* after a transition a domain event is published on the **Observer** ``EventBus``
  (mileage update, mileage-service check happen in subscribers).
"""
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domain.events import EventBus, TripCancelled, TripCompleted, TripStarted
from app.domain.trip_states import TripStateMachine
from app.domain.trip_validation import TripValidationContext, TripValidator
from app.models import Trip
from app.models.enums import TripStatus
from app.repositories import DriverRepository, TripRepository, VehicleRepository
from app.schemas.trip import TripComplete, TripCreate, TripUpdate


def _naive_local(value: datetime) -> datetime:
    """Normalise incoming datetimes: aware values are converted to local time."""
    if value.tzinfo is not None:
        value = value.astimezone().replace(tzinfo=None)
    return value.replace(microsecond=0)


class TripService:
    def __init__(
        self,
        session: Session,
        trips: TripRepository,
        vehicles: VehicleRepository,
        drivers: DriverRepository,
        validator: TripValidator,
        events: EventBus,
    ):
        self._session = session
        self._trips = trips
        self._vehicles = vehicles
        self._drivers = drivers
        self._validator = validator
        self._events = events

    # --- queries -----------------------------------------------------------
    def list(
        self,
        status: TripStatus | None = None,
        vehicle_id: int | None = None,
        driver_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Trip]:
        return self._trips.filter(status, vehicle_id, driver_id, date_from, date_to)

    def get(self, trip_id: int) -> Trip:
        trip = self._trips.get(trip_id)
        if trip is None:
            raise NotFoundError("Поїздку не знайдено")
        return trip

    def _validate(self, vehicle_id: int, driver_id: int, departure: date, trip_id: int | None = None) -> None:
        ctx = TripValidationContext(
            vehicle=self._vehicles.get(vehicle_id),
            driver=self._drivers.get(driver_id),
            departure_date=departure,
            trip_id=trip_id,
        )
        self._validator.validate(ctx)

    # --- commands ----------------------------------------------------------
    def create(self, data: TripCreate) -> Trip:
        """GRASP Creator: TripService records trips, so it creates ``Trip`` objects."""
        departure = _naive_local(data.departure_at)
        self._validate(data.vehicle_id, data.driver_id, departure.date())
        trip = self._trips.add(
            Trip(
                vehicle_id=data.vehicle_id,
                driver_id=data.driver_id,
                departure_at=departure,
                route_from=data.route_from.strip(),
                route_to=data.route_to.strip(),
                purpose=data.purpose,
                status=TripStatus.PLANNED,
            )
        )
        self._session.commit()
        return trip

    def update(self, trip_id: int, data: TripUpdate) -> Trip:
        trip = self.get(trip_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if not changes:
            return trip
        if trip.status != TripStatus.PLANNED:
            allowed = {"purpose", "route_from", "route_to"}
            if trip.status == TripStatus.COMPLETED:
                allowed |= {"return_at"}
            forbidden = set(changes) - allowed
            if forbidden:
                raise ConflictError("Змінювати можна лише заплановану поїздку")
        for key in ("departure_at", "return_at"):
            if key in changes:
                changes[key] = _naive_local(changes[key])
        if {"vehicle_id", "driver_id", "departure_at"} & set(changes):
            self._validate(
                changes.get("vehicle_id", trip.vehicle_id),
                changes.get("driver_id", trip.driver_id),
                changes.get("departure_at", trip.departure_at).date(),
                trip_id=trip.id,
            )
        self._trips.update(trip, changes)
        self._session.commit()
        self._session.refresh(trip)
        return trip

    def delete(self, trip_id: int) -> None:
        trip = self.get(trip_id)
        if trip.status == TripStatus.IN_PROGRESS:
            raise ConflictError("Неможливо видалити поїздку в дорозі — спочатку завершіть або скасуйте її")
        self._trips.delete(trip)
        self._session.commit()

    def start(self, trip_id: int) -> Trip:
        trip = self.get(trip_id)
        machine = TripStateMachine(trip)
        if trip.status == TripStatus.PLANNED:
            # re-check the rules at the real moment of departure
            self._validate(trip.vehicle_id, trip.driver_id, date.today(), trip_id=trip.id)
        machine.start(datetime.now().replace(microsecond=0))
        self._events.publish(TripStarted(trip_id=trip.id, vehicle_id=trip.vehicle_id, driver_id=trip.driver_id))
        self._session.commit()
        return trip

    def complete(self, trip_id: int, data: TripComplete) -> Trip:
        trip = self.get(trip_id)
        return_at = _naive_local(data.return_at) if data.return_at else None
        TripStateMachine(trip).complete(data.end_mileage, return_at)
        self._events.publish(
            TripCompleted(
                trip_id=trip.id,
                vehicle_id=trip.vehicle_id,
                driver_id=trip.driver_id,
                end_mileage=data.end_mileage,
                distance_km=trip.distance_km or 0,
            )
        )
        self._session.commit()
        return trip

    def cancel(self, trip_id: int) -> Trip:
        trip = self.get(trip_id)
        TripStateMachine(trip).cancel()
        self._events.publish(TripCancelled(trip_id=trip.id, vehicle_id=trip.vehicle_id))
        self._session.commit()
        return trip
