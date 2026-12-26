"""Subscribers (observers) of domain events.

Pattern: **Observer** — concrete observers reacting to events published on the
``EventBus``. Each class has a single responsibility:

* ``ExpenseRecorder``         — MaintenanceCompleted / InsurancePolicyCreated -> new Expense
* ``VehicleMileageUpdater``   — TripCompleted / MaintenanceCompleted -> vehicle.mileage
* ``MileageServiceMonitor``   — TripCompleted -> mileage-based service notification
* ``ServiceNotificationResolver`` — MaintenanceCompleted -> mark related alerts read

``build_event_bus()`` wires subscribers for one unit of work (one DB session); it is
injected into services via FastAPI ``Depends`` (Dependency Inversion).
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Expense, Notification
from app.models.enums import ExpenseCategory, NotificationType
from app.domain.events import (
    EventBus,
    InsurancePolicyCreated,
    MaintenanceCompleted,
    TripCompleted,
)
from app.repositories import (
    ExpenseRepository,
    MaintenanceRepository,
    NotificationRepository,
    VehicleRepository,
)
from app.services.notifications.checkers import MileageServiceChecker
from app.services.notifications.service import NotificationService, build_notification_service
from app.services.settings_service import SettingsProvider


class ExpenseRecorder:
    """GRASP Creator: records Expense entities derived from other operations."""

    def __init__(self, expenses: ExpenseRepository):
        self._expenses = expenses

    def on_maintenance_completed(self, event: MaintenanceCompleted) -> None:
        if event.cost <= 0:
            return
        self._expenses.add(
            Expense(
                vehicle_id=event.vehicle_id,
                category=ExpenseCategory.MAINTENANCE,
                amount=round(event.cost, 2),
                date=event.completed_date,
                description=f"ТО #{event.record_id}: {event.description}",
                odometer=event.mileage_at_service,
            )
        )

    def on_insurance_created(self, event: InsurancePolicyCreated) -> None:
        if event.cost <= 0:
            return
        self._expenses.add(
            Expense(
                vehicle_id=event.vehicle_id,
                category=ExpenseCategory.INSURANCE,
                amount=round(event.cost, 2),
                date=event.start_date,
                description=event.description,
            )
        )


class VehicleMileageUpdater:
    def __init__(self, vehicles: VehicleRepository):
        self._vehicles = vehicles

    def _raise_mileage(self, vehicle_id: int, mileage: int | None) -> None:
        vehicle = self._vehicles.get(vehicle_id)
        if vehicle is not None and mileage is not None and mileage > vehicle.mileage:
            vehicle.mileage = mileage

    def on_trip_completed(self, event: TripCompleted) -> None:
        self._raise_mileage(event.vehicle_id, event.end_mileage)

    def on_maintenance_completed(self, event: MaintenanceCompleted) -> None:
        self._raise_mileage(event.vehicle_id, event.mileage_at_service)


class MileageServiceMonitor:
    """After each completed trip checks whether mileage-based service is due."""

    def __init__(
        self,
        session: Session,
        vehicles: VehicleRepository,
        checker: MileageServiceChecker,
        notifications: NotificationService,
        settings: SettingsProvider,
    ):
        self._session = session
        self._vehicles = vehicles
        self._checker = checker
        self._notifications = notifications
        self._settings = settings

    def on_trip_completed(self, event: TripCompleted) -> None:
        vehicle = self._vehicles.get(event.vehicle_id)
        if vehicle is None:
            return
        candidate = self._checker.check_vehicle(vehicle, self._settings.get(self._session))
        if candidate is not None:
            self._notifications.save_candidates([candidate])


class ServiceNotificationResolver:
    """When maintenance is done, related unread service alerts become obsolete."""

    def __init__(self, notifications: NotificationRepository):
        self._notifications = notifications

    def on_maintenance_completed(self, event: MaintenanceCompleted) -> None:
        stmt = select(Notification).where(
            Notification.entity_type == "vehicle",
            Notification.entity_id == event.vehicle_id,
            Notification.type.in_([NotificationType.MAINTENANCE_DUE, NotificationType.MILEAGE_SERVICE]),
            Notification.is_read.is_(False),
        )
        for n in self._notifications.list(stmt):
            n.is_read = True


def build_event_bus(session: Session) -> EventBus:
    bus = EventBus()
    vehicles = VehicleRepository(session)
    maintenance = MaintenanceRepository(session)

    expense_recorder = ExpenseRecorder(ExpenseRepository(session))
    mileage_updater = VehicleMileageUpdater(vehicles)
    mileage_monitor = MileageServiceMonitor(
        session,
        vehicles,
        MileageServiceChecker(vehicles, maintenance),
        build_notification_service(session),
        SettingsProvider(),
    )
    resolver = ServiceNotificationResolver(NotificationRepository(session))

    # order matters: mileage must be updated before the service check
    bus.subscribe(TripCompleted, mileage_updater.on_trip_completed)
    bus.subscribe(TripCompleted, mileage_monitor.on_trip_completed)

    bus.subscribe(MaintenanceCompleted, mileage_updater.on_maintenance_completed)
    bus.subscribe(MaintenanceCompleted, expense_recorder.on_maintenance_completed)
    bus.subscribe(MaintenanceCompleted, resolver.on_maintenance_completed)

    bus.subscribe(InsurancePolicyCreated, expense_recorder.on_insurance_created)
    return bus
