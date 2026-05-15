"""Story 4.4: `/admin/crawler-status` expõe `delta_only_enabled` lendo
da env `DELTA_ONLY_ENABLED` — mesma var que o crawler usa.

O frontend renderiza um banner vermelho quando este campo é False.
"""

import pytest

from dependencies import require_admin


FAKE_ADMIN = {
    "id": 999,
    "email": "admin@example.com",
    "nome": "Test Admin",
    "plano": "free",
    "is_admin": True,
}


@pytest.fixture
def admin_override(app):
    async def _fake():
        return FAKE_ADMIN

    app.dependency_overrides[require_admin] = _fake
    yield
    app.dependency_overrides.pop(require_admin, None)


class TestDeltaOnlyFlagExposed:
    def test_default_is_true_when_env_unset(
        self, client, admin_override, mock_db, monkeypatch
    ):
        monkeypatch.delenv("DELTA_ONLY_ENABLED", raising=False)
        r = client.get("/admin/crawler-status")
        assert r.status_code == 200
        assert r.json()["delta_only_enabled"] is True

    def test_true_when_env_is_1(
        self, client, admin_override, mock_db, monkeypatch
    ):
        monkeypatch.setenv("DELTA_ONLY_ENABLED", "1")
        r = client.get("/admin/crawler-status")
        assert r.status_code == 200
        assert r.json()["delta_only_enabled"] is True

    def test_false_when_env_is_0(
        self, client, admin_override, mock_db, monkeypatch
    ):
        monkeypatch.setenv("DELTA_ONLY_ENABLED", "0")
        r = client.get("/admin/crawler-status")
        assert r.status_code == 200
        assert r.json()["delta_only_enabled"] is False

    def test_whitespace_tolerated(
        self, client, admin_override, mock_db, monkeypatch
    ):
        """`DELTA_ONLY_ENABLED=" 0 "` deve contar como disabled.

        Padrão `.strip() != "0"` no router já cobre isto — o teste
        protege contra regressões se alguém retirar o `.strip()`.
        """
        monkeypatch.setenv("DELTA_ONLY_ENABLED", " 0 ")
        r = client.get("/admin/crawler-status")
        assert r.status_code == 200
        assert r.json()["delta_only_enabled"] is False
