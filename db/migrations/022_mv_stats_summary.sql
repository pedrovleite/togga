-- Materialized views para `/api/stats` e `/api/tribunais` (list).
--
-- O `/api/stats` original fazia 5 full table scans em `acordaos` (~326k
-- rows). Com 6 spiders concorrentes a inserir, o endpoint demorava ~2.4s
-- (COUNT(DISTINCT relator) sozinha 840ms com sort para disco). Os
-- aggregates são reads no SSR de `/` e `/estatisticas` — bloqueavam
-- todas as renders.
--
-- 3 MVs separadas (em vez de 1 com JSON aggregated) porque cada uma tem
-- shape de chave única natural — facilita REFRESH CONCURRENTLY (precisa
-- unique index). Refresh é triggered em `close_spider` da pipeline; sem
-- cron required (event-driven a cada fim de spider).

-- 1. Totais escalares.
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_stats_totals AS
SELECT
    1 AS id,
    COUNT(*) AS total_acordaos,
    COUNT(DISTINCT tribunal) AS total_tribunais,
    COUNT(DISTINCT relator) FILTER (
        WHERE relator IS NOT NULL AND relator != ''
    ) AS total_relatores,
    MAX(data_sessao) AS ultimo_acordao
FROM public.acordaos
WHERE removed_at IS NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_stats_totals
    ON public.mv_stats_totals (id);

-- 2. Counts por tribunal (com primeiro/ultimo acordao por tribunal).
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_stats_por_tribunal AS
SELECT
    tribunal,
    COUNT(*) AS total,
    MIN(data_sessao) AS primeiro_acordao,
    MAX(data_sessao) AS ultimo_acordao
FROM public.acordaos
WHERE removed_at IS NULL
GROUP BY tribunal;

CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_stats_por_tribunal
    ON public.mv_stats_por_tribunal (tribunal);

-- 3. Counts por ano.
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_stats_por_ano AS
SELECT
    EXTRACT(YEAR FROM data_sessao)::int AS ano,
    COUNT(*) AS total
FROM public.acordaos
WHERE data_sessao IS NOT NULL AND removed_at IS NULL
GROUP BY EXTRACT(YEAR FROM data_sessao)::int;

CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_stats_por_ano
    ON public.mv_stats_por_ano (ano);
