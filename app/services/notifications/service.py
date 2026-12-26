"""Notification use cases (read/mark/check)."""
from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import Notification
from app.repositories import (
    DriverRepository,
    InsuranceRepository,
    MaintenanceRepository,
    NotificationRepository,
    VehicleRepository,
)
from app.services.notifications.checkers import (
    CompositeNotificationChecker,
    InsuranceExpiringChecker,
    LicenseExpiringChecker,
    MaintenanceDueChecker,
    MedicalCheckChecker,
    MileageServiceChecker,
    NotificationCandidate,
    NotificationChecker,
)
from app.services.settings_service import SettingsProvider


class NotificationService:
    def __init__(
        self,
        session: Session,
        notifications: NotificationRepository,
        checker: NotificationChecker,
        settings: SettingsProvider,
    ):
        self._session = session
        self._notifications = notifications
        self._checker = checker
        self._settings = settings

    # --- queries -----------------------------------------------------------
    def list(self, unread_only: bool = False) -> list[Notification]:
        return self._notifications.filter(unread_only=unread_only)

    def unread_count(self) -> int:
        return self._notifications.unread_count()

    # --- commands ----------------------------------------------------------
    def mark_read(self, notification_id: int) -> Notification:
        n = self._notifications.get(notification_id)
        if n is None:
            raise NotFoundError("Сповіщення не знайдено")
        n.is_read = True
        self._session.commit()
        return n

    def mark_all_read(self) -> int:
        count = self._notifications.mark_all_read()
        self._session.commit()
        return count

    def save_candidates(self, candidates: list[NotificationCandidate]) -> int:
        """Persist candidates, skipping those with an existing unread duplicate.

        GRASP Creator: the service that aggregates notifications creates them.
        """
        created = 0
        for c in candidates:
            if self._notifications.has_unread(c.type, c.entity_type, c.entity_id):
                continue
            self._notifications.add(
                Notification(
                    type=c.type,
                    severity=c.severity,
                    title=c.title,
                    message=c.message,
                    entity_type=c.entity_type,
                    entity_id=c.entity_id,
                    due_date=c.due_date,
                )
            )
            created += 1
        return created

    def run_checks(self, today: date | None = None) -> int:
        settings = self._settings.get(self._session)
        candidates = self._checker.check(settings, today or date.today())
        created = self.save_candidates(candidates)
        self._session.commit()
        return created


def build_default_checker(session: Session) -> CompositeNotificationChecker:
    vehicles = VehicleRepository(session)
    maintenance = MaintenanceRepository(session)
    drivers = DriverRepository(session)
    return CompositeNotificationChecker(
        [
            MaintenanceDueChecker(maintenance),
            InsuranceExpiringChecker(InsuranceRepository(session)),
            LicenseExpiringChecker(drivers),
            MedicalCheckChecker(drivers),
            MileageServiceChecker(vehicles, maintenance),
        ]
    )


def build_notification_service(session: Session) -> NotificationService:
    return NotificationService(
        session, NotificationRepository(session), build_default_checker(session), SettingsProvider()
    )
