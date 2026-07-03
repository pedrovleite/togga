-- Watermark para indexação incremental no Meilisearch.
-- Cada run do scripts/index_meilisearch grava aqui o último atualizado_em
-- processado com sucesso; a run seguinte filtra WHERE atualizado_em > watermark.

CREATE TABLE IF NOT EXISTS public.meili_index_state (
    index_name      VARCHAR(64) PRIMARY KEY,
    last_indexed_at TIMESTAMP NOT NULL DEFAULT '1970-01-01 00:00:00',
    docs_indexed    BIGINT NOT NULL DEFAULT 0,
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

INSERT INTO public.meili_index_state (index_name, last_indexed_at)
VALUES ('acordaos', '1970-01-01 00:00:00')
ON CONFLICT (index_name) DO NOTHING;

-- Index para o filtro WHERE atualizado_em > watermark ser barato.
-- Guardado por pg_indexes (incidente 2026-07-03): CREATE INDEX IF NOT
-- EXISTS apanha ShareLock em acordaos ANTES de decidir o skip — em
-- deploys com crawler activo isso é lock timeout. Com o check em
-- pg_indexes, o caminho comum não toca na tabela.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND indexname = 'idx_acordaos_atualizado_em'
    ) THEN
        CREATE INDEX idx_acordaos_atualizado_em
            ON public.acordaos (atualizado_em);
    END IF;
END $$;
