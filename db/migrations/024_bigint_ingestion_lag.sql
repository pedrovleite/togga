-- Migration 024 — ingestion_lag_seconds INT → BIGINT.
--
-- O pipeline calcula `lag = (NOW() - data_sessao).total_seconds()` em
-- delta mode. Para acórdãos antigos (STJ/STA têm rows com data_sessao
-- 1934-1956), lag chega a ~2.9 × 10^9 segundos e estoura INT (max 2.15B),
-- causando NumericValueOutOfRange. Overnight 2026-05-21 falhou em 615
-- items por isto.
--
-- ALTER COLUMN INT → BIGINT em PG16 é fast (in-place, no rewrite).
-- Mantém valores existentes; idempotente via verificação de tipo.
--
-- Story complementar ao PRD multi-acórdão (problema só emergiu após
-- recovery cross-tribunal trazer rows pre-1958 para acordaos).

SET lock_timeout = '60s';

DO $$
DECLARE cur_type TEXT;
BEGIN
    SELECT data_type INTO cur_type
    FROM information_schema.columns
    WHERE table_name = 'acordaos' AND column_name = 'ingestion_lag_seconds';
    IF cur_type = 'bigint' THEN
        RAISE NOTICE 'ingestion_lag_seconds já é BIGINT, skip';
    ELSE
        ALTER TABLE acordaos ALTER COLUMN ingestion_lag_seconds TYPE BIGINT;
    END IF;
END $$;
