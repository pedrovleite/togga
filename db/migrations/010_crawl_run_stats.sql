-- PRD backfill US-5.1: tabela com stats por run de spider.
--
-- O pipeline distingue 4 outcomes ao processar cada item:
--
--   inserts_new           — primeiro INSERT do acórdão (xmax = 0 no RETURNING)
--   updates_changed       — UPDATE com hash diferente (conteúdo mudou)
--   updates_noop          — UPSERT que cai no WHERE filter (hash igual)
--   skipped_url_collision — pre-check em `_upsert_acordao` saltou o INSERT
--
-- O somatório destes 4 + falhas no SAVEPOINT == item_scraped_count.
-- Antes desta tabela, o admin/crawler só sabia "scraped" totals que
-- inflam runs em modo full-pass com 95% no-op UPDATEs.
--
-- Persistido pelo pipeline em close_spider; consultado pelo
-- /admin/crawler-status para mostrar trabalho útil real.

CREATE TABLE IF NOT EXISTS public.crawl_run_stats (
    id                    SERIAL PRIMARY KEY,
    tribunal              VARCHAR(20) NOT NULL,
    spider                VARCHAR(50) NOT NULL,
    started_at            TIMESTAMP NOT NULL,
    finished_at           TIMESTAMP DEFAULT NOW(),
    inserts_new           INT NOT NULL DEFAULT 0,
    updates_changed       INT NOT NULL DEFAULT 0,
    updates_noop          INT NOT NULL DEFAULT 0,
    skipped_url_collision INT NOT NULL DEFAULT 0,
    finish_reason         VARCHAR(50)
);

CREATE INDEX IF NOT EXISTS idx_crawl_run_stats_tribunal_started
    ON public.crawl_run_stats(tribunal, started_at DESC);
