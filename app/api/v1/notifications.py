from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_notification_service, require_staff
from app.schemas.common import CountOut, CreatedOut
from app.schemas.misc import NotificationOut
from app.services.notifications import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"], dependencies=[Depends(require_staff)])
Service = Annotated[NotificationService, Depends(get_notification_service)]


@router.get("", response_model=list[NotificationOut])
def list_notifications(service: Service, unread_only: bool = False):
    return service.list(unread_only=unread_only)


@router.get("/unread-count", response_model=CountOut)
def unread_count(service: Service):
    return CountOut(count=service.unread_count())


@router.post("/read-all", response_model=CountOut)
def read_all(service: Service):
    return CountOut(count=service.mark_all_read())


@router.post("/check", response_model=CreatedOut)
def run_check(service: Service):
    return CreatedOut(created=service.run_checks())


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, service: Service):
    return service.mark_read(notification_id)
