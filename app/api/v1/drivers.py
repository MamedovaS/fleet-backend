from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user, get_driver_service, require_admin
from app.models.enums import DriverStatus
from app.schemas.driver import DriverCreate, DriverOut, DriverUpdate
from app.services.driver_service import DriverService

router = APIRouter(prefix="/drivers", tags=["drivers"], dependencies=[Depends(get_current_user)])
Service = Annotated[DriverService, Depends(get_driver_service)]
admin_only = [Depends(require_admin)]


@router.get("", response_model=list[DriverOut])
def list_drivers(service: Service, status: DriverStatus | None = None, search: str | None = None):
    return service.list(status=status, search=search)


@router.get("/{driver_id}", response_model=DriverOut)
def get_driver(driver_id: int, service: Service):
    return service.get(driver_id)


@router.post("", response_model=DriverOut, status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_driver(body: DriverCreate, service: Service):
    return service.create(body)


@router.put("/{driver_id}", response_model=DriverOut, dependencies=admin_only)
def update_driver(driver_id: int, body: DriverUpdate, service: Service):
    return service.update(driver_id, body)


@router.delete("/{driver_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_driver(driver_id: int, service: Service):
    service.delete(driver_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
