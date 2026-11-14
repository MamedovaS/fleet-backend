"""Test fixtures: isolated in-memory SQLite database recreated for every test."""
import os

os.environ["FLEET_DATABASE_URL"] = "sqlite://"
os.environ["FLEET_SEED_DEMO_DATA"] = "false"
os.environ["FLEET_ENABLE_SCHEDULER"] = "false"
os.environ["FLEET_BCRYPT_ROUNDS"] = "4"

from datetime import date, datetime, timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_users  # noqa: E402
from app.services.settings_service import SettingsProvider  # noqa: E402

API = "/api/v1"


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as s:
        seed_users(s)
    SettingsProvider().invalidate()
    yield
    SettingsProvider().invalidate()


@pytest.fixture
def db():
    with SessionLocal() as s:
        yield s


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    r = client.post(f"{API}/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client) -> dict[str, str]:
    return _login(client, "admin", "admin123")


@pytest.fixture
def dispatcher(client) -> dict[str, str]:
    return _login(client, "dispatcher", "dispatcher123")


_counter = {"n": 0}


def _next() -> int:
    _counter["n"] += 1
    return _counter["n"]


@pytest.fixture
def make_vehicle(client, admin):
    def factory(**overrides) -> dict:
        n = _next()
        body = {
            "make": "Renault",
            "model": "Master",
            "year": 2020,
            "vin": f"VF1MA0009621{n:05d}",
            "license_plate": f"AA{n:04d}BB",
            "fuel_type": "diesel",
            "technical_condition": "good",
            "mileage": 50000,
            "fuel_consumption": 9.5,
        }
        body.update(overrides)
        r = client.post(f"{API}/vehicles", json=body, headers=admin)
        assert r.status_code == 201, r.text
        return r.json()

    return factory


@pytest.fixture
def make_driver(client, admin):
    def factory(**overrides) -> dict:
        n = _next()
        today = date.today()
        body = {
            "full_name": f"Водій Тестовий {n}",
            "phone": "+380501112233",
            "license_number": f"ВХА{n:06d}",
            "license_categories": "B,C",
            "license_expiry": (today + timedelta(days=800)).isoformat(),
            "experience_years": 5,
            "medical_check_date": (today - timedelta(days=30)).isoformat(),
            "medical_check_expiry": (today + timedelta(days=335)).isoformat(),
        }
        body.update(overrides)
        r = client.post(f"{API}/drivers", json=body, headers=admin)
        assert r.status_code == 201, r.text
        return r.json()

    return factory


@pytest.fixture
def make_trip(client, dispatcher, make_vehicle, make_driver):
    def factory(vehicle: dict | None = None, driver: dict | None = None, **overrides) -> dict:
        vehicle = vehicle or make_vehicle()
        driver = driver or make_driver()
        body = {
            "vehicle_id": vehicle["id"],
            "driver_id": driver["id"],
            "departure_at": (datetime.now() + timedelta(hours=1)).replace(microsecond=0).isoformat(),
            "route_from": "Київ",
            "route_to": "Житомир",
            "purpose": "Доставка",
        }
        body.update(overrides)
        r = client.post(f"{API}/trips", json=body, headers=dispatcher)
        assert r.status_code == 201, r.text
        return r.json()

    return factory
