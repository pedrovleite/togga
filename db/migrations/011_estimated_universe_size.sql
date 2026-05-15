-- Foundation para PRD backfill-efficiency:
-- O `full_pass` (US-4.2) e o ETA dinâmico (US-3.2) precisam de saber
-- o tamanho do universo de cada tribunal para distinguir "completámos"
-- de "ainda há mais por apanhar". Hardcoded em código era frágil; agora
-- vive em DB e é actualizado por script semanal.

ALTER TABLE public.crawl_cursor
    ADD COLUMN IF NOT EXISTS estimated_universe_size INT,
    ADD COLUMN IF NOT EXISTS universe_updated_at TIMESTAMP;

-- Seed inicial baseado em §2 do PRD prd-togga-backfill-acceleration.md.
-- Auto-discover semanal vai refinar; manter monotónico (universo só cresce).
UPDATE public.crawl_cursor SET estimated_universe_size = 89700, universe_updated_at = NOW() WHERE tribunal = 'STA' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 73000, universe_updated_at = NOW() WHERE tribunal = 'STJ' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 60263, universe_updated_at = NOW() WHERE tribunal = 'TRL' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 63500, universe_updated_at = NOW() WHERE tribunal = 'TRP' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 30281, universe_updated_at = NOW() WHERE tribunal = 'TCAS' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 17885, universe_updated_at = NOW() WHERE tribunal = 'TRE' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 20412, universe_updated_at = NOW() WHERE tribunal = 'TCAN' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 16446, universe_updated_at = NOW() WHERE tribunal = 'TRC' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 15439, universe_updated_at = NOW() WHERE tribunal = 'TRG' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 6107, universe_updated_at = NOW() WHERE tribunal = 'TC' AND estimated_universe_size IS NULL;
UPDATE public.crawl_cursor SET estimated_universe_size = 1235, universe_updated_at = NOW() WHERE tribunal = 'TCON' AND estimated_universe_size IS NULL;
