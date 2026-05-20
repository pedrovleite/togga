-- Dedup APPLY: soft-deleta losers de (tribunal, source, url_original)
-- mantendo MAX(id) — assumido ser o mais recente.
--
-- ⚠️ ATENÇÃO: este script COMMIT-a. Correr `dedup_url_original_dry_run.sql`
-- primeiro para review visual.
--
-- Safety: aborta se total dups > 1% do total rows.
--
-- Story 2.4 do PRD multi-acórdão (split MA-2 do code review).

\set ON_ERROR_STOP on

BEGIN;

-- Identificar duplicates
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

-- Safety check: dups < 1% do total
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
        RAISE EXCEPTION 'Dup pct % > 1%% — algo errado, manual review necessário', pct;
    END IF;
    IF dup_rows = 0 THEN
        RAISE NOTICE 'Sem duplicates a remover — nothing to do';
    END IF;
END $$;

-- Soft-delete losers (mantém keep_id)
UPDATE acordaos SET removed_at = NOW()
WHERE (tribunal, source, url_original) IN (
    SELECT tribunal, source, url_original FROM dup_urls
) AND id NOT IN (SELECT keep_id FROM dup_urls);

-- Confirma resultado
SELECT
    COUNT(*) FILTER (WHERE removed_at IS NULL) AS active_rows,
    COUNT(*) FILTER (WHERE removed_at >= NOW() - INTERVAL '1 minute') AS just_removed
FROM acordaos;

COMMIT;
