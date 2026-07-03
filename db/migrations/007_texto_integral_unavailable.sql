-- Story 11.9 — distinguir "DGSI nunca publicou o texto integral" de
-- "ainda não fizemos backfill". A primeira é definitiva (mostrar
-- mensagem clara ao utilizador), a segunda é temporária.

-- Guardado (incidente 2026-07-03): ADD COLUMN IF NOT EXISTS apanha
-- ACCESS EXCLUSIVE em acordaos antes de verificar a coluna. O backfill
-- UPDATE (full-table scan) também passa a correr só quando a coluna
-- acabou de ser criada — antes re-corria em todos os deploys.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name = 'texto_integral_unavailable'
    ) THEN
        ALTER TABLE public.acordaos
            ADD COLUMN texto_integral_unavailable BOOLEAN NOT NULL DEFAULT FALSE;

        -- Backfill inicial da flag: rows que (1) não têm texto integral
        -- (<200 chars) e (2) têm sumário OU decisão preenchidos com >50
        -- chars. A heurística é: se o parser apanhou metadados ricos mas
        -- não texto integral, é porque a DGSI publicou o acórdão sem texto
        -- (caso típico do TC, STA antigos). Distingue de rows que falharam
        -- por bug de parsing (que teriam todos os campos vazios).
        UPDATE public.acordaos
        SET texto_integral_unavailable = TRUE
        WHERE texto_integral_unavailable = FALSE
          AND (texto_integral IS NULL OR LENGTH(COALESCE(texto_integral, '')) < 200)
          AND (
                LENGTH(COALESCE(sumario, '')) >= 50
             OR LENGTH(COALESCE(decisao_resumo, '')) >= 50
          );
    END IF;
END $$;
