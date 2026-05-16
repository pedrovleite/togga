-- Story 4.3: watchdog para spiders em re-scan inútil.
--
-- Spider com `pct_util < 10%` em ≥3 runs consecutivos das últimas 12h
-- é flagged. Operador vê banner amarelo no admin UI e pode dismissar
-- após investigar/ajustar.

ALTER TABLE public.crawl_cursor
    ADD COLUMN IF NOT EXISTS rescan_watchdog_flag BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS rescan_watchdog_since TIMESTAMP NULL,
    ADD COLUMN IF NOT EXISTS rescan_watchdog_consecutive INT NOT NULL DEFAULT 0;
