"""Repositories for smaller aggregates (insurance, notifications, users, settings)."""

from sqlalchemy import select, update

from app.models import AppSetting, InsurancePolicy, Notification, User
from app.models.enums import NotificationType
from app.repositories.base import BaseRepository


class InsuranceRepository(BaseRepository[InsurancePolicy]):
    model = InsurancePolicy

    def filter(self, vehicle_id: int | None = None) -> list[InsurancePolicy]:
        stmt = (
            self.query()
            .where_eq(InsurancePolicy.vehicle_id, vehicle_id)
            .order_by(InsurancePolicy.end_date.desc())
            .build()
        )
        return self.list(stmt)

    def latest_per_vehicle_and_type(self) -> list[InsurancePolicy]:
        """For each (vehicle, policy type) the policy with the latest end date."""
        latest: dict[tuple[int, str], InsurancePolicy] = {}
        for policy in self.list(select(InsurancePolicy)):
            key = (policy.vehicle_id, policy.policy_type.value)
            if key not in latest or policy.end_date > latest[key].end_date:
                latest[key] = policy
        return list(latest.values())


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    def filter(self, unread_only: bool = False) -> list[Notification]:
        stmt = (
            self.query()
            .where_true(Notification.is_read.is_(False), enabled=unread_only)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .build()
        )
        return self.list(stmt)

    def unread_count(self) -> int:
        return self.count(Notification.is_read.is_(False))

    def has_unread(self, type_: NotificationType, entity_type: str, entity_id: int) -> bool:
        stmt = select(Notification).where(
            Notification.type == type_,
            Notification.entity_type == entity_type,
            Notification.entity_id == entity_id,
            Notification.is_read.is_(False),
        )
        return self.first(stmt) is not None

    def mark_all_read(self) -> int:
        result = self.session.execute(
            update(Notification).where(Notification.is_read.is_(False)).values(is_read=True)
        )
        self.session.flush()
        return result.rowcount or 0

    def delete_for_entity(self, entity_type: str, entity_id: int) -> None:
        for n in self.list(
            select(Notification).where(
                Notification.entity_type == entity_type, Notification.entity_id == entity_id
            )
        ):
            self.session.delete(n)
        self.session.flush()


class UserRepository(BaseRepository[User]):
    model = User

    def by_username(self, username: str) -> User | None:
        return self.first(select(User).where(User.username == username))

    def all_ordered(self) -> list[User]:
        return self.list(select(User).order_by(User.id))


class SettingsRepository(BaseRepository[AppSetting]):
    model = AppSetting

    def as_dict(self) -> dict[str, str]:
        return {s.key: s.value for s in self.list()}

    def upsert(self, key: str, value: str) -> None:
        entity = self.get(key)
        if entity is None:
            self.session.add(AppSetting(key=key, value=value))
        else:
            entity.value = value
        self.session.flush()


__all__ = [
    "InsuranceRepository",
    "NotificationRepository",
    "SettingsRepository",
    "UserRepository",
]
