from typing import Annotated

from fastapi import APIRouter, Body, Depends, Response, status

from app.api.deps import get_maintenance_service, require_staff
from app.models.enums import MaintenanceStatus
from app.schemas.maintenance import MaintenanceComplete, MaintenanceCreate, MaintenanceOut, MaintenanceUpdate
from app.services.maintenance_service import MaintenanceService

router = APIRouter(prefix="/maintenance", tags=["maintenance"], dependencies=[Depends(require_staff)])
Service = Annotated[MaintenanceService, Depends(get_maintenance_service)]


@router.get("", response_model=list[MaintenanceOut])
def list_maintenance(service: Service, status: MaintenanceStatus | None = None, vehicle_id: int | None = None):
    return service.list(status=status, vehicle_id=vehicle_id)


@router.get("/{record_id}", response_model=MaintenanceOut)
def get_maintenance(record_id: int, service: Service):
    return service.get(record_id)


@router.post("", response_model=MaintenanceOut, status_code=status.HTTP_201_CREATED)
def create_maintenance(body: MaintenanceCreate, service: Service):
    return service.create(body)


@router.put("/{record_id}", response_model=MaintenanceOut)
def update_maintenance(record_id: int, body: MaintenanceUpdate, service: Service):
    return service.update(record_id, body)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_maintenance(record_id: int, service: Service):
    service.delete(record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{record_id}/start", response_model=MaintenanceOut)
def start_maintenance(record_id: int, service: Service):
    return service.start(record_id)


@router.post("/{record_id}/complete", response_model=MaintenanceOut)
def complete_maintenance(
    record_id: int, service: Service, body: Annotated[MaintenanceComplete | None, Body()] = None
):
    return service.complete(record_id, body or MaintenanceComplete())
