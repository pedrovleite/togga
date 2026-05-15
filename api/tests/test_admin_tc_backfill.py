"""Tests para os endpoints de TC backfill (Stories 2.1 + 2.2)."""

import uuid
from unittest.mock import AsyncMock

import asyncpg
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
    """Instala um admin fake para os endpoints que dependem de require_admin."""
    async def _fake():
        return FAKE_ADMIN

    app.dependency_overrides[require_admin] = _fake
    yield
    app.dependency_overrides.pop(require_admin, None)


# ------------- POST /admin/crawler/tc-backfill -------------


class TestSubmit:
    def test_invalid_year_range(self, client, admin_override):
        r = client.post(
            "/admin/crawler/tc-backfill",
            json={
                "year_min": 2025,
                "year_max": 1999,
                "idempotency_token": str(uuid.uuid4()),
            },
        )
        assert r.status_code == 400

    def test_invalid_idempotency_token(self, client, admin_override):
        r = client.post(
            "/admin/crawler/tc-backfill",
            json={"year_min": 1999, "year_max": 2025, "idempotency_token": "not-a-uuid"},
        )
        assert r.status_code == 400

    def test_happy_path_accepted(self, client, admin_override, mock_db):
        # 1º fetchrow (idempotency check): nenhum existente
        # 2º fetchrow (lock global): nenhum activo
        # 3º fetchrow (INSERT): retorna nova row
        token = str(uuid.uuid4())
        job_uuid = uuid.uuid4()
        new_job_row = {
            "job_id": job_uuid,
            "status": "queued",
            "year_min": 1999,
            "year_max": 2025,
            "started_at": None,
            "finished_at": None,
            "last_processed_year": None,
            "items_scraped": 0,
            "inserts_new": 0,
            "descritores_coverage_pct": None,
            "errors": [],
        }
        mock_db.fetchrow.side_effect = [None, None, new_job_row]

        r = client.post(
            "/admin/crawler/tc-backfill",
            json={"year_min": 1999, "year_max": 2025, "idempotency_token": token},
        )
        assert r.status_code == 202
        body = r.json()
        assert body["status"] == "queued"
        assert body["job_id"] == str(job_uuid)
        assert body["year_min"] == 1999
        assert body["year_max"] == 2025

    def test_idempotency_token_already_seen(self, client, admin_override, mock_db):
        token = str(uuid.uuid4())
        existing = {
            "job_id": uuid.uuid4(),
            "status": "completed",
            "year_min": 1999,
            "year_max": 2025,
            "started_at": None,
            "finished_at": None,
            "last_processed_year": 2025,
            "items_scraped": 5000,
            "inserts_new": 4800,
            "descritores_coverage_pct": None,
            "errors": [],
        }
        mock_db.fetchrow.return_value = existing

        r = client.post(
            "/admin/crawler/tc-backfill",
            json={"year_min": 1999, "year_max": 2025, "idempotency_token": token},
        )
        assert r.status_code == 409
        assert r.json()["detail"]["reason"] == "idempotency_token_already_seen"

    def test_lock_global_blocks_concurrent(self, client, admin_override, mock_db):
        token = str(uuid.uuid4())
        active_job = {"job_id": uuid.uuid4(), "status": "running"}
        # idempotency check: nada; lock global: hit
        mock_db.fetchrow.side_effect = [None, active_job]

        r = client.post(
            "/admin/crawler/tc-backfill",
            json={"year_min": 1999, "year_max": 2025, "idempotency_token": token},
        )
        assert r.status_code == 409
        assert r.json()["detail"]["reason"] == "tc_backfill_already_running"

    def test_year_range_validates_min_year(self, client, admin_override):
        """year_min=1900 está fora do range válido."""
        r = client.post(
            "/admin/crawler/tc-backfill",
            json={"year_min": 1900, "year_max": 2025, "idempotency_token": str(uuid.uuid4())},
        )
        assert r.status_code == 422  # pydantic validation


# ------------- GET /admin/crawler/tc-backfill/{job_id} -------------


class TestPolling:
    def test_returns_job_status(self, client, admin_override, mock_db):
        job_uuid = uuid.uuid4()
        mock_db.fetchrow.return_value = {
            "job_id": job_uuid,
            "status": "running",
            "year_min": 1999,
            "year_max": 2025,
            "started_at": None,
            "finished_at": None,
            "last_processed_year": 2010,
            "items_scraped": 1500,
            "inserts_new": 1200,
            "descritores_coverage_pct": None,
            "errors": [],
        }
        r = client.get(f"/admin/crawler/tc-backfill/{job_uuid}")
        assert r.status_code == 200
        assert r.json()["status"] == "running"
        assert r.json()["last_processed_year"] == 2010

    def test_404_when_not_found(self, client, admin_override, mock_db):
        mock_db.fetchrow.return_value = None
        r = client.get(f"/admin/crawler/tc-backfill/{uuid.uuid4()}")
        assert r.status_code == 404

    def test_400_when_invalid_uuid(self, client, admin_override):
        r = client.get("/admin/crawler/tc-backfill/not-a-uuid")
        assert r.status_code == 400


# ------------- POST /admin/crawler/tc-backfill/{job_id}/resume -------------


class TestResume:
    def test_only_failed_can_resume(self, client, admin_override, mock_db):
        job_uuid = uuid.uuid4()
        mock_db.fetchrow.return_value = {
            "job_id": job_uuid,
            "status": "completed",  # não failed
            "year_min": 1999,
            "year_max": 2025,
            "last_processed_year": 2025,
        }
        r = client.post(f"/admin/crawler/tc-backfill/{job_uuid}/resume")
        assert r.status_code == 409

    def test_resume_failed_succeeds(self, client, admin_override, mock_db):
        job_uuid = uuid.uuid4()
        # fetchrow #1: job (status=failed); #2: nenhum activo; #3: UPDATE RETURNING
        mock_db.fetchrow.side_effect = [
            {
                "job_id": job_uuid,
                "status": "failed",
                "year_min": 1999,
                "year_max": 2025,
                "last_processed_year": 2010,
            },
            None,  # nenhum job activo
            {
                "job_id": job_uuid,
                "status": "queued",
                "year_min": 1999,
                "year_max": 2025,
                "started_at": None,
                "finished_at": None,
                "last_processed_year": 2010,
                "items_scraped": 0,
                "inserts_new": 0,
                "descritores_coverage_pct": None,
                "errors": [],
            },
        ]
        r = client.post(f"/admin/crawler/tc-backfill/{job_uuid}/resume")
        assert r.status_code == 200
        assert r.json()["status"] == "queued"

    def test_resume_blocked_by_active_job(self, client, admin_override, mock_db):
        job_uuid = uuid.uuid4()
        other_active = uuid.uuid4()
        mock_db.fetchrow.side_effect = [
            {
                "job_id": job_uuid,
                "status": "failed",
                "year_min": 1999,
                "year_max": 2025,
                "last_processed_year": 2010,
            },
            {"job_id": other_active},  # outro a correr
        ]
        r = client.post(f"/admin/crawler/tc-backfill/{job_uuid}/resume")
        assert r.status_code == 409
