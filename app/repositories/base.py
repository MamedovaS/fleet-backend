"""Generic repository (data-access layer).

GRASP **Pure Fabrication** / **Indirection**: repositories are not domain concepts;
they exist to isolate persistence from business logic, so services depend on a
small abstraction instead of on SQLAlchemy queries scattered everywhere.
"""
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.repositories.query_builder import QueryBuilder

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, session: Session):
        self.session = session

    # --- queries -----------------------------------------------------------
    def query(self) -> QueryBuilder[ModelT]:
        return QueryBuilder(self.model)

    def get(self, entity_id: Any) -> ModelT | None:
        return self.session.get(self.model, entity_id)

    def list(self, stmt: Select | None = None) -> list[ModelT]:
        stmt = stmt if stmt is not None else select(self.model)
        return list(self.session.scalars(stmt).all())

    def first(self, stmt: Select) -> ModelT | None:
        return self.session.scalars(stmt.limit(1)).first()

    def count(self, *conditions: Any) -> int:
        stmt = select(func.count()).select_from(self.model)
        for cond in conditions:
            stmt = stmt.where(cond)
        return int(self.session.scalar(stmt) or 0)

    def exists_by(self, column: Any, value: Any, exclude_id: int | None = None) -> bool:
        stmt = select(self.model).where(column == value)
        if exclude_id is not None:
            stmt = stmt.where(self.model.id != exclude_id)  # type: ignore[attr-defined]
        return self.first(stmt) is not None

    # --- commands ----------------------------------------------------------
    def add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        self.session.flush()
        return entity

    def update(self, entity: ModelT, data: dict[str, Any]) -> ModelT:
        for key, value in data.items():
            setattr(entity, key, value)
        self.session.flush()
        return entity

    def delete(self, entity: ModelT) -> None:
        self.session.delete(entity)
        self.session.flush()
