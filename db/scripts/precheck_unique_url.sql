-- Pre-check antes da migration 023.
-- Confirma que NÃO há rows duplicados em (tribunal, source, url_original).
-- Esperado: 0 rows. Se > 0, abort migration e corre dedup_url_original.sql.
--
-- Story 2.1 do PRD multi-acórdão.

SELECT
    tribunal,
    source,
    url_original,
    COUNT(*) AS dup_count
FROM acordaos
WHERE removed_at IS NULL
GROUP BY tribunal, source, url_original
HAVING COUNT(*) > 1
ORDER BY dup_count DESC
LIMIT 100;

-- Esperado output: 0 rows.
-- O constraint UNIQUE global `acordaos_url_original_key` já garante
-- unicidade de url_original. Esta query apenas valida defensivamente.
