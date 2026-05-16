-- Story 5.1 do PRD backfill-efficiency (Epic 5, pós-rollout).
--
-- Problema: `crawl_cursor.estimated_universe_size` é único por tribunal,
-- mas o TC tem 2 sources (DGSI legacy + tc_official). O backfill TC
-- 1999-2025 colocou 1816 acórdãos em DB que vão para o numerador da
-- cobertura, mas o universo (6107) só conta DGSI → cobertura 121.1%.
--
-- Fix: nova tabela `tribunal_source_universe` com breakdown por fonte.
-- O endpoint /admin/crawler-status soma todos os sources do tribunal
-- antes de dividir por db_count. Tribunais com 1 source só (todos
-- excepto TC) continuam exactamente como antes.

CREATE TABLE IF NOT EXISTS public.tribunal_source_universe (
    tribunal      VARCHAR(20) NOT NULL,
    source        VARCHAR(50) NOT NULL,
    universe_size INTEGER NOT NULL,
    updated_at    TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (tribunal, source)
);

-- Seed inicial: copia valores existentes de crawl_cursor para (tribunal, 'dgsi').
-- Idempotente: ON CONFLICT skipa se já houver registo. Permite re-run
-- da migration sem sobrescrever valores actualizados pelo
-- discover_universe.py.
INSERT INTO public.tribunal_source_universe (tribunal, source, universe_size)
SELECT cc.tribunal, 'dgsi', cc.estimated_universe_size
FROM public.crawl_cursor cc
WHERE cc.estimated_universe_size IS NOT NULL
  AND cc.estimated_universe_size > 0
ON CONFLICT (tribunal, source) DO NOTHING;

-- Seed para TC oficial: descoberto via probe HTTP em 2026-05-16
-- (`Resultado da pesquisa: 29225 registos.` na grid v22 sem filtros).
-- discover_universe.py vai actualizar este valor automaticamente
-- nas runs semanais.
INSERT INTO public.tribunal_source_universe (tribunal, source, universe_size)
VALUES ('TC', 'tc_official', 29225)
ON CONFLICT (tribunal, source) DO NOTHING;
