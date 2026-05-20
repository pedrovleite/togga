-- Dedup DRY-RUN: identifica duplicates em (tribunal, source, url_original).
-- NÃO modifica nada. Output é a lista de candidatos a soft-delete.
--
-- Corre antes de migration 023 se precheck_unique_url.sql falhou.
-- Para realmente aplicar, ver dedup_url_original_apply.sql.
--
-- Story 2.4 do PRD multi-acórdão (split MA-2 do code review).

WITH dup_urls AS (
    SELECT
        tribunal,
        source,
        url_original,
        MAX(id) AS keep_id,
        COUNT(*) AS n,
        ARRAY_AGG(id ORDER BY id) AS all_ids
    FROM acordaos
    WHERE removed_at IS NULL
    GROUP BY tribunal, source, url_original
    HAVING COUNT(*) > 1
)
SELECT
    tribunal,
    source,
    url_original,
    keep_id,
    all_ids,
    n - 1 AS would_soft_delete
FROM dup_urls
ORDER BY n DESC, tribunal, source
LIMIT 100;

-- Total dups summary
SELECT
    COUNT(*) AS dup_groups,
    SUM(would_soft_delete) AS total_to_delete,
    ROUND(
        100.0 * SUM(would_soft_delete) / (
            SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL
        ), 4
    ) AS pct_of_total
FROM (
    SELECT tribunal, source, url_original, COUNT(*) - 1 AS would_soft_delete
    FROM acordaos
    WHERE removed_at IS NULL
    GROUP BY tribunal, source, url_original
    HAVING COUNT(*) > 1
) d;
