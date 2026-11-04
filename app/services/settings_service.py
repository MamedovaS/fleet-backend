"""Business settings provider.

Pattern: **Singleton** — ``SettingsProvider`` has exactly one instance per process
(``__new__`` + lock). It loads settings from the ``app_settings`` table once and keeps
them in an in-memory cache; ``update()`` writes through to the DB and refreshes the
cache. Every consumer (notification checkers, API) therefore sees the same values
without hitting the database on each call.
"""
from __future__ import annotations

import threading

from sqlalchemy.orm import Session

from app.repositories import SettingsRepository
from app.schemas.misc import SettingsOut, SettingsUpdate


class SettingsProvider:
    _instance: SettingsProvider | None = None
    _lock = threading.Lock()

    def __new__(cls) -> SettingsProvider:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._cache = None
                    cls._instance = instance
        return cls._instance

    _cache: SettingsOut | None

    def get(self, session: Session) -> SettingsOut:
        if self._cache is None:
            stored = SettingsRepository(session).as_dict()
            defaults = SettingsOut().model_dump()
            merged = {k: int(stored.get(k, v)) for k, v in defaults.items()}
            self._cache = SettingsOut(**merged)
        return self._cache

    def update(self, session: Session, data: SettingsUpdate) -> SettingsOut:
        repo = SettingsRepository(session)
        for key, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
            repo.upsert(key, str(value))
        session.commit()
        self.invalidate()
        return self.get(session)

    def invalidate(self) -> None:
        self._cache = None


def get_settings_provider() -> SettingsProvider:
    return SettingsProvider()
