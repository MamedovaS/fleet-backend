from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.domain.events import EventBus, InsurancePolicyCreated
from app.models import Expense, InsurancePolicy
from app.models.enums import ExpenseCategory
from app.repositories import ExpenseRepository, InsuranceRepository, VehicleRepository
from app.schemas.expense import ExpenseCreate, ExpenseUpdate
from app.schemas.insurance import InsuranceCreate, InsuranceUpdate


class ExpenseService:
    def __init__(self, session: Session, expenses: ExpenseRepository, vehicles: VehicleRepository):
        self._session = session
        self._expenses = expenses
        self._vehicles = vehicles

    def list(
        self,
        category: ExpenseCategory | None = None,
        vehicle_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Expense]:
        return self._expenses.filter(category, vehicle_id, date_from, date_to)

    def get(self, expense_id: int) -> Expense:
        e = self._expenses.get(expense_id)
        if e is None:
            raise NotFoundError("Витрату не знайдено")
        return e

    def _ensure_vehicle(self, vehicle_id: int) -> None:
        if self._vehicles.get(vehicle_id) is None:
            raise NotFoundError("Автомобіль не знайдено")

    def create(self, data: ExpenseCreate) -> Expense:
        self._ensure_vehicle(data.vehicle_id)
        payload = data.model_dump()
        if data.category != ExpenseCategory.FUEL:
            payload["liters"] = None
        expense = self._expenses.add(Expense(**payload))
        self._session.commit()
        return expense

    def update(self, expense_id: int, data: ExpenseUpdate) -> Expense:
        expense = self.get(expense_id)
        changes = data.model_dump(exclude_unset=True)
        if changes.get("vehicle_id") is not None:
            self._ensure_vehicle(changes["vehicle_id"])
        nullable = {"description", "liters", "odometer"}
        changes = {k: v for k, v in changes.items() if v is not None or k in nullable}
        self._expenses.update(expense, changes)
        self._session.commit()
        self._session.refresh(expense)
        return expense

    def delete(self, expense_id: int) -> None:
        self._expenses.delete(self.get(expense_id))
        self._session.commit()


class InsuranceService:
    def __init__(
        self,
        session: Session,
        insurance: InsuranceRepository,
        vehicles: VehicleRepository,
        events: EventBus,
    ):
        self._session = session
        self._insurance = insurance
        self._vehicles = vehicles
        self._events = events

    def list(self, vehicle_id: int | None = None) -> list[InsurancePolicy]:
        return self._insurance.filter(vehicle_id=vehicle_id)

    def get(self, policy_id: int) -> InsurancePolicy:
        p = self._insurance.get(policy_id)
        if p is None:
            raise NotFoundError("Страховий поліс не знайдено")
        return p

    def create(self, data: InsuranceCreate) -> InsurancePolicy:
        if self._vehicles.get(data.vehicle_id) is None:
            raise NotFoundError("Автомобіль не знайдено")
        policy = self._insurance.add(InsurancePolicy(**data.model_dump()))
        self._events.publish(
            InsurancePolicyCreated(
                policy_id=policy.id,
                vehicle_id=policy.vehicle_id,
                cost=policy.cost,
                start_date=policy.start_date,
                description=f"Страховка {policy.policy_type.value} №{policy.policy_number} ({policy.provider})",
            )
        )
        self._session.commit()
        return policy

    def update(self, policy_id: int, data: InsuranceUpdate) -> InsurancePolicy:
        policy = self.get(policy_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if "vehicle_id" in changes and self._vehicles.get(changes["vehicle_id"]) is None:
            raise NotFoundError("Автомобіль не знайдено")
        self._insurance.update(policy, changes)
        self._session.commit()
        self._session.refresh(policy)
        return policy

    def delete(self, policy_id: int) -> None:
        self._insurance.delete(self.get(policy_id))
        self._session.commit()
