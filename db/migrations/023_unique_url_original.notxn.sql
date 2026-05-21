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

-- Step 1: drop old constraint (instant, exclusive lock brief). IF EXISTS
-- garante idempotência em re-deploy.
ALTER TABLE acordaos DROP CONSTRAINT IF EXISTS acordaos_tribunal_processo_key;

-- Step 2: build UNIQUE index sem lock (Postgres ≥ 11).
-- CONCURRENTLY não pode estar em transaction → este file é .notxn.sql.
-- IF NOT EXISTS garante idempotência se index já criado (parcial ou total).
CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS
    acordaos_tribunal_source_url_uniq_idx
    ON acordaos (tribunal, source, url_original);

-- Step 3: attach o index existente como constraint (instant).
-- ADD CONSTRAINT não tem IF NOT EXISTS — usar DO block defensivo.
-- ATTACH renomeia o index para o nome da constraint, por isso temos de
-- checkar tanto a constraint final como o nome original do index.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'acordaos_tribunal_source_url_key'
          AND conrelid = 'acordaos'::regclass
    ) THEN
        RAISE NOTICE 'constraint acordaos_tribunal_source_url_key já existe — skip';
    ELSE
        ALTER TABLE acordaos
            ADD CONSTRAINT acordaos_tribunal_source_url_key
            UNIQUE USING INDEX acordaos_tribunal_source_url_uniq_idx;
    END IF;
END $$;

-- Post-validation (informational):
-- SELECT conname, contype FROM pg_constraint
-- WHERE conrelid = 'acordaos'::regclass AND contype = 'u';
