"""Settings, dashboard and reports endpoints."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import (
    DbSession,
    SettingsProviderDep,
    get_dashboard_facade,
    get_report_service,
    require_admin,
    require_staff,
)
from app.schemas.misc import DashboardOut, SettingsOut, SettingsUpdate
from app.services.dashboard_facade import DashboardFacade
from app.services.report_service import ReportService

settings_router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_staff)])


@settings_router.get("", response_model=SettingsOut)
def get_settings(db: DbSession, provider: SettingsProviderDep):
    return provider.get(db)


@settings_router.put("", response_model=SettingsOut, dependencies=[Depends(require_admin)])
def update_settings(body: SettingsUpdate, db: DbSession, provider: SettingsProviderDep):
    return provider.update(db, body)


dashboard_router = APIRouter(prefix="/dashboard", tags=["dashboard"], dependencies=[Depends(require_staff)])


@dashboard_router.get("", response_model=DashboardOut)
def dashboard(facade: Annotated[DashboardFacade, Depends(get_dashboard_facade)]):
    return facade.overview()


reports_router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(require_staff)])


@reports_router.get(
    "/{report_name}",
    summary="Звіт: utilization | costs | usage-analytics",
    responses={200: {"content": {"application/json": {}, "text/csv": {}}}},
)
def get_report(
    report_name: str,
    service: Annotated[ReportService, Depends(get_report_service)],
    date_from: date | None = None,
    date_to: date | None = None,
    fmt: Annotated[str, Query(alias="format")] = "json",
):
    exported = service.build(report_name, date_from, date_to, fmt)
    headers = {}
    if exported.filename:
        headers["Content-Disposition"] = f'attachment; filename="{exported.filename}"'
    return Response(content=exported.content, media_type=exported.media_type, headers=headers)
