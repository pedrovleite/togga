-- TC oficial recovery (2026-05-18): alguns acordaos pre-2005 não têm
-- data específica publicada no site — só o ano (parte do URL). Em vez
-- de NULL, guardamos `YYYY-01-01` + flag `data_sessao_precisao='year_only'`
-- para distinguir de datas exactas. UI mostra "2003" em vez de "01/01/2003"
-- quando precisão != 'exact'.

ALTER TABLE public.acordaos
    ADD COLUMN IF NOT EXISTS data_sessao_precisao TEXT NOT NULL DEFAULT 'exact'
    CHECK (data_sessao_precisao IN ('exact', 'year_only'));

CREATE INDEX IF NOT EXISTS idx_acordaos_data_sessao_precisao
    ON public.acordaos (data_sessao_precisao)
    WHERE data_sessao_precisao != 'exact';
