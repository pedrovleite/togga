-- Dedup script (conditional — só corre se precheck_unique_url.sql
-- mostra > 0 rows). Soft-deleta losers (mantém row com MAX(id) por
-- (tribunal, source, url_original)).
--
-- SAFETY: aborta se total dups > 1% do total rows (sanity check).
-- Manual review step: comentários no fim para SELECT visual antes
-- de descomentar UPDATE.
--
-- Story 2.4 do PRD multi-acórdão.

\set ON_ERROR_STOP on

BEGIN;

-- 1. Identificar duplicates em temp table
CREATE TEMP TABLE dup_urls AS
SELECT
    tribunal,
    source,
    url_original,
    MAX(id) AS keep_id,
    COUNT(*) AS n
FROM acordaos
WHERE removed_at IS NULL
GROUP BY tribunal, source, url_original
HAVING COUNT(*) > 1;

-- 2. Sanity check: dups < 1% do total rows
DO $$
DECLARE
    total_rows BIGINT;
    dup_rows BIGINT;
    pct NUMERIC;
BEGIN
    SELECT COUNT(*) INTO total_rows FROM acordaos WHERE removed_at IS NULL;
    SELECT COALESCE(SUM(n - 1), 0) INTO dup_rows FROM dup_urls;
    pct := 100.0 * dup_rows / NULLIF(total_rows, 0);
    RAISE NOTICE 'Total rows: %, dup rows (losers): %, pct: %', total_rows, dup_rows, pct;
    IF pct > 1.0 THEN
        RAISE EXCEPTION 'Dup pct %% > 1%% — algo errado, manual review necessário', pct;
    END IF;
END $$;

-- 3. Listar top 100 dups para manual review (antes de UPDATE)
SELECT * FROM dup_urls ORDER BY n DESC LIMIT 100;

-- 4. Soft-delete dos losers (descomentar APÓS manual review)
-- UPDATE acordaos SET removed_at = NOW()
-- WHERE (tribunal, source, url_original) IN (
--     SELECT tribunal, source, url_original FROM dup_urls
-- ) AND id NOT IN (SELECT keep_id FROM dup_urls);

ROLLBACK;
-- Para realmente aplicar, descomentar UPDATE acima e mudar ROLLBACK → COMMIT.
