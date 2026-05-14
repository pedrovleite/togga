-- TCAN (e possivelmente outros tribunais) publica descritores anormalmente
-- longos OU agregados por um separador que o parser não quebra, resultando
-- numa única "linha" > 300 chars. O INSERT em descritores rebenta com
-- StringDataRightTruncation e o batch inteiro sofre rollback no pipeline.
--
-- Solução: converter descritores.nome e nome_normalizado para TEXT.
--
-- A view acordaos_recentes referencia d.nome via array_agg. Apesar de
-- array_agg ser tipo-agnóstico, o dependency tracking do Postgres bloqueia
-- qualquer ALTER COLUMN TYPE numa coluna usada por view ("cannot alter type
-- of a column used by a view or rule"). Replicamos o pattern da migration
-- 002: DROP VIEW -> ALTER -> CREATE VIEW.
--
-- Idempotente: DROP VIEW IF EXISTS, e ALTER COLUMN TYPE TEXT numa coluna
-- já TEXT é no-op em PG.

DROP VIEW IF EXISTS public.acordaos_recentes;

ALTER TABLE public.descritores
    ALTER COLUMN nome TYPE TEXT,
    ALTER COLUMN nome_normalizado TYPE TEXT;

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
