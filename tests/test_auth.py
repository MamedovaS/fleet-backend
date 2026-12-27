from tests.conftest import API


def test_login_success_returns_token_and_user(client):
    r = client.post(f"{API}/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    data = r.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"] == {
        "id": data["user"]["id"],
        "username": "admin",
        "full_name": data["user"]["full_name"],
        "role": "admin",
        "is_active": True,
    }


def test_login_wrong_password(client):
    r = client.post(f"{API}/auth/login", json={"username": "admin", "password": "nope"})
    assert r.status_code == 401
    assert isinstance(r.json()["detail"], str)


def test_me(client, dispatcher):
    r = client.get(f"{API}/auth/me", headers=dispatcher)
    assert r.status_code == 200
    assert r.json()["role"] == "dispatcher"


def test_requires_auth(client):
    assert client.get(f"{API}/vehicles").status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_validation_error_detail_is_string(client, admin):
    r = client.post(f"{API}/vehicles", json={"make": "X"}, headers=admin)
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)
