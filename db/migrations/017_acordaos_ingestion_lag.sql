-- Story 3.4 do PRD backfill-efficiency: medir latência publicação→DB
-- (NFR-1: target <24h p95).
--
-- `ingestion_lag_seconds` regista quantos segundos passaram entre a
-- `data_sessao` do acórdão e o INSERT no nosso DB. Apenas populado para
-- runs em modo `delta` (pipeline filtra) — backfill apanha acórdãos
-- antigos com lag artificial enorme, contaminando o p95.
--
-- Não é retroactivo. Acórdãos pré-existentes ficam com NULL e não
-- aparecem nas agregações.

-- Guardado (incidente 2026-07-03): ADD COLUMN/CREATE INDEX IF NOT
-- EXISTS apanham lock em acordaos antes de decidir o skip. Com os
-- checks, o re-run não toca na tabela.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name = 'ingestion_lag_seconds'
    ) THEN
        ALTER TABLE public.acordaos
            ADD COLUMN ingestion_lag_seconds INT NULL;
    END IF;

    -- Index parcial para o endpoint `/admin/crawler/freshness` agregar
    -- percentis sobre uma janela. Inclui criado_em para o filtro WHERE
    -- last 7d ser eficiente.
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND indexname = 'idx_acordaos_ingestion_lag'
    ) THEN
        CREATE INDEX idx_acordaos_ingestion_lag
            ON public.acordaos (criado_em DESC)
            WHERE ingestion_lag_seconds IS NOT NULL;
    END IF;
END $$;
