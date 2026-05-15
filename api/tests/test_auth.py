"""Tests for the auth router.

Covers the contract of `GET /auth/me`, which the frontend depends on
to decide whether to show Pro CTAs vs the editor/save controls
(see frontend Story 0.3 + FR-C0 of the acordao-ux PRD).
"""

from datetime import date, timedelta

import pytest

from dependencies import get_current_user


FAKE_FREE_USER = {
    "id": 1,
    "email": "free@example.com",
    "nome": "Free User",
    "plano": "free",
    "plano_ativo_ate": None,
    "stripe_customer_id": None,
    "is_admin": False,
    "criado_em": None,
}

FAKE_PRO_USER = {
    "id": 2,
    "email": "pro@example.com",
    "nome": "Pro User",
    "plano": "pro",
    "plano_ativo_ate": date.today() + timedelta(days=30),
    "stripe_customer_id": "cus_xxx",
    "is_admin": False,
    "criado_em": None,
}

FAKE_ADMIN_USER = {
    "id": 3,
    "email": "admin@example.com",
    "nome": "Admin User",
    "plano": "free",
    "plano_ativo_ate": None,
    "stripe_customer_id": None,
    "is_admin": True,
    "criado_em": None,
}


@pytest.fixture
def override_user(app):
    """Yield a setter that installs a fake current user for the request."""
    installed: list = []

    def _set(user_dict: dict | None) -> None:
        async def _fake_current_user():
            return user_dict

        app.dependency_overrides[get_current_user] = _fake_current_user
        installed.append(True)

    yield _set

    if installed:
        app.dependency_overrides.pop(get_current_user, None)


def test_me_returns_401_when_not_authenticated(client, override_user):
    override_user(None)
    r = client.get("/auth/me")
    assert r.status_code == 401


def test_me_returns_free_plano(client, override_user):
    override_user(FAKE_FREE_USER)
    r = client.get("/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert body["plano"] == "free"
    assert body["is_admin"] is False
    assert body["email"] == "free@example.com"
    assert "id" in body and "nome" in body


def test_me_returns_pro_plano(client, override_user):
    override_user(FAKE_PRO_USER)
    r = client.get("/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert body["plano"] == "pro"
    assert body["is_admin"] is False
    assert body["plano_ativo_ate"] is not None


def test_me_marks_admin_with_is_admin_flag(client, override_user):
    override_user(FAKE_ADMIN_USER)
    r = client.get("/auth/me")
    assert r.status_code == 200
    body = r.json()
    # Admin keeps the underlying `plano` ("free" or "pro"); admin status
    # lives on `is_admin` so the frontend can treat it as a third tier.
    assert body["is_admin"] is True
    assert body["plano"] in ("free", "pro")
