from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_trip_service, require_staff
from app.models.enums import TripStatus
from app.schemas.trip import TripComplete, TripCreate, TripOut, TripUpdate
from app.services.trip_service import TripService

router = APIRouter(prefix="/trips", tags=["trips"], dependencies=[Depends(require_staff)])
Service = Annotated[TripService, Depends(get_trip_service)]


@router.get("", response_model=list[TripOut])
def list_trips(
    service: Service,
    status: TripStatus | None = None,
    vehicle_id: int | None = None,
    driver_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    return service.list(status, vehicle_id, driver_id, date_from, date_to)


@router.get("/{trip_id}", response_model=TripOut)
def get_trip(trip_id: int, service: Service):
    return service.get(trip_id)


@router.post("", response_model=TripOut, status_code=status.HTTP_201_CREATED)
def create_trip(body: TripCreate, service: Service):
    return service.create(body)


@router.put("/{trip_id}", response_model=TripOut)
def update_trip(trip_id: int, body: TripUpdate, service: Service):
    return service.update(trip_id, body)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(trip_id: int, service: Service):
    service.delete(trip_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{trip_id}/start", response_model=TripOut)
def start_trip(trip_id: int, service: Service):
    return service.start(trip_id)


@router.post("/{trip_id}/complete", response_model=TripOut)
def complete_trip(trip_id: int, body: TripComplete, service: Service):
    return service.complete(trip_id, body)


@router.post("/{trip_id}/cancel", response_model=TripOut)
def cancel_trip(trip_id: int, service: Service):
    return service.cancel(trip_id)
