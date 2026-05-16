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

ALTER TABLE public.acordaos
    ADD COLUMN IF NOT EXISTS ingestion_lag_seconds INT NULL;

-- Index parcial para o endpoint `/admin/crawler/freshness` agregar
-- percentis sobre uma janela. Inclui criado_em para o filtro WHERE
-- last 7d ser eficiente.
CREATE INDEX IF NOT EXISTS idx_acordaos_ingestion_lag
    ON public.acordaos (criado_em DESC)
    WHERE ingestion_lag_seconds IS NOT NULL;
