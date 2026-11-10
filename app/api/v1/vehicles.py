"""Vehicle endpoints — thin GRASP Controllers delegating to ``VehicleService``."""
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user, get_vehicle_service, require_admin
from app.models.enums import VehicleStatus
from app.schemas.misc import VehicleHistoryOut
from app.schemas.vehicle import VehicleCreate, VehicleOut, VehicleUpdate
from app.services.vehicle_service import VehicleService

router = APIRouter(prefix="/vehicles", tags=["vehicles"], dependencies=[Depends(get_current_user)])
Service = Annotated[VehicleService, Depends(get_vehicle_service)]
admin_only = [Depends(require_admin)]


@router.get("", response_model=list[VehicleOut])
def list_vehicles(service: Service, status: VehicleStatus | None = None, search: str | None = None):
    return service.list(status=status, search=search)


@router.get("/{vehicle_id}", response_model=VehicleOut)
def get_vehicle(vehicle_id: int, service: Service):
    return service.get(vehicle_id)


@router.get("/{vehicle_id}/history", response_model=VehicleHistoryOut)
def vehicle_history(vehicle_id: int, service: Service):
    return service.history(vehicle_id)


@router.post("", response_model=VehicleOut, status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_vehicle(body: VehicleCreate, service: Service):
    return service.create(body)


@router.put("/{vehicle_id}", response_model=VehicleOut, dependencies=admin_only)
def update_vehicle(vehicle_id: int, body: VehicleUpdate, service: Service):
    return service.update(vehicle_id, body)


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_vehicle(vehicle_id: int, service: Service):
    service.delete(vehicle_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
