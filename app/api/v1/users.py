from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import AdminUser, get_user_service, require_admin
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(require_admin)])
Service = Annotated[UserService, Depends(get_user_service)]


@router.get("", response_model=list[UserOut])
def list_users(service: Service):
    return service.list()


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, service: Service):
    return service.get(user_id)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, service: Service):
    return service.create(body)


@router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserUpdate, service: Service, current: AdminUser):
    return service.update(user_id, body, current)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, service: Service, current: AdminUser):
    service.delete(user_id, current)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
