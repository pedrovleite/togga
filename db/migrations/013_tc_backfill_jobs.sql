-- Story 2.1+2.2 do PRD backfill-efficiency.
--
-- Tabela de jobs para o backfill do TC oficial (1999-2025).
-- Disparado via POST /admin/crawler/tc-backfill (auth admin + idempotency token).
-- Processado por scripts/tc-backfill-worker.sh (cron a cada minuto ou manual).
--
-- Estados:
--   queued      — registado, ainda não começou
--   running     — subprocess scrapy lançado
--   completed   — terminou OK
--   completed_with_warnings  — terminou, mas <90% descritores cobertos (2.3)
--   failed      — subprocess crashou; preserva last_processed_year para resume

-- gen_random_uuid() vem de pgcrypto (built-in em PG16 mas extension
-- precisa de estar carregada). Idempotente.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS public.tc_backfill_jobs (
    job_id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_token       UUID NOT NULL UNIQUE,
    year_min                INT NOT NULL,
    year_max                INT NOT NULL,
    status                  TEXT NOT NULL DEFAULT 'queued'
                              CHECK (status IN (
                                  'queued', 'running', 'completed',
                                  'completed_with_warnings', 'failed'
                              )),
    started_at              TIMESTAMP,
    finished_at             TIMESTAMP,
    last_processed_year     INT,
    subprocess_pid          INT,
    items_scraped           INT NOT NULL DEFAULT 0,
    inserts_new             INT NOT NULL DEFAULT 0,
    descritores_coverage_pct NUMERIC(5,2),
    errors                  JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at              TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Lock global: garante que apenas 1 job está em estado `running` ou
-- `queued` em simultâneo (Story 2.1 AC "lock global"). Partial unique
-- index sobre a expressão constante `TRUE` é o mecanismo Postgres
-- idiomático: o WHERE filtra para "rows activas"; a expressão constante
-- garante que apenas uma row passa o filtro. Tentativa de INSERT de
-- 2ª row activa rebenta UniqueViolationError, apanhado no router.
CREATE UNIQUE INDEX IF NOT EXISTS uq_tc_backfill_one_active
    ON public.tc_backfill_jobs ((TRUE))
    WHERE status IN ('queued', 'running');

CREATE INDEX IF NOT EXISTS idx_tc_backfill_status_created
    ON public.tc_backfill_jobs (status, created_at DESC);
