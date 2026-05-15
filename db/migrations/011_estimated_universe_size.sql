-- Foundation para PRD backfill-efficiency:
-- O `full_pass` (US-4.2) e o ETA dinâmico (US-3.2) precisam de saber
-- o tamanho do universo de cada tribunal para distinguir "completámos"
-- de "ainda há mais por apanhar". Hardcoded em código era frágil; agora
-- vive em DB e é actualizado por script semanal.

ALTER TABLE public.crawl_cursor
    ADD COLUMN IF NOT EXISTS estimated_universe_size INT,
    ADD COLUMN IF NOT EXISTS universe_updated_at TIMESTAMP;

-- Seed inicial baseado em §2 do PRD prd-togga-backfill-acceleration.md.
-- UPSERT para garantir que tribunais novos adicionados no futuro
-- também ficam com seed. WHERE no DO UPDATE evita sobrescrever valores
-- já calibrados pelo discover_universe.py.
INSERT INTO public.crawl_cursor (tribunal, last_start, estimated_universe_size, universe_updated_at)
VALUES
    ('STA',  1, 89700, NOW()),
    ('STJ',  1, 73000, NOW()),
    ('TRL',  1, 60263, NOW()),
    ('TRP',  1, 63500, NOW()),
    ('TCAS', 1, 30281, NOW()),
    ('TRE',  1, 17885, NOW()),
    ('TCAN', 1, 20412, NOW()),
    ('TRC',  1, 16446, NOW()),
    ('TRG',  1, 15439, NOW()),
    ('TC',   1,  6107, NOW()),
    ('TCON', 1,  1235, NOW())
ON CONFLICT (tribunal) DO UPDATE
SET estimated_universe_size = EXCLUDED.estimated_universe_size,
    universe_updated_at = EXCLUDED.universe_updated_at
WHERE crawl_cursor.estimated_universe_size IS NULL;
