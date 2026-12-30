"""Shared / Lead: authentication, roles, errors and notifications."""
from tests.conftest import admin_headers, register


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_login_and_duplicate(client):
    register(client, "ada@example.com")
    assert client.post("/api/auth/register", json={"name": "A", "email": "ada@example.com", "password": "secret123"}).status_code == 409
    ok = client.post("/api/auth/login", json={"email": "ada@example.com", "password": "secret123"})
    assert ok.status_code == 200 and ok.json()["role"] == "USER"
    bad = client.post("/api/auth/login", json={"email": "ada@example.com", "password": "nope"})
    assert bad.status_code == 401 and bad.json()["message"] == "Invalid email or password"


def test_register_with_role_but_never_admin(client):
    r = client.post("/api/auth/register", json={"name": "V", "email": "v@example.com", "password": "secret123", "role": "VET"})
    assert r.status_code == 201 and r.json()["role"] == "VET"
    r = client.post("/api/auth/register", json={"name": "X", "email": "x@example.com", "password": "secret123", "role": "ADMIN"})
    assert r.status_code == 422 and "role" in r.json()["fieldErrors"]


def test_admin_is_created_on_startup(client):
    assert admin_headers(client)


def test_validation_error_shape(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "bad", "password": "1"})
    body = r.json()
    assert r.status_code == 422 and body["message"] == "Validation failed"
    assert {"email", "password"} <= set(body["fieldErrors"])


def test_protected_routes_require_auth(client):
    r = client.get("/api/pets")
    assert r.status_code == 401 and r.json()["status"] == 401
    assert client.get("/api/pets", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_admin_only_routes(client):
    user = register(client, "u@example.com")
    assert client.get("/api/shops/admin/all", headers=user).status_code == 403
    assert client.get("/api/shops/admin/all", headers=admin_headers(client)).status_code == 200


def test_notifications_flow(client):
    owner = register(client, "shopowner@example.com", "SHOP_OWNER")
    client.post("/api/shops", headers=owner, json={
        "name": "Paw Mart", "tradeLicenseNo": "TL-1", "address": "Road 1", "area": "Dhanmondi", "phone": "01700000000",
    })
    admin = admin_headers(client)
    assert client.get("/api/notifications/unread-count", headers=admin).json()["unread"] == 1
    items = client.get("/api/notifications", headers=admin).json()
    assert items[0]["title"] == "New shop to verify" and items[0]["isRead"] is False
    client.post(f"/api/notifications/{items[0]['id']}/read", headers=admin)
    assert client.get("/api/notifications/unread-count", headers=admin).json()["unread"] == 0
