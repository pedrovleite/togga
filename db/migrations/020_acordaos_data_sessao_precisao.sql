-- TC oficial recovery (2026-05-18): alguns acordaos pre-2005 não têm
-- data específica publicada no site — só o ano (parte do URL). Em vez
-- de NULL, guardamos `YYYY-01-01` + flag `data_sessao_precisao='year_only'`
-- para distinguir de datas exactas. UI mostra "2003" em vez de "01/01/2003"
-- quando precisão != 'exact'.

-- Guardado (incidente 2026-07-03): ADD COLUMN/CREATE INDEX IF NOT
-- EXISTS apanham lock em acordaos antes de decidir o skip. Com os
-- checks, o re-run não toca na tabela.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name = 'data_sessao_precisao'
    ) THEN
        ALTER TABLE public.acordaos
            ADD COLUMN data_sessao_precisao TEXT NOT NULL DEFAULT 'exact'
            CHECK (data_sessao_precisao IN ('exact', 'year_only'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND indexname = 'idx_acordaos_data_sessao_precisao'
    ) THEN
        CREATE INDEX idx_acordaos_data_sessao_precisao
            ON public.acordaos (data_sessao_precisao)
            WHERE data_sessao_precisao != 'exact';
    END IF;
END $$;
