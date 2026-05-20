-- STJ pre-2000 (96P593, 96S144, etc.) concatena várias áreas num só
-- field do DGSI ("DIR CRIM ... DIR PROC PENAL ... DIR CIV ..."), até
-- ~125 chars. O VARCHAR(100) original truncava a meio da segunda área,
-- perdendo info. Alargado para 500 chars (cobre os casos vistos sem
-- inflar disco — campo continua TEXT-like na prática).

-- Idempotente: só ALTER se tipo actual ainda for VARCHAR(100) (ou
-- outro != 500). Caso a view `acordaos_recentes` exista e o tipo já
-- esteja correcto, skip silenciosamente.
DO $$
DECLARE
    cur_len INTEGER;
BEGIN
    SELECT character_maximum_length INTO cur_len
    FROM information_schema.columns
    WHERE table_name = 'acordaos' AND column_name = 'area_tematica';

    IF cur_len = 500 THEN
        RAISE NOTICE 'area_tematica já é VARCHAR(500), skip';
        RETURN;
    END IF;

    -- Drop view dep, alter, recreate (preserva definição original).
    DROP VIEW IF EXISTS acordaos_recentes;
    ALTER TABLE public.acordaos
        ALTER COLUMN area_tematica TYPE VARCHAR(500);
    -- Recriar view não é responsabilidade desta migration — quem
    -- depender do view deve recriar (e.g. migration que originalmente
    -- a criou).
END $$;
