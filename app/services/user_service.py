from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models import User
from app.repositories import UserRepository
from app.schemas.user import UserCreate, UserUpdate


class AuthService:
    def __init__(self, users: UserRepository):
        self._users = users

    def login(self, username: str, password: str) -> tuple[str, User]:
        user = self._users.by_username(username.strip())
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("Невірний логін або пароль")
        if not user.is_active:
            raise AuthenticationError("Обліковий запис деактивовано")
        return create_access_token(user.id, user.role.value), user

    def user_from_token(self, token: str) -> User:
        payload = decode_access_token(token)
        if not payload or "sub" not in payload:
            raise AuthenticationError("Недійсний або прострочений токен")
        user = self._users.get(int(payload["sub"]))
        if user is None or not user.is_active:
            raise AuthenticationError("Користувача не знайдено або деактивовано")
        return user


class UserService:
    def __init__(self, session: Session, users: UserRepository):
        self._session = session
        self._users = users

    def list(self) -> list[User]:
        return self._users.all_ordered()

    def get(self, user_id: int) -> User:
        user = self._users.get(user_id)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        return user

    def create(self, data: UserCreate) -> User:
        if self._users.exists_by(User.username, data.username):
            raise ConflictError(f"Користувач {data.username} вже існує")
        payload = data.model_dump(exclude={"password"})
        user = self._users.add(User(**payload, password_hash=hash_password(data.password)))
        self._session.commit()
        return user

    def update(self, user_id: int, data: UserUpdate, current: User) -> User:
        user = self.get(user_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if "username" in changes and self._users.exists_by(User.username, changes["username"], user_id):
            raise ConflictError(f"Користувач {changes['username']} вже існує")
        if user.id == current.id and (changes.get("is_active") is False or changes.get("role") not in (None, user.role)):
            raise ConflictError("Неможливо деактивувати себе або змінити власну роль")
        if "password" in changes:
            changes["password_hash"] = hash_password(changes.pop("password"))
        self._users.update(user, changes)
        self._session.commit()
        return user

    def delete(self, user_id: int, current: User) -> None:
        user = self.get(user_id)
        if user.id == current.id:
            raise ConflictError("Неможливо видалити власний обліковий запис")
        self._users.delete(user)
        self._session.commit()
