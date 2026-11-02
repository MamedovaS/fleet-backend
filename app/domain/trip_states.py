"""Trip lifecycle.

Pattern: **State** — every trip status is represented by its own state class
(``PlannedState``, ``InProgressState``, ``CompletedState``, ``CancelledState``).
The context ``TripStateMachine`` delegates ``start/complete/cancel`` to the current
state object; each state decides which transitions are legal and what side effects
they have. Illegal transitions raise ``InvalidTransitionError`` (HTTP 409).

Adding a new status (e.g. "paused") means adding one class and one registry entry
instead of editing ``if/elif`` chains in the service (Open/Closed principle).
"""
from __future__ import annotations

from abc import ABC
from datetime import datetime

from app.core.exceptions import ConflictError
from app.models import Trip
from app.models.enums import TripStatus, VehicleStatus

_STATUS_UA = {
    TripStatus.PLANNED: "запланована",
    TripStatus.IN_PROGRESS: "в дорозі",
    TripStatus.COMPLETED: "завершена",
    TripStatus.CANCELLED: "скасована",
}


class InvalidTransitionError(ConflictError):
    pass


class TripState(ABC):
    """Abstract state: by default every transition is forbidden."""

    status: TripStatus

    def start(self, machine: TripStateMachine, now: datetime) -> None:
        self._deny(machine, "розпочати")

    def complete(self, machine: TripStateMachine, end_mileage: int, return_at: datetime | None) -> None:
        self._deny(machine, "завершити")

    def cancel(self, machine: TripStateMachine) -> None:
        self._deny(machine, "скасувати")

    def _deny(self, machine: TripStateMachine, action: str) -> None:
        raise InvalidTransitionError(
            f"Неможливо {action} поїздку #{machine.trip.id}: поїздка {_STATUS_UA[self.status]}"
        )


class PlannedState(TripState):
    status = TripStatus.PLANNED

    def start(self, machine: TripStateMachine, now: datetime) -> None:
        trip = machine.trip
        trip.start_mileage = trip.vehicle.mileage
        trip.vehicle.status = VehicleStatus.IN_TRIP
        if trip.departure_at > now:
            trip.departure_at = now
        machine.transition_to(InProgressState())

    def cancel(self, machine: TripStateMachine) -> None:
        machine.transition_to(CancelledState())


class InProgressState(TripState):
    status = TripStatus.IN_PROGRESS

    def complete(self, machine: TripStateMachine, end_mileage: int, return_at: datetime | None) -> None:
        trip = machine.trip
        start = trip.start_mileage or 0
        if end_mileage < start:
            raise ConflictError(
                f"Кінцевий пробіг ({end_mileage} км) не може бути меншим за початковий ({start} км)"
            )
        return_at = return_at or datetime.now().replace(microsecond=0)
        if return_at < trip.departure_at:
            raise ConflictError("Час повернення не може бути раніше часу виїзду")
        trip.end_mileage = end_mileage
        trip.return_at = return_at
        trip.vehicle.status = VehicleStatus.AVAILABLE
        machine.transition_to(CompletedState())

    def cancel(self, machine: TripStateMachine) -> None:
        trip = machine.trip
        if trip.vehicle.status == VehicleStatus.IN_TRIP:
            trip.vehicle.status = VehicleStatus.AVAILABLE
        trip.return_at = datetime.now().replace(microsecond=0)
        machine.transition_to(CancelledState())


class CompletedState(TripState):
    status = TripStatus.COMPLETED


class CancelledState(TripState):
    status = TripStatus.CANCELLED


_STATES: dict[TripStatus, type[TripState]] = {
    TripStatus.PLANNED: PlannedState,
    TripStatus.IN_PROGRESS: InProgressState,
    TripStatus.COMPLETED: CompletedState,
    TripStatus.CANCELLED: CancelledState,
}


class TripStateMachine:
    """State context wrapping a ``Trip`` entity."""

    def __init__(self, trip: Trip):
        self.trip = trip
        self._state: TripState = _STATES[trip.status]()

    @property
    def state(self) -> TripState:
        return self._state

    def transition_to(self, state: TripState) -> None:
        self._state = state
        self.trip.status = state.status

    def start(self, now: datetime | None = None) -> None:
        self._state.start(self, now or datetime.now().replace(microsecond=0))

    def complete(self, end_mileage: int, return_at: datetime | None = None) -> None:
        self._state.complete(self, end_mileage, return_at)

    def cancel(self) -> None:
        self._state.cancel(self)
