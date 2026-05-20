-- Migration 024 — Materialized view rows_per_unique_proc.
--
-- Métrica para detectar se o pipeline está a criar múltiplas rows
-- por processo (esperado em TC tc_official ~1.15-1.20 post-recrawl).
-- Ratio = 1.000 → schema antiga (1:1, possivelmente colapsada).
--
-- Refresh via cron `refresh-mv-stats` existente (cada 5min).
-- REFRESH CONCURRENTLY requer UNIQUE index — adicionado em separado.
--
-- Story 7.1 do PRD multi-acórdão.

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_rows_per_unique_proc AS
SELECT
    tribunal,
    source,
    COUNT(*) AS rows,
    COUNT(DISTINCT processo) AS unique_proc,
    ROUND(
        COUNT(*)::numeric / NULLIF(COUNT(DISTINCT processo), 0),
        3
    ) AS ratio
FROM acordaos
WHERE removed_at IS NULL
GROUP BY tribunal, source;

CREATE UNIQUE INDEX IF NOT EXISTS mv_rows_per_unique_proc_pk
    ON mv_rows_per_unique_proc (tribunal, source);

REFRESH MATERIALIZED VIEW mv_rows_per_unique_proc;
