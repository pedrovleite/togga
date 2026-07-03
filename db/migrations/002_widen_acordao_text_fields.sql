-- Some DGSI rulings have decisao_resumo or url_original longer than 500 chars.
-- Convert those columns to TEXT so the crawler doesn't trip
-- StringDataRightTruncation on rare records.
--
-- The acordaos_recentes view references decisao_resumo and url_original,
-- so we drop and recreate it around the ALTER.
--
-- Condicional (incidente 2026-07-03): a versão anterior fazia
-- DROP VIEW → ALTER → CREATE VIEW incondicionalmente em cada deploy.
-- O ALTER exige ACCESS EXCLUSIVE em acordaos (400k rows) e apanhou
-- lock timeout contra o crawler activo — como o psql não corre a
-- migration numa transaction, o DROP VIEW ficou commitado e a view
-- órfã. Agora: só mexe quando as colunas ainda não são TEXT, e a
-- view é recriada sempre que estiver em falta (auto-recuperação do
-- estado órfão).

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name IN ('decisao_resumo', 'url_original')
          AND data_type <> 'text'
    ) THEN
        DROP VIEW IF EXISTS public.acordaos_recentes;
        ALTER TABLE public.acordaos
            ALTER COLUMN decisao_resumo TYPE TEXT,
            ALTER COLUMN url_original   TYPE TEXT;
    ELSE
        RAISE NOTICE 'decisao_resumo/url_original já são TEXT, skip ALTER';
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
