import asyncio
from datetime import datetime, timedelta

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, models
from app.database import Base, get_db
from app.main import app
from app.rate_limit import limiter


class APIClient:
    def __init__(self, application):
        self.application = application
        self.headers = {}

    async def _request(self, method, url, **kwargs):
        headers = {**self.headers, **kwargs.pop("headers", {})}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.application), base_url="http://test"
        ) as client:
            return await client.request(method, url, headers=headers, **kwargs)

    def request(self, method, url, **kwargs):
        return asyncio.run(self._request(method, url, **kwargs))

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def patch(self, url, **kwargs):
        return self.request("PATCH", url, **kwargs)


@pytest.fixture
def client():
    limiter._events.clear()
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    db.add(models.User(username="admin", password_hash=auth.hash_password("correct horse battery staple"), role="admin"))
    db.commit()
    db.close()

    async def override_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_db
    api = APIClient(app)
    login = api.post(
        "/api/auth/login",
        json={"username": "admin", "password": "correct horse battery staple"},
    )
    assert login.status_code == 200, login.text
    api.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    yield api
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def seed_inventory(client):
    tool = client.post(
        "/api/items/",
        json={"name": "Drill", "brand": "Test", "price_per_day": 100},
    )
    customer = client.post(
        "/api/clients/", json={"full_name": "Test Customer", "phone": "+380001112233"}
    )
    assert tool.status_code == customer.status_code == 200
    return tool.json()["id"], customer.json()["id"]


def test_authentication_and_roles(client):
    health = client.get("/healthz")
    assert health.json() == {"status": "ok"}
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"
    assert client.get("/api/auth/me").json()["role"] == "admin"
    unauthenticated = APIClient(app).post(
        "/api/items/", json={"name": "Nope", "brand": "Test", "price_per_day": 10}
    )
    assert unauthenticated.status_code == 401


def test_registration_and_staff_role_cannot_manage_inventory(client):
    anonymous = APIClient(app)
    registered = anonymous.post(
        "/api/auth/register",
        json={"username": "operator", "password": "correct horse battery staple"},
    )
    assert registered.status_code == 201
    assert registered.json()["role"] == "staff"
    login = anonymous.post(
        "/api/auth/login",
        json={"username": "operator", "password": "correct horse battery staple"},
    )
    anonymous.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    forbidden = anonymous.post(
        "/api/items/", json={"name": "Nope", "brand": "Test", "price_per_day": 10}
    )
    assert forbidden.status_code == 403


def test_bootstrap_token_cannot_create_a_second_admin(client, monkeypatch):
    from app import settings

    monkeypatch.setattr(settings, "ADMIN_BOOTSTRAP_TOKEN", "one-time-bootstrap")
    limiter._events.clear()
    response = APIClient(app).post(
        "/api/auth/register",
        json={
            "username": "second-admin",
            "password": "correct horse battery staple",
            "bootstrap_token": "one-time-bootstrap",
        },
    )
    assert response.status_code == 409


def test_admin_html_login_sets_cookie(client):
    browser = APIClient(app)
    login = browser.post(
        "/admin/login",
        data={"username": "admin", "password": "correct horse battery staple"},
    )
    assert login.status_code == 303
    browser.headers["Cookie"] = f"access_token={login.cookies.get('access_token')}"
    page = browser.get("/admin")
    assert page.status_code == 200
    assert "Керування замовленнями" in page.text
    browser.headers["Cookie"] += f"; csrf_token={page.cookies.get('csrf_token')}"
    blocked = browser.post("/api/orders/999/close", data={})
    assert blocked.status_code == 403


def test_rental_lifecycle_and_price(client):
    tool_id, client_id = seed_inventory(client)
    start = datetime.now()
    response = client.post(
        "/api/rentals/",
        json={
            "tool_id": tool_id,
            "client_id": client_id,
            "rental_start": start.isoformat(),
            "rental_end": (start + timedelta(days=3)).isoformat(),
        },
    )
    assert response.status_code == 200
    rental = response.json()
    assert rental["days"] == 3
    assert rental["total_cost"] == 300
    assert client.get("/api/rentals/").json()[0]["id"] == rental["id"]

    conflict = client.post(
        "/api/rentals/",
        json={
            "tool_id": tool_id,
            "client_id": client_id,
            "rental_start": (start + timedelta(days=1)).isoformat(),
            "rental_end": (start + timedelta(days=2)).isoformat(),
        },
    )
    assert conflict.status_code == 400
    assert client.patch(f"/api/rentals/{rental['id']}/return").status_code == 200
    assert client.patch(f"/api/rentals/{rental['id']}/return").status_code == 200


def test_non_overlapping_future_reservations_are_allowed(client):
    tool_id, client_id = seed_inventory(client)
    start = datetime.now() + timedelta(days=10)
    first = client.post(
        "/api/rentals/",
        json={"tool_id": tool_id, "client_id": client_id, "rental_start": start.isoformat(), "rental_end": (start + timedelta(days=2)).isoformat()},
    )
    second = client.post(
        "/api/rentals/",
        json={"tool_id": tool_id, "client_id": client_id, "rental_start": (start + timedelta(days=2)).isoformat(), "rental_end": (start + timedelta(days=4)).isoformat()},
    )
    assert first.status_code == second.status_code == 200


def test_invalid_rental_dates_and_missing_ids(client):
    tool_id, client_id = seed_inventory(client)
    start = datetime.now()
    response = client.post(
        "/api/rentals/",
        json={"tool_id": tool_id, "client_id": client_id, "rental_start": start.isoformat(), "rental_end": start.isoformat()},
    )
    assert response.status_code == 400
    assert client.patch("/api/rentals/999/return").status_code == 404
    assert client.get("/api/rentals/999/pdf").status_code == 404


def test_public_order_validates_and_creates_client(client):
    item = client.post(
        "/api/items/", json={"name": "Saw", "brand": "Test", "price_per_day": 50}
    ).json()
    invalid = APIClient(app).post(
        "/api/orders/", json={"tool_id": item["id"], "full_name": "A", "phone": "x", "days": 0}
    )
    assert invalid.status_code == 422
    response = APIClient(app).post(
        "/api/orders/", json={"tool_id": item["id"], "full_name": "Test Customer", "phone": "+380009998877", "days": 2}
    )
    assert response.status_code == 200
    assert response.json()["total_cost"] == 100
    assert client.get("/api/clients/").json()[0]["full_name"] == "Test Customer"


def test_payment_records_preserve_order_total_and_refund_rules(client):
    tool_id, client_id = seed_inventory(client)
    start = datetime.now() + timedelta(days=20)
    rental = client.post(
        "/api/rentals/",
        json={"tool_id": tool_id, "client_id": client_id, "rental_start": start.isoformat(), "rental_end": (start + timedelta(days=3)).isoformat()},
    ).json()
    paid = client.post(
        "/api/payments/",
        json={"order_id": rental["id"], "amount": "200.00", "status": "paid", "method": "cash"},
    )
    assert paid.status_code == 201
    assert paid.json()["status"] == "paid"
    overpayment = client.post(
        "/api/payments/",
        json={"order_id": rental["id"], "amount": "150.00", "status": "paid", "method": "cash"},
    )
    assert overpayment.status_code == 409
    refund = client.post(
        "/api/payments/",
        json={"order_id": rental["id"], "amount": "50.00", "status": "refunded", "method": "cash", "reference": "refund-1"},
    )
    assert refund.status_code == 201
    assert client.get(f"/api/payments/order/{rental['id']}").status_code == 200


def test_registration_rate_limit_returns_429(client):
    limiter._events.clear()
    anonymous = APIClient(app)
    login_attempts = [
        anonymous.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})
        for _ in range(11)
    ]
    assert [response.status_code for response in login_attempts[:10]] == [401] * 10
    assert login_attempts[10].status_code == 429
    assert login_attempts[10].headers["retry-after"]
    assert login_attempts[10].headers["x-content-type-options"] == "nosniff"
    limiter._events.clear()
    results = [
        anonymous.post(
            "/api/auth/register",
            json={"username": f"limit-user-{index}", "password": "correct horse battery staple"},
        )
        for index in range(6)
    ]
    assert [response.status_code for response in results[:5]] == [201] * 5
    assert results[5].status_code == 429

    limiter._events.clear()
    tool_id, _ = seed_inventory(client)
    public_order = APIClient(app)
    public_attempts = [
        public_order.post(
            "/api/orders/",
            json={
                "tool_id": tool_id,
                "full_name": "Public Customer",
                "phone": "+380009998877",
                "days": 1,
            },
        )
        for _ in range(21)
    ]
    assert public_attempts[-1].status_code == 429
