from datetime import date, timedelta

import pytest

from app.seed import seed_demo_data
from tests.conftest import API


@pytest.fixture
def trip_data(client, dispatcher, make_vehicle, make_driver, make_trip):
    v = make_vehicle(mileage=1000)
    d = make_driver()
    trip = make_trip(vehicle=v, driver=d, route_from="Київ", route_to="Полтава")
    client.post(f"{API}/trips/{trip['id']}/start", headers=dispatcher)
    client.post(f"{API}/trips/{trip['id']}/complete", json={"end_mileage": 1700}, headers=dispatcher)
    client.post(
        f"{API}/expenses",
        json={"vehicle_id": v["id"], "category": "fuel", "amount": 3500, "date": date.today().isoformat(), "liters": 64},
        headers=dispatcher,
    )
    return v, d


def test_utilization_report(client, dispatcher, trip_data):
    v, _ = trip_data
    r = client.get(f"{API}/reports/utilization", headers=dispatcher)
    assert r.status_code == 200
    data = r.json()
    today = date.today()
    assert data["period"] == {"date_from": (today - timedelta(days=29)).isoformat(), "date_to": today.isoformat()}
    item = next(i for i in data["items"] if i["vehicle_id"] == v["id"])
    assert item["vehicle"] == f"{v['make']} {v['model']} ({v['license_plate']})"
    assert item["trips_count"] == 1
    assert item["total_distance_km"] == 700
    assert set(item) == {"vehicle_id", "vehicle", "trips_count", "total_distance_km", "hours_in_use", "utilization_percent"}
    assert set(data["summary"]) == {"avg_utilization_percent", "total_distance_km", "total_trips"}
    assert data["summary"]["total_trips"] == 1


def test_costs_report(client, dispatcher, trip_data):
    v, _ = trip_data
    data = client.get(f"{API}/reports/costs", headers=dispatcher).json()
    item = next(i for i in data["items"] if i["vehicle_id"] == v["id"])
    assert item["fuel"] == 3500 and item["total"] == 3500
    assert item["cost_per_km"] == 5.0
    assert data["summary"] == {"fuel": 3500, "repair": 0, "insurance": 0, "maintenance": 0, "other": 0, "total": 3500}


def test_usage_analytics_report(client, dispatcher, trip_data):
    _, d = trip_data
    today = date.today()
    data = client.get(
        f"{API}/reports/usage-analytics?date_from={(today - timedelta(days=6)).isoformat()}&date_to={today.isoformat()}",
        headers=dispatcher,
    ).json()
    assert len(data["by_day"]) == 7
    assert data["by_day"][-1] == {"date": today.isoformat(), "trips_count": 1, "distance_km": 700}
    assert data["by_driver"] == [{"driver_id": d["id"], "driver": d["full_name"], "trips_count": 1, "distance_km": 700}]
    assert data["top_routes"] == [{"route": "Київ → Полтава", "trips_count": 1}]
    assert data["summary"]["total_trips"] == 1
    assert data["summary"]["avg_trip_distance_km"] == 700


@pytest.mark.parametrize("name", ["utilization", "costs", "usage-analytics"])
def test_reports_csv(client, dispatcher, trip_data, name):
    r = client.get(f"{API}/reports/{name}?format=csv", headers=dispatcher)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    assert ".csv" in r.headers["content-disposition"]
    assert len(r.text.splitlines()) > 3
    assert "_id" not in r.text and "total" not in r.text  # column titles are in Ukrainian


def test_report_errors(client, dispatcher):
    assert client.get(f"{API}/reports/unknown", headers=dispatcher).status_code == 404
    assert client.get(f"{API}/reports/costs?format=xml", headers=dispatcher).status_code == 400
    r = client.get(f"{API}/reports/costs?date_from=2025-02-01&date_to=2025-01-01", headers=dispatcher)
    assert r.status_code == 400


def test_dashboard_with_demo_data(client, dispatcher, db):
    seed_demo_data(db)
    client.post(f"{API}/notifications/check", headers=dispatcher)
    r = client.get(f"{API}/dashboard", headers=dispatcher)
    assert r.status_code == 200
    data = r.json()
    assert data["vehicles_total"] == 8
    assert set(data["vehicles_by_status"]) == {"available", "in_trip", "maintenance", "decommissioned"}
    assert data["trips_in_progress"] == 1
    assert data["drivers_active"] == 5
    assert data["unread_notifications"] >= 5
    assert data["expenses_this_month"] > 0
    assert 0 < len(data["upcoming_maintenance"]) <= 5
    for name in ("utilization", "costs", "usage-analytics"):
        assert client.get(f"{API}/reports/{name}", headers=dispatcher).status_code == 200
