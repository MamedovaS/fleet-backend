from datetime import date, timedelta

from tests.conftest import API

VEHICLE = {
    "make": "Ford",
    "model": "Transit",
    "year": 2022,
    "vin": "WF0XXXTTGXNA45612",
    "license_plate": "KA9090AB",
    "fuel_type": "diesel",
}


def test_dispatcher_cannot_create_vehicle(client, dispatcher):
    r = client.post(f"{API}/vehicles", json=VEHICLE, headers=dispatcher)
    assert r.status_code == 403


def test_admin_can_create_vehicle_and_dispatcher_can_read(client, admin, dispatcher):
    r = client.post(f"{API}/vehicles", json=VEHICLE, headers=admin)
    assert r.status_code == 201
    vid = r.json()["id"]
    assert r.json()["status"] == "available"
    assert client.get(f"{API}/vehicles/{vid}", headers=dispatcher).status_code == 200
    assert client.put(f"{API}/vehicles/{vid}", json={"mileage": 10}, headers=dispatcher).status_code == 403
    assert client.delete(f"{API}/vehicles/{vid}", headers=dispatcher).status_code == 403


def test_duplicate_vin_conflict(client, admin):
    assert client.post(f"{API}/vehicles", json=VEHICLE, headers=admin).status_code == 201
    r = client.post(f"{API}/vehicles", json={**VEHICLE, "license_plate": "AA0000AA"}, headers=admin)
    assert r.status_code == 409


def test_dispatcher_cannot_manage_drivers_users_settings_insurance(client, dispatcher, make_vehicle):
    today = date.today()
    driver = {
        "full_name": "Тест",
        "phone": "+380000000000",
        "license_number": "AAA000001",
        "license_categories": "B",
        "license_expiry": (today + timedelta(days=100)).isoformat(),
        "medical_check_date": today.isoformat(),
        "medical_check_expiry": (today + timedelta(days=100)).isoformat(),
    }
    assert client.post(f"{API}/drivers", json=driver, headers=dispatcher).status_code == 403
    assert client.get(f"{API}/users", headers=dispatcher).status_code == 403
    assert client.put(f"{API}/settings", json={"maintenance_interval_km": 5000}, headers=dispatcher).status_code == 403
    assert client.get(f"{API}/settings", headers=dispatcher).status_code == 200
    v = make_vehicle()
    policy = {
        "vehicle_id": v["id"],
        "provider": "ARX",
        "policy_number": "1",
        "policy_type": "OSAGO",
        "start_date": today.isoformat(),
        "end_date": (today + timedelta(days=365)).isoformat(),
        "cost": 100,
    }
    assert client.post(f"{API}/insurance", json=policy, headers=dispatcher).status_code == 403


def test_admin_user_crud(client, admin):
    r = client.post(
        f"{API}/users",
        json={"username": "operator", "full_name": "Оператор", "role": "dispatcher", "password": "secret1"},
        headers=admin,
    )
    assert r.status_code == 201
    uid = r.json()["id"]
    assert "password" not in r.json()
    login = client.post(f"{API}/auth/login", json={"username": "operator", "password": "secret1"})
    assert login.status_code == 200
    assert client.put(f"{API}/users/{uid}", json={"full_name": "Новий"}, headers=admin).json()["full_name"] == "Новий"
    assert client.delete(f"{API}/users/{uid}", headers=admin).status_code == 204
    assert len(client.get(f"{API}/users", headers=admin).json()) == 2


def test_settings_update_by_admin(client, admin):
    r = client.get(f"{API}/settings", headers=admin)
    assert r.json() == {
        "maintenance_interval_km": 10000,
        "maintenance_reminder_days": 14,
        "insurance_reminder_days": 30,
        "license_reminder_days": 30,
        "medical_reminder_days": 30,
    }
    r = client.put(f"{API}/settings", json={"maintenance_interval_km": 15000}, headers=admin)
    assert r.status_code == 200
    assert r.json()["maintenance_interval_km"] == 15000
    assert client.get(f"{API}/settings", headers=admin).json()["maintenance_interval_km"] == 15000
