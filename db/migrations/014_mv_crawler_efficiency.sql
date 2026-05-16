-- Story 3.1 do PRD backfill-efficiency: materialized view que agrega
-- `crawl_run_stats` por (tribunal, spider, day) e calcula `pct_util` —
-- a fracção do trabalho que produziu mudança real (inserts + updates_changed)
-- vs trabalho desperdiçado (updates_noop + skipped_url_collision).
--
-- Refrescada via `REFRESH MATERIALIZED VIEW CONCURRENTLY` por cron a
-- cada 5min (precisa do unique index abaixo).
--
-- Janela: últimos 30 dias (basta para o admin UI mostrar 7d + 14d e
-- mantém a view pequena: 11 tribunais × 30 dias ≈ 330 rows).

-- `started_at` é TIMESTAMP sem tz; assumimos UTC consistentemente
-- (container postgres tem TZ=UTC). Truncamos em UTC explícito para o
-- API code (Python `datetime.now(timezone.utc).date()`) bater com o
-- `day` aqui sem offsets.
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_crawler_efficiency AS
SELECT
    tribunal,
    spider,
    DATE_TRUNC('day', started_at AT TIME ZONE 'UTC')::DATE AS day,
    SUM(inserts_new)::BIGINT           AS inserts_new,
    SUM(updates_changed)::BIGINT       AS updates_changed,
    SUM(updates_noop)::BIGINT          AS updates_noop,
    SUM(skipped_url_collision)::BIGINT AS skipped,
    SUM(
        inserts_new + updates_changed + updates_noop + skipped_url_collision
    )::BIGINT AS scraped,
    -- pct_util: 0..1 ou NULL se scraped=0. Cliente formata em %.
    CASE
        WHEN SUM(
            inserts_new + updates_changed + updates_noop + skipped_url_collision
        ) = 0 THEN NULL
        ELSE SUM(inserts_new + updates_changed)::FLOAT
             / SUM(inserts_new + updates_changed + updates_noop + skipped_url_collision)
    END AS pct_util,
    COUNT(*)::INT AS runs
FROM public.crawl_run_stats
WHERE started_at >= NOW() - INTERVAL '30 days'
GROUP BY tribunal, spider, DATE_TRUNC('day', started_at AT TIME ZONE 'UTC')::DATE;

-- Unique index obrigatório para `REFRESH MATERIALIZED VIEW CONCURRENTLY`.
-- (tribunal, spider, day) é naturalmente único pela GROUP BY.
CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_crawler_efficiency
    ON public.mv_crawler_efficiency (tribunal, spider, day);

-- Index secundário para o query do admin que filtra por tribunal +
-- ordena por day DESC (sparkline + média 7d).
CREATE INDEX IF NOT EXISTS idx_mv_crawler_efficiency_tribunal_day
    ON public.mv_crawler_efficiency (tribunal, day DESC);

-- `CREATE MATERIALIZED VIEW ... AS SELECT` é `WITH DATA` por defeito,
-- portanto a view já vem populada na primeira execução. Em re-runs da
-- migration (idempotente), `IF NOT EXISTS` torna o CREATE no-op — o
-- cron de 5min mantém os dados frescos via REFRESH CONCURRENTLY.
