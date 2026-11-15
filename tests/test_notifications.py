from datetime import date, timedelta

from app.services.notifications import build_default_checker
from app.services.notifications.checkers import CompositeNotificationChecker, NotificationChecker
from tests.conftest import API


def _types(client, headers):
    return sorted(n["type"] for n in client.get(f"{API}/notifications", headers=headers).json())


def test_checkers_create_notifications_without_duplicates(client, admin, dispatcher, make_vehicle, make_driver):
    today = date.today()
    make_driver(license_expiry=(today + timedelta(days=10)).isoformat())
    make_driver(medical_check_expiry=(today + timedelta(days=3)).isoformat())
    make_driver()  # everything valid -> no notification
    v = make_vehicle(mileage=20000)  # no service yet and > interval -> mileage_service
    client.post(
        f"{API}/insurance",
        json={
            "vehicle_id": v["id"],
            "provider": "ТАС",
            "policy_number": "1",
            "policy_type": "OSAGO",
            "start_date": (today - timedelta(days=355)).isoformat(),
            "end_date": (today + timedelta(days=10)).isoformat(),
            "cost": 0,
        },
        headers=admin,
    )
    client.post(
        f"{API}/maintenance",
        json={"vehicle_id": v["id"], "type": "inspection", "scheduled_date": (today - timedelta(days=1)).isoformat()},
        headers=dispatcher,
    )

    r = client.post(f"{API}/notifications/check", headers=dispatcher)
    assert r.status_code == 200
    assert r.json() == {"created": 5}
    assert _types(client, dispatcher) == [
        "insurance_expiring",
        "license_expiring",
        "maintenance_due",
        "medical_check_due",
        "mileage_service",
    ]
    # second run must not duplicate unread notifications
    assert client.post(f"{API}/notifications/check", headers=dispatcher).json() == {"created": 0}
    assert client.get(f"{API}/notifications/unread-count", headers=dispatcher).json() == {"count": 5}

    notifications = client.get(f"{API}/notifications", headers=dispatcher).json()
    overdue = next(n for n in notifications if n["type"] == "maintenance_due")
    assert overdue["severity"] == "critical"
    assert overdue["entity_type"] == "vehicle" and overdue["entity_id"] == v["id"]


def test_mark_read_and_read_all(client, dispatcher, make_driver):
    make_driver(license_expiry=(date.today() + timedelta(days=5)).isoformat())
    make_driver(medical_check_expiry=(date.today() + timedelta(days=5)).isoformat())
    client.post(f"{API}/notifications/check", headers=dispatcher)
    items = client.get(f"{API}/notifications?unread_only=true", headers=dispatcher).json()
    assert len(items) == 2

    r = client.post(f"{API}/notifications/{items[0]['id']}/read", headers=dispatcher)
    assert r.status_code == 200 and r.json()["is_read"] is True
    assert client.get(f"{API}/notifications/unread-count", headers=dispatcher).json()["count"] == 1

    client.post(f"{API}/notifications/read-all", headers=dispatcher)
    assert client.get(f"{API}/notifications?unread_only=true", headers=dispatcher).json() == []
    assert len(client.get(f"{API}/notifications", headers=dispatcher).json()) == 2
    # once read, a new check may notify again
    assert client.post(f"{API}/notifications/check", headers=dispatcher).json()["created"] == 2


def test_trip_completion_triggers_mileage_service_notification(client, dispatcher, make_vehicle, make_trip):
    v = make_vehicle(mileage=0)
    trip = make_trip(vehicle=v)
    client.post(f"{API}/trips/{trip['id']}/start", headers=dispatcher)
    client.post(f"{API}/trips/{trip['id']}/complete", json={"end_mileage": 9800}, headers=dispatcher)
    notifications = client.get(f"{API}/notifications", headers=dispatcher).json()
    assert [n["type"] for n in notifications] == ["mileage_service"]
    assert notifications[0]["severity"] == "warning"


def test_default_checker_is_composite_of_strategies(db):
    checker = build_default_checker(db)
    assert isinstance(checker, CompositeNotificationChecker)
    assert len(checker.children) == 5
    assert all(isinstance(c, NotificationChecker) for c in checker.children)
