-- STJ pre-2000 (96P593, 96S144, etc.) concatena várias áreas num só
-- field do DGSI ("DIR CRIM ... DIR PROC PENAL ... DIR CIV ..."), até
-- ~125 chars. O VARCHAR(100) original truncava a meio da segunda área,
-- perdendo info. Alargado para 500 chars (cobre os casos vistos sem
-- inflar disco — campo continua TEXT-like na prática).

ALTER TABLE public.acordaos
    ALTER COLUMN area_tematica TYPE VARCHAR(500);
