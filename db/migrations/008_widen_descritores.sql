-- TCAN (e possivelmente outros tribunais) publica descritores anormalmente
-- longos OU agregados por um separador que o parser não quebra, resultando
-- numa única "linha" > 300 chars. O INSERT em descritores rebenta com
-- StringDataRightTruncation e o batch inteiro sofre rollback no pipeline.
--
-- Solução: converter descritores.nome e nome_normalizado para TEXT.
--
-- Há duas views que referenciam descritores.nome (acordaos_recentes e
-- top_descritores). O dependency tracking do PG bloqueia ALTER COLUMN
-- TYPE em colunas usadas por views, mesmo quando array_agg ou COUNT
-- seriam tipo-agnósticos. Replicamos o pattern da migration 002:
-- DROP VIEW -> ALTER -> CREATE VIEW.
--
-- Idempotente: DROP VIEW IF EXISTS, e ALTER COLUMN TYPE TEXT numa
-- coluna já TEXT é no-op em PG.
--
-- Nota: um deploy anterior aplicou parcialmente esta migration, deixando
-- acordaos_recentes dropped sem ter sido recriada. Esta versão recupera
-- o estado completo.

DROP VIEW IF EXISTS public.acordaos_recentes;
DROP VIEW IF EXISTS public.top_descritores;

ALTER TABLE public.descritores
    ALTER COLUMN nome TYPE TEXT,
    ALTER COLUMN nome_normalizado TYPE TEXT;

CREATE VIEW public.top_descritores AS
SELECT d.nome, COUNT(*) as total
FROM public.descritores d
JOIN public.acordao_descritores ad ON d.id = ad.descritor_id
GROUP BY d.id, d.nome
ORDER BY total DESC;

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
