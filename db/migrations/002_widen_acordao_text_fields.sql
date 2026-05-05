-- Some DGSI rulings have decisao_resumo or url_original longer than 500 chars.
-- Convert those columns to TEXT so the crawler doesn't trip
-- StringDataRightTruncation on rare records.
--
-- The acordaos_recentes view references decisao_resumo and url_original,
-- so we drop and recreate it around the ALTER.

DROP VIEW IF EXISTS public.acordaos_recentes;

ALTER TABLE acordaos
    ALTER COLUMN decisao_resumo TYPE TEXT,
    ALTER COLUMN url_original   TYPE TEXT;

CREATE VIEW public.acordaos_recentes AS
SELECT
    a.id, a.tribunal, a.processo, a.data_sessao, a.relator,
    a.sumario, a.decisao_resumo, a.area_tematica, a.url_original,
    array_agg(d.nome ORDER BY ad.posicao) FILTER (WHERE d.nome IS NOT NULL) as descritores
FROM public.acordaos a
LEFT JOIN public.acordao_descritores ad ON a.id = ad.acordao_id
LEFT JOIN public.descritores d ON ad.descritor_id = d.id
GROUP BY a.id
ORDER BY a.data_sessao DESC;
