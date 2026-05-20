-- Migration 023 — Multi-Acórdão por Processo
-- Trocar UNIQUE (tribunal, processo) → UNIQUE (tribunal, source, url_original).
--
-- ATENÇÃO: este file tem suffix `.notxn.sql` — `deploy.sh` deve
-- aplicá-lo FORA de transaction (CREATE INDEX CONCURRENTLY não corre
-- dentro de BEGIN/COMMIT block).
--
-- Pre-condition: db/scripts/precheck_unique_url.sql retorna 0 rows.
--
-- Story 2.2 do PRD multi-acórdão.

SET lock_timeout = '120s';

-- Step 1: drop old constraint (instant, exclusive lock brief)
ALTER TABLE acordaos DROP CONSTRAINT IF EXISTS acordaos_tribunal_processo_key;

-- Step 2: build UNIQUE index sem lock (Postgres ≥ 11)
-- CONCURRENTLY não pode estar em transaction → este file é .notxn.sql
CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS
    acordaos_tribunal_source_url_uniq_idx
    ON acordaos (tribunal, source, url_original);

-- Step 3: attach o index existente como constraint (instant)
ALTER TABLE acordaos
    ADD CONSTRAINT acordaos_tribunal_source_url_key
    UNIQUE USING INDEX acordaos_tribunal_source_url_uniq_idx;

-- Post-validation (informational):
-- SELECT conname, contype FROM pg_constraint
-- WHERE conrelid = 'acordaos'::regclass AND contype = 'u';
