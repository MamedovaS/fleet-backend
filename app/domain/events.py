"""Domain events and the in-process event bus.

Pattern: **Observer** (publish/subscribe) — services *publish* domain events
(``TripCompleted``, ``MaintenanceCompleted``, ``InsurancePolicyCreated`` ...) without
knowing who reacts to them. Subscribers (see ``app.services.event_handlers``) register
on the ``EventBus`` and perform secondary effects: creating expenses, updating vehicle
mileage, checking whether mileage-based service is due, resolving notifications.

This keeps services highly cohesive and loosely coupled (GRASP Low Coupling,
High Cohesion; SOLID Open/Closed — new reactions do not change publishers).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import TypeVar

logger = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    occurred_at: datetime = field(default_factory=lambda: datetime.now().replace(microsecond=0))


@dataclass(frozen=True, kw_only=True)
class TripStarted(DomainEvent):
    trip_id: int
    vehicle_id: int
    driver_id: int


@dataclass(frozen=True, kw_only=True)
class TripCompleted(DomainEvent):
    trip_id: int
    vehicle_id: int
    driver_id: int
    end_mileage: int
    distance_km: int


@dataclass(frozen=True, kw_only=True)
class TripCancelled(DomainEvent):
    trip_id: int
    vehicle_id: int


@dataclass(frozen=True, kw_only=True)
class MaintenanceStarted(DomainEvent):
    record_id: int
    vehicle_id: int


@dataclass(frozen=True, kw_only=True)
class MaintenanceCompleted(DomainEvent):
    record_id: int
    vehicle_id: int
    cost: float
    completed_date: date
    mileage_at_service: int | None
    description: str


@dataclass(frozen=True, kw_only=True)
class InsurancePolicyCreated(DomainEvent):
    policy_id: int
    vehicle_id: int
    cost: float
    start_date: date
    description: str


E = TypeVar("E", bound=DomainEvent)
Handler = Callable[[DomainEvent], None]


class EventBus:
    """Subject of the Observer pattern: keeps subscribers per event type."""

    def __init__(self) -> None:
        self._subscribers: dict[type[DomainEvent], list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._subscribers[event_type].append(handler)  # type: ignore[arg-type]

    def unsubscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._subscribers[event_type].remove(handler)  # type: ignore[arg-type]

    def publish(self, event: DomainEvent) -> None:
        for handler in list(self._subscribers.get(type(event), [])):
            logger.debug("Dispatch %s -> %s", type(event).__name__, handler)
            handler(event)

    def subscribers_of(self, event_type: type[DomainEvent]) -> list[Handler]:
        return list(self._subscribers.get(event_type, []))
