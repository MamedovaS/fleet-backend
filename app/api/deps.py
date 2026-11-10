"""Dependency Injection wiring (composition root for request scope).

FastAPI ``Depends`` builds every service with its repositories and collaborators for
the current request/DB session. Routers depend on *services*, services depend on
*repositories* and abstractions (``EventBus``, ``TripValidator``,
``NotificationChecker``) — never the other way round (Dependency Inversion).
"""
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.domain.events import EventBus
from app.domain.trip_validation import build_trip_validation_chain
from app.models import User
from app.models.enums import UserRole
from app.repositories import (
    DriverRepository,
    ExpenseRepository,
    InsuranceRepository,
    MaintenanceRepository,
    NotificationRepository,
    TripRepository,
    UserRepository,
    VehicleRepository,
)
from app.services.dashboard_facade import DashboardFacade
from app.services.driver_service import DriverService
from app.services.event_handlers import build_event_bus
from app.services.expense_service import ExpenseService, InsuranceService
from app.services.maintenance_service import MaintenanceService
from app.services.notifications import NotificationService, build_notification_service
from app.services.report_service import ReportService
from app.services.settings_service import SettingsProvider, get_settings_provider
from app.services.trip_service import TripService
from app.services.user_service import AuthService, UserService
from app.services.vehicle_service import VehicleService

DbSession = Annotated[Session, Depends(get_db)]

_bearer = HTTPBearer(auto_error=False)


# --- auth ------------------------------------------------------------------
def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(UserRepository(db))


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    if creds is None or not creds.credentials:
        raise AuthenticationError("Потрібна авторизація")
    return auth.user_from_token(creds.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    def checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise PermissionDeniedError("Недостатньо прав для виконання операції")
        return user

    return checker


require_admin = require_roles(UserRole.ADMIN)
require_staff = require_roles(UserRole.ADMIN, UserRole.DISPATCHER)
AdminUser = Annotated[User, Depends(require_admin)]


# --- infrastructure ----------------------------------------------------------
def get_event_bus(db: DbSession) -> EventBus:
    return build_event_bus(db)


EventBusDep = Annotated[EventBus, Depends(get_event_bus)]


# --- services ----------------------------------------------------------------
def get_vehicle_service(db: DbSession) -> VehicleService:
    return VehicleService(
        db,
        VehicleRepository(db),
        TripRepository(db),
        MaintenanceRepository(db),
        ExpenseRepository(db),
        InsuranceRepository(db),
        NotificationRepository(db),
    )


def get_driver_service(db: DbSession) -> DriverService:
    return DriverService(db, DriverRepository(db), TripRepository(db), NotificationRepository(db))


def get_trip_service(db: DbSession, bus: EventBusDep) -> TripService:
    trips = TripRepository(db)
    return TripService(
        db, trips, VehicleRepository(db), DriverRepository(db), build_trip_validation_chain(trips), bus
    )


def get_maintenance_service(db: DbSession, bus: EventBusDep) -> MaintenanceService:
    return MaintenanceService(db, MaintenanceRepository(db), VehicleRepository(db), bus)


def get_expense_service(db: DbSession) -> ExpenseService:
    return ExpenseService(db, ExpenseRepository(db), VehicleRepository(db))


def get_insurance_service(db: DbSession, bus: EventBusDep) -> InsuranceService:
    return InsuranceService(db, InsuranceRepository(db), VehicleRepository(db), bus)


def get_notification_service(db: DbSession) -> NotificationService:
    return build_notification_service(db)


def get_user_service(db: DbSession) -> UserService:
    return UserService(db, UserRepository(db))


def get_report_service(db: DbSession) -> ReportService:
    return ReportService(db)


def get_dashboard_facade(
    db: DbSession, notifications: Annotated[NotificationService, Depends(get_notification_service)]
) -> DashboardFacade:
    return DashboardFacade(
        VehicleRepository(db),
        DriverRepository(db),
        TripRepository(db),
        MaintenanceRepository(db),
        ExpenseRepository(db),
        notifications,
    )


SettingsProviderDep = Annotated[SettingsProvider, Depends(get_settings_provider)]
