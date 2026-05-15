"""Endpoints para gerir o backfill do TC oficial (1999-2025).

PRD backfill-efficiency Epic 2. Stories 2.1 + 2.2 + 2.3.

Arquitectura:
- POST /admin/crawler/tc-backfill              — submete novo job
- GET  /admin/crawler/tc-backfill/{job_id}     — polling de status
- POST /admin/crawler/tc-backfill/{job_id}/resume — retoma job failed

Os endpoints **registam** o job em DB (estado=queued). A execução real
é feita por `scripts/tc-backfill-worker.sh` (cron a cada 5 min ou manual).
Esta separação evita ter docker socket dentro do api container.
"""

import json
import uuid
from datetime import datetime
from typing import Optional

import asyncpg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from dependencies import get_db, require_admin

router = APIRouter()


# ---------------- Models ----------------


class SubmitBackfillRequest(BaseModel):
    year_min: int = Field(..., ge=1983, le=2030, description="Ano inicial")
    year_max: int = Field(..., ge=1983, le=2030, description="Ano final inclusivo")
    idempotency_token: str = Field(..., min_length=8, description="UUID/token único do cliente")


class BackfillJob(BaseModel):
    job_id: str
    status: str
    year_min: int
    year_max: int
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    last_processed_year: Optional[int] = None
    items_scraped: int = 0
    inserts_new: int = 0
    descritores_coverage_pct: Optional[float] = None
    errors: list = []


# ---------------- Endpoints ----------------


@router.post(
    "/crawler/tc-backfill",
    response_model=BackfillJob,
    status_code=202,
)
async def submit_tc_backfill(
    body: SubmitBackfillRequest,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
):
    """Submete um novo job de backfill TC.

    Idempotency:
    - Token já visto → 409 com info do job existente (qualquer status).
    - Outro job activo (queued|running) → 409 com `tc_backfill_already_running`.

    Não dispara o subprocess directamente. O worker
    (`scripts/tc-backfill-worker.sh`) pega no próximo job `queued`.
    """
    if body.year_min > body.year_max:
        raise HTTPException(400, "year_min must be <= year_max")

    try:
        token_uuid = uuid.UUID(body.idempotency_token)
    except (ValueError, AttributeError):
        raise HTTPException(400, "idempotency_token must be a valid UUID")

    # 1. Token já existe? → 409 com job actual.
    existing = await db.fetchrow(
        """
        SELECT job_id, status, year_min, year_max, started_at, finished_at,
               last_processed_year, items_scraped, inserts_new,
               descritores_coverage_pct, errors
        FROM tc_backfill_jobs WHERE idempotency_token = $1
        """,
        token_uuid,
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "reason": "idempotency_token_already_seen",
                "job": _row_to_job_dict(existing),
            },
        )

    # 2. Lock global: outro job activo?
    active = await db.fetchrow(
        """
        SELECT job_id, status FROM tc_backfill_jobs
        WHERE status IN ('queued', 'running')
        ORDER BY created_at DESC LIMIT 1
        """,
    )
    if active:
        raise HTTPException(
            status_code=409,
            detail={
                "reason": "tc_backfill_already_running",
                "active_job_id": str(active["job_id"]),
                "status": active["status"],
            },
        )

    # 3. INSERT idempotente. O partial unique index garante que ninguém
    #    consegue inserir 2 jobs activos em concorrência.
    try:
        row = await db.fetchrow(
            """
            INSERT INTO tc_backfill_jobs (idempotency_token, year_min, year_max, status)
            VALUES ($1, $2, $3, 'queued')
            RETURNING job_id, status, year_min, year_max, started_at, finished_at,
                      last_processed_year, items_scraped, inserts_new,
                      descritores_coverage_pct, errors
            """,
            token_uuid, body.year_min, body.year_max,
        )
    except asyncpg.UniqueViolationError:
        # Race condition entre o read acima e o INSERT — outro client
        # criou um job activo. Devolver 409.
        raise HTTPException(
            status_code=409,
            detail={"reason": "tc_backfill_race_lost"},
        )

    return _row_to_job(row)


@router.get(
    "/crawler/tc-backfill/{job_id}",
    response_model=BackfillJob,
)
async def get_tc_backfill_status(
    job_id: str,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
):
    """Estado actual de um job."""
    try:
        job_uuid = uuid.UUID(job_id)
    except (ValueError, AttributeError):
        raise HTTPException(400, "job_id must be a valid UUID")

    row = await db.fetchrow(
        """
        SELECT job_id, status, year_min, year_max, started_at, finished_at,
               last_processed_year, items_scraped, inserts_new,
               descritores_coverage_pct, errors
        FROM tc_backfill_jobs WHERE job_id = $1
        """,
        job_uuid,
    )
    if not row:
        raise HTTPException(404, "job_id not found")

    return _row_to_job(row)


@router.post(
    "/crawler/tc-backfill/{job_id}/resume",
    response_model=BackfillJob,
)
async def resume_tc_backfill(
    job_id: str,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
):
    """Retoma um job que falhou. Continua a partir de `last_processed_year + 1`."""
    try:
        job_uuid = uuid.UUID(job_id)
    except (ValueError, AttributeError):
        raise HTTPException(400, "job_id must be a valid UUID")

    row = await db.fetchrow(
        """
        SELECT job_id, status, year_min, year_max, last_processed_year
        FROM tc_backfill_jobs WHERE job_id = $1
        """,
        job_uuid,
    )
    if not row:
        raise HTTPException(404, "job_id not found")
    if row["status"] != "failed":
        raise HTTPException(
            409,
            f"only failed jobs can be resumed (current status: {row['status']})",
        )

    # Lock global continua a aplicar: se outro job estiver activo, recusa.
    active = await db.fetchrow(
        """
        SELECT job_id FROM tc_backfill_jobs
        WHERE status IN ('queued', 'running') AND job_id != $1
        """,
        job_uuid,
    )
    if active:
        raise HTTPException(
            409,
            detail={
                "reason": "tc_backfill_already_running",
                "active_job_id": str(active["job_id"]),
            },
        )

    # Resume: passa para queued e clear o `last_processed_year` será o
    # ponto de partida (worker lê e pula até year_min superior).
    new_row = await db.fetchrow(
        """
        UPDATE tc_backfill_jobs
        SET status = 'queued', errors = '[]'::jsonb, updated_at = NOW()
        WHERE job_id = $1
        RETURNING job_id, status, year_min, year_max, started_at, finished_at,
                  last_processed_year, items_scraped, inserts_new,
                  descritores_coverage_pct, errors
        """,
        job_uuid,
    )
    return _row_to_job(new_row)


# ---------------- Helpers ----------------


def _parse_errors(value) -> list:
    """asyncpg devolve JSONB como str (sem codec custom registado).

    Aceita str (JSON serializado), list (já parseado por algum codec
    futuro), ou None. Falha defensiva: devolve [] em vez de levantar.
    """
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, list) else []
        except (ValueError, TypeError):
            return []
    return []


def _row_to_job(row: asyncpg.Record) -> BackfillJob:
    return BackfillJob(
        job_id=str(row["job_id"]),
        status=row["status"],
        year_min=row["year_min"],
        year_max=row["year_max"],
        started_at=row["started_at"],
        finished_at=row["finished_at"],
        last_processed_year=row["last_processed_year"],
        items_scraped=row["items_scraped"] or 0,
        inserts_new=row["inserts_new"] or 0,
        descritores_coverage_pct=(
            float(row["descritores_coverage_pct"])
            if row["descritores_coverage_pct"] is not None
            else None
        ),
        errors=_parse_errors(row["errors"]),
    )


def _row_to_job_dict(row: asyncpg.Record) -> dict:
    job = _row_to_job(row)
    return job.model_dump(mode="json")
