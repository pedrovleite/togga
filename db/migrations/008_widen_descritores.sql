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
-- seriam tipo-agnósticos.
--
-- Condicional (incidente 2026-07-03, mesmo padrão da 002): só faz
-- DROP/ALTER quando as colunas ainda não são TEXT — a versão anterior
-- apanhava ACCESS EXCLUSIVE em descritores e dropava/recriava as duas
-- views em TODOS os deploys. As views são recriadas sempre que
-- estiverem em falta (auto-recuperação de estado órfão, que já
-- aconteceu duas vezes com acordaos_recentes).

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'descritores'
          AND column_name IN ('nome', 'nome_normalizado')
          AND data_type <> 'text'
    ) THEN
        DROP VIEW IF EXISTS public.acordaos_recentes;
        DROP VIEW IF EXISTS public.top_descritores;
        ALTER TABLE public.descritores
            ALTER COLUMN nome TYPE TEXT,
            ALTER COLUMN nome_normalizado TYPE TEXT;
    ELSE
        RAISE NOTICE 'descritores.nome/nome_normalizado já são TEXT, skip ALTER';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_views
        WHERE schemaname = 'public' AND viewname = 'top_descritores'
    ) THEN
        EXECUTE $view$
            CREATE VIEW public.top_descritores AS
            SELECT d.nome, COUNT(*) as total
            FROM public.descritores d
            JOIN public.acordao_descritores ad ON d.id = ad.descritor_id
            GROUP BY d.id, d.nome
            ORDER BY total DESC
        $view$;
        RAISE NOTICE 'view top_descritores recriada';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_views
        WHERE schemaname = 'public' AND viewname = 'acordaos_recentes'
    ) THEN
        EXECUTE $view$
            CREATE VIEW public.acordaos_recentes AS
            SELECT
                a.id, a.tribunal, a.processo, a.data_sessao, a.relator,
                a.sumario, a.decisao_resumo, a.area_tematica, a.url_original,
                array_agg(d.nome ORDER BY ad.posicao) FILTER (WHERE d.nome IS NOT NULL) as descritores
            FROM public.acordaos a
            LEFT JOIN public.acordao_descritores ad ON a.id = ad.acordao_id
            LEFT JOIN public.descritores d ON ad.descritor_id = d.id
            GROUP BY a.id
            ORDER BY a.data_sessao DESC
        $view$;
        RAISE NOTICE 'view acordaos_recentes recriada';
    END IF;
END $$;
