"""Notification checkers.

Pattern: **Strategy** — every checker implements the common ``NotificationChecker``
interface (``check(settings, today) -> list[NotificationCandidate]``) and encapsulates
one detection algorithm (maintenance due, insurance expiring, license expiring,
medical check due, mileage-based service). They are interchangeable for the caller.

Pattern: **Composite** — ``CompositeNotificationChecker`` is itself a
``NotificationChecker`` that contains other checkers and merges their results, so
``NotificationService`` treats "one checker" and "all checkers" uniformly.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta

from app.models import Vehicle
from app.models.enums import NotificationType, Severity, VehicleStatus
from app.repositories import (
    DriverRepository,
    InsuranceRepository,
    MaintenanceRepository,
    VehicleRepository,
)
from app.schemas.misc import SettingsOut

MAINTENANCE_TYPE_UA = {
    "oil_change": "заміна оливи",
    "inspection": "техогляд",
    "tire_change": "заміна шин",
    "repair": "ремонт",
    "brake_service": "обслуговування гальм",
    "other": "інше ТО",
}


@dataclass(frozen=True)
class NotificationCandidate:
    type: NotificationType
    severity: Severity
    title: str
    message: str
    entity_type: str
    entity_id: int
    due_date: date | None = None


def severity_for(days_left: int) -> Severity:
    if days_left < 0:
        return Severity.CRITICAL
    if days_left <= 7:
        return Severity.WARNING
    return Severity.INFO


def plural_days(n: int) -> str:
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} день"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} дні"
    return f"{n} днів"


def describe_days(days_left: int) -> str:
    if days_left < 0:
        return f"прострочено на {plural_days(days_left)}"
    if days_left == 0:
        return "спливає сьогодні"
    return f"залишилось {plural_days(days_left)}"


class NotificationChecker(ABC):
    """Strategy interface."""

    name: str = "checker"

    @abstractmethod
    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]: ...


class MaintenanceDueChecker(NotificationChecker):
    name = "maintenance_due"

    def __init__(self, maintenance: MaintenanceRepository):
        self._maintenance = maintenance

    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]:
        horizon = today + timedelta(days=settings.maintenance_reminder_days)
        result = []
        for rec in self._maintenance.scheduled_until(horizon):
            days = (rec.scheduled_date - today).days
            kind = MAINTENANCE_TYPE_UA.get(rec.type.value, rec.type.value)
            result.append(
                NotificationCandidate(
                    type=NotificationType.MAINTENANCE_DUE,
                    severity=severity_for(days),
                    title=f"Заплановане ТО: {rec.vehicle.display_name}",
                    message=(
                        f"{kind.capitalize()} для {rec.vehicle.display_name} "
                        f"запланована на {rec.scheduled_date:%d.%m.%Y} ({describe_days(days)})."
                    ),
                    entity_type="vehicle",
                    entity_id=rec.vehicle_id,
                    due_date=rec.scheduled_date,
                )
            )
        return result


class InsuranceExpiringChecker(NotificationChecker):
    name = "insurance_expiring"

    def __init__(self, insurance: InsuranceRepository):
        self._insurance = insurance

    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]:
        horizon = today + timedelta(days=settings.insurance_reminder_days)
        result = []
        for policy in self._insurance.latest_per_vehicle_and_type():
            vehicle = policy.vehicle
            if vehicle.status == VehicleStatus.DECOMMISSIONED or policy.end_date > horizon:
                continue
            days = (policy.end_date - today).days
            result.append(
                NotificationCandidate(
                    type=NotificationType.INSURANCE_EXPIRING,
                    severity=severity_for(days),
                    title=f"Страховка {policy.policy_type.value}: {vehicle.display_name}",
                    message=(
                        f"Поліс {policy.policy_type.value} №{policy.policy_number} ({policy.provider}) "
                        f"діє до {policy.end_date:%d.%m.%Y} — {describe_days(days)}. Потрібно продовжити."
                    ),
                    entity_type="vehicle",
                    entity_id=vehicle.id,
                    due_date=policy.end_date,
                )
            )
        return result


class LicenseExpiringChecker(NotificationChecker):
    name = "license_expiring"

    def __init__(self, drivers: DriverRepository):
        self._drivers = drivers

    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]:
        horizon = today + timedelta(days=settings.license_reminder_days)
        result = []
        for d in self._drivers.active():
            if d.license_expiry > horizon:
                continue
            days = (d.license_expiry - today).days
            result.append(
                NotificationCandidate(
                    type=NotificationType.LICENSE_EXPIRING,
                    severity=severity_for(days),
                    title=f"Посвідчення водія: {d.full_name}",
                    message=(
                        f"Посвідчення №{d.license_number} дійсне до {d.license_expiry:%d.%m.%Y} "
                        f"({describe_days(days)})."
                    ),
                    entity_type="driver",
                    entity_id=d.id,
                    due_date=d.license_expiry,
                )
            )
        return result


class MedicalCheckChecker(NotificationChecker):
    name = "medical_check_due"

    def __init__(self, drivers: DriverRepository):
        self._drivers = drivers

    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]:
        horizon = today + timedelta(days=settings.medical_reminder_days)
        result = []
        for d in self._drivers.active():
            if d.medical_check_expiry > horizon:
                continue
            days = (d.medical_check_expiry - today).days
            result.append(
                NotificationCandidate(
                    type=NotificationType.MEDICAL_CHECK_DUE,
                    severity=severity_for(days),
                    title=f"Медогляд: {d.full_name}",
                    message=(
                        f"Медичний огляд водія дійсний до {d.medical_check_expiry:%d.%m.%Y} "
                        f"({describe_days(days)}). Необхідно пройти повторний медогляд."
                    ),
                    entity_type="driver",
                    entity_id=d.id,
                    due_date=d.medical_check_expiry,
                )
            )
        return result


class MileageServiceChecker(NotificationChecker):
    """Detects vehicles that drove ``maintenance_interval_km`` since the last service."""

    name = "mileage_service"
    WARNING_THRESHOLD_KM = 500

    def __init__(self, vehicles: VehicleRepository, maintenance: MaintenanceRepository):
        self._vehicles = vehicles
        self._maintenance = maintenance

    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]:
        result = []
        for v in self._vehicles.list():
            candidate = self.check_vehicle(v, settings)
            if candidate:
                result.append(candidate)
        return result

    def check_vehicle(self, vehicle: Vehicle, settings: SettingsOut) -> NotificationCandidate | None:
        if vehicle.status == VehicleStatus.DECOMMISSIONED:
            return None
        last = self._maintenance.last_service_mileage(vehicle.id) or 0
        since = vehicle.mileage - last
        remaining = settings.maintenance_interval_km - since
        if remaining > self.WARNING_THRESHOLD_KM:
            return None
        if remaining < 0:
            detail = f"перевищено інтервал на {-remaining} км"
        else:
            detail = f"до планового ТО залишилось {remaining} км"
        return NotificationCandidate(
            type=NotificationType.MILEAGE_SERVICE,
            severity=Severity.CRITICAL if remaining < 0 else Severity.WARNING,
            title=f"ТО за пробігом: {vehicle.display_name}",
            message=(
                f"Після останнього ТО ({last} км) автомобіль проїхав {since} км "
                f"(інтервал {settings.maintenance_interval_km} км): {detail}."
            ),
            entity_type="vehicle",
            entity_id=vehicle.id,
        )


class CompositeNotificationChecker(NotificationChecker):
    """Composite: runs all child checkers as one."""

    name = "all"

    def __init__(self, children: list[NotificationChecker] | None = None):
        self._children: list[NotificationChecker] = list(children or [])

    def add(self, checker: NotificationChecker) -> CompositeNotificationChecker:
        self._children.append(checker)
        return self

    @property
    def children(self) -> list[NotificationChecker]:
        return list(self._children)

    def check(self, settings: SettingsOut, today: date) -> list[NotificationCandidate]:
        result: list[NotificationCandidate] = []
        for child in self._children:
            result.extend(child.check(settings, today))
        return result
