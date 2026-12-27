from datetime import date, datetime, timedelta

import pytest

from tests.conftest import API


def _trip_body(vehicle, driver, **kw):
    body = {
        "vehicle_id": vehicle["id"],
        "driver_id": driver["id"],
        "departure_at": (datetime.now() + timedelta(hours=2)).replace(microsecond=0).isoformat(),
        "route_from": "Київ",
        "route_to": "Львів",
    }
    body.update(kw)
    return body


# --- Chain of Responsibility ---------------------------------------------------
def test_create_trip_ok(client, dispatcher, make_vehicle, make_driver):
    v, d = make_vehicle(), make_driver()
    r = client.post(f"{API}/trips", json=_trip_body(v, d), headers=dispatcher)
    assert r.status_code == 201
    data = r.json()
    assert data["status"] == "planned"
    assert data["vehicle"] == {"id": v["id"], "make": v["make"], "model": v["model"], "license_plate": v["license_plate"]}
    assert data["driver"] == {"id": d["id"], "full_name": d["full_name"]}
    assert data["distance_km"] is None


def test_expired_license_rejected(client, dispatcher, make_vehicle, make_driver):
    v = make_vehicle()
    d = make_driver(license_expiry=(date.today() - timedelta(days=1)).isoformat())
    r = client.post(f"{API}/trips", json=_trip_body(v, d), headers=dispatcher)
    assert r.status_code == 409
    assert "Посвідчення" in r.json()["detail"]


def test_license_expiring_before_departure_rejected(client, dispatcher, make_vehicle, make_driver):
    v = make_vehicle()
    d = make_driver(license_expiry=(date.today() + timedelta(days=2)).isoformat())
    departure = (datetime.now() + timedelta(days=5)).replace(microsecond=0).isoformat()
    r = client.post(f"{API}/trips", json=_trip_body(v, d, departure_at=departure), headers=dispatcher)
    assert r.status_code == 409


def test_expired_medical_rejected(client, dispatcher, make_vehicle, make_driver):
    v = make_vehicle()
    d = make_driver(medical_check_expiry=(date.today() - timedelta(days=3)).isoformat())
    r = client.post(f"{API}/trips", json=_trip_body(v, d), headers=dispatcher)
    assert r.status_code == 409
    assert "Медогляд" in r.json()["detail"]


@pytest.mark.parametrize(
    "vehicle_kw",
    [{"status": "decommissioned"}, {"status": "maintenance"}, {"technical_condition": "poor"}],
)
def test_vehicle_rules_rejected(client, dispatcher, make_vehicle, make_driver, vehicle_kw):
    r = client.post(f"{API}/trips", json=_trip_body(make_vehicle(**vehicle_kw), make_driver()), headers=dispatcher)
    assert r.status_code == 409


def test_missing_vehicle_rejected(client, dispatcher, make_driver):
    r = client.post(f"{API}/trips", json=_trip_body({"id": 999}, make_driver()), headers=dispatcher)
    assert r.status_code == 409


def test_inactive_driver_rejected(client, dispatcher, make_vehicle, make_driver):
    r = client.post(f"{API}/trips", json=_trip_body(make_vehicle(), make_driver(status="on_leave")), headers=dispatcher)
    assert r.status_code == 409


def test_vehicle_or_driver_already_in_progress_rejected(client, dispatcher, make_vehicle, make_driver, make_trip):
    v, d = make_vehicle(), make_driver()
    trip = make_trip(vehicle=v, driver=d)
    assert client.post(f"{API}/trips/{trip['id']}/start", headers=dispatcher).status_code == 200
    r = client.post(f"{API}/trips", json=_trip_body(v, make_driver()), headers=dispatcher)
    assert r.status_code == 409
    r = client.post(f"{API}/trips", json=_trip_body(make_vehicle(), d), headers=dispatcher)
    assert r.status_code == 409


# --- State pattern ---------------------------------------------------------------
def test_full_lifecycle(client, dispatcher, make_vehicle, make_trip):
    v = make_vehicle(mileage=12000)
    trip = make_trip(vehicle=v)

    r = client.post(f"{API}/trips/{trip['id']}/start", headers=dispatcher)
    assert r.status_code == 200
    assert r.json()["status"] == "in_progress"
    assert r.json()["start_mileage"] == 12000
    assert client.get(f"{API}/vehicles/{v['id']}", headers=dispatcher).json()["status"] == "in_trip"

    r = client.post(f"{API}/trips/{trip['id']}/complete", json={"end_mileage": 12350}, headers=dispatcher)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "completed"
    assert data["distance_km"] == 350
    assert data["return_at"] is not None
    vehicle = client.get(f"{API}/vehicles/{v['id']}", headers=dispatcher).json()
    assert vehicle["mileage"] == 12350
    assert vehicle["status"] == "available"


def test_invalid_transitions(client, dispatcher, make_trip):
    trip = make_trip()
    tid = trip["id"]
    # planned -> complete is not allowed
    assert client.post(f"{API}/trips/{tid}/complete", json={"end_mileage": 1}, headers=dispatcher).status_code == 409
    assert client.post(f"{API}/trips/{tid}/cancel", headers=dispatcher).status_code == 200
    # cancelled is terminal
    assert client.post(f"{API}/trips/{tid}/start", headers=dispatcher).status_code == 409
    assert client.post(f"{API}/trips/{tid}/cancel", headers=dispatcher).status_code == 409


def test_cancel_in_progress_releases_vehicle(client, dispatcher, make_vehicle, make_trip):
    v = make_vehicle()
    trip = make_trip(vehicle=v)
    client.post(f"{API}/trips/{trip['id']}/start", headers=dispatcher)
    r = client.post(f"{API}/trips/{trip['id']}/cancel", headers=dispatcher)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert client.get(f"{API}/vehicles/{v['id']}", headers=dispatcher).json()["status"] == "available"


def test_complete_with_lower_mileage_rejected(client, dispatcher, make_vehicle, make_trip):
    v = make_vehicle(mileage=5000)
    trip = make_trip(vehicle=v)
    client.post(f"{API}/trips/{trip['id']}/start", headers=dispatcher)
    r = client.post(f"{API}/trips/{trip['id']}/complete", json={"end_mileage": 4000}, headers=dispatcher)
    assert r.status_code == 409
    # completed trips cannot be completed again
    client.post(f"{API}/trips/{trip['id']}/complete", json={"end_mileage": 5100}, headers=dispatcher)
    r = client.post(f"{API}/trips/{trip['id']}/complete", json={"end_mileage": 5200}, headers=dispatcher)
    assert r.status_code == 409


def test_trip_filters(client, dispatcher, make_vehicle, make_trip):
    v = make_vehicle()
    t1 = make_trip(vehicle=v)
    make_trip()
    client.post(f"{API}/trips/{t1['id']}/cancel", headers=dispatcher)
    assert [t["id"] for t in client.get(f"{API}/trips?vehicle_id={v['id']}", headers=dispatcher).json()] == [t1["id"]]
    assert len(client.get(f"{API}/trips?status=planned", headers=dispatcher).json()) == 1
    today = date.today().isoformat()
    assert len(client.get(f"{API}/trips?date_from={today}", headers=dispatcher).json()) >= 1
    assert client.get(f"{API}/trips?date_to=2000-01-01", headers=dispatcher).json() == []
