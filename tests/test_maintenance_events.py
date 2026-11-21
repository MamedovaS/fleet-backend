from datetime import date, timedelta

from app.domain.events import EventBus, MaintenanceCompleted
from tests.conftest import API


def _create_maintenance(client, headers, vehicle, **kw):
    body = {
        "vehicle_id": vehicle["id"],
        "type": "oil_change",
        "description": "Заміна оливи",
        "scheduled_date": date.today().isoformat(),
        "service_provider": "СТО",
    }
    body.update(kw)
    r = client.post(f"{API}/maintenance", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_maintenance_start_and_complete_creates_expense(client, dispatcher, make_vehicle):
    v = make_vehicle(mileage=30000)
    rec = _create_maintenance(client, dispatcher, v)
    assert rec["status"] == "scheduled"
    assert rec["vehicle"]["id"] == v["id"]

    r = client.post(f"{API}/maintenance/{rec['id']}/start", headers=dispatcher)
    assert r.status_code == 200 and r.json()["status"] == "in_progress"
    assert client.get(f"{API}/vehicles/{v['id']}", headers=dispatcher).json()["status"] == "maintenance"

    r = client.post(
        f"{API}/maintenance/{rec['id']}/complete",
        json={"cost": 2500.5, "mileage_at_service": 30100},
        headers=dispatcher,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "completed"
    assert data["completed_date"] == date.today().isoformat()

    vehicle = client.get(f"{API}/vehicles/{v['id']}", headers=dispatcher).json()
    assert vehicle["status"] == "available"
    assert vehicle["mileage"] == 30100  # observer raised mileage

    expenses = client.get(f"{API}/expenses?vehicle_id={v['id']}&category=maintenance", headers=dispatcher).json()
    assert len(expenses) == 1
    assert expenses[0]["amount"] == 2500.5
    assert expenses[0]["vehicle"]["license_plate"] == v["license_plate"]


def test_maintenance_complete_without_cost_creates_no_expense(client, dispatcher, make_vehicle):
    v = make_vehicle()
    rec = _create_maintenance(client, dispatcher, v)
    r = client.post(f"{API}/maintenance/{rec['id']}/complete", json={}, headers=dispatcher)
    assert r.status_code == 200
    assert client.get(f"{API}/expenses?vehicle_id={v['id']}", headers=dispatcher).json() == []
    # completing twice is a conflict
    assert client.post(f"{API}/maintenance/{rec['id']}/complete", json={}, headers=dispatcher).status_code == 409


def test_insurance_creation_creates_expense(client, admin, make_vehicle):
    v = make_vehicle()
    today = date.today()
    r = client.post(
        f"{API}/insurance",
        json={
            "vehicle_id": v["id"],
            "provider": "ARX",
            "policy_number": "ЕР-123",
            "policy_type": "OSAGO",
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=365)).isoformat(),
            "cost": 2100,
        },
        headers=admin,
    )
    assert r.status_code == 201
    assert r.json()["vehicle"]["id"] == v["id"]
    expenses = client.get(f"{API}/expenses?category=insurance", headers=admin).json()
    assert len(expenses) == 1 and expenses[0]["amount"] == 2100
    assert expenses[0]["description"] == "Страховка ОСЦПВ №ЕР-123 (ARX)"


def test_vehicle_history(client, dispatcher, make_vehicle, make_trip):
    v = make_vehicle()
    make_trip(vehicle=v)
    _create_maintenance(client, dispatcher, v)
    r = client.get(f"{API}/vehicles/{v['id']}/history", headers=dispatcher)
    assert r.status_code == 200
    data = r.json()
    assert set(data) == {"vehicle", "trips", "maintenance", "expenses", "insurance"}
    assert len(data["trips"]) == 1 and len(data["maintenance"]) == 1


def test_event_bus_dispatches_to_subscribers():
    bus = EventBus()
    received = []
    bus.subscribe(MaintenanceCompleted, received.append)
    event = MaintenanceCompleted(
        record_id=1, vehicle_id=1, cost=1.0, completed_date=date.today(), mileage_at_service=None, description="x"
    )
    bus.publish(event)
    assert received == [event]
