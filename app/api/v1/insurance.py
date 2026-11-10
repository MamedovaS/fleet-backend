from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user, get_insurance_service, require_admin
from app.schemas.insurance import InsuranceCreate, InsuranceOut, InsuranceUpdate
from app.services.expense_service import InsuranceService

router = APIRouter(prefix="/insurance", tags=["insurance"], dependencies=[Depends(get_current_user)])
Service = Annotated[InsuranceService, Depends(get_insurance_service)]
admin_only = [Depends(require_admin)]


@router.get("", response_model=list[InsuranceOut])
def list_policies(service: Service, vehicle_id: int | None = None):
    return service.list(vehicle_id=vehicle_id)


@router.get("/{policy_id}", response_model=InsuranceOut)
def get_policy(policy_id: int, service: Service):
    return service.get(policy_id)


@router.post("", response_model=InsuranceOut, status_code=status.HTTP_201_CREATED, dependencies=admin_only)
def create_policy(body: InsuranceCreate, service: Service):
    return service.create(body)


@router.put("/{policy_id}", response_model=InsuranceOut, dependencies=admin_only)
def update_policy(policy_id: int, body: InsuranceUpdate, service: Service):
    return service.update(policy_id, body)


@router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only)
def delete_policy(policy_id: int, service: Service):
    service.delete(policy_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
