-- Story 4.2 do PRD backfill-efficiency: full_pass DB-driven.
--
-- Antes: marcar `last_completed_full_pass_at = NOW()` num único run
-- onde `_reached_end_of_index=True` era frágil — runs com hits 0 mas
-- aborted por timeout/erro disparavam false positive.
--
-- Agora: contador `consecutive_zero_inserts` incrementa só em runs
-- que cheguem ao fim do índice (last_start >= estimated_universe_size)
-- E tenham inserts_new=0. `full_pass=TRUE` exige >=2 runs consecutivos
-- com essa condição, garantindo tolerância a runs com hits que não
-- são INSERTs por outros motivos.

ALTER TABLE public.crawl_cursor
    ADD COLUMN IF NOT EXISTS consecutive_zero_inserts INT NOT NULL DEFAULT 0;
