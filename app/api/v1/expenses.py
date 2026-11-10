from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_expense_service, require_staff
from app.models.enums import ExpenseCategory
from app.schemas.expense import ExpenseCreate, ExpenseOut, ExpenseUpdate
from app.services.expense_service import ExpenseService

router = APIRouter(prefix="/expenses", tags=["expenses"], dependencies=[Depends(require_staff)])
Service = Annotated[ExpenseService, Depends(get_expense_service)]


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    service: Service,
    category: ExpenseCategory | None = None,
    vehicle_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    return service.list(category, vehicle_id, date_from, date_to)


@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: int, service: Service):
    return service.get(expense_id)


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(body: ExpenseCreate, service: Service):
    return service.create(body)


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: int, body: ExpenseUpdate, service: Service):
    return service.update(expense_id, body)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense_id: int, service: Service):
    service.delete(expense_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
