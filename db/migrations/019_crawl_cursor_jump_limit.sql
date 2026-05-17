-- Story 1.3 (PRD coverage-gap): hard limit ao advance do cursor por
-- persist. Default 1000 = 10 páginas × 100 acordaos. `_persist_cursor`
-- rejeita advances > este valor, evitando recidiva do bug do smoking
-- gun (STA 2026-05-10: cursor 8 831 → 80 114 em 1h, +71 283 sem crawl
-- físico). Override per-tribunal possível (ex.: TC com universe pequeno
-- pode permitir 5000).

ALTER TABLE public.crawl_cursor
    ADD COLUMN IF NOT EXISTS max_cursor_jump_per_persist INT NOT NULL DEFAULT 1000;
