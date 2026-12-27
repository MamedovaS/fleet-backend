from fastapi import APIRouter

from app.api.v1 import (
    auth,
    drivers,
    expenses,
    insurance,
    maintenance,
    notifications,
    system,
    trips,
    users,
    vehicles,
)

api_router = APIRouter()
for r in (
    auth.router,
    users.router,
    vehicles.router,
    drivers.router,
    trips.router,
    maintenance.router,
    expenses.router,
    insurance.router,
    notifications.router,
    system.settings_router,
    system.dashboard_router,
    system.reports_router,
):
    api_router.include_router(r)
