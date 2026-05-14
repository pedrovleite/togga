-- TCAN (e possivelmente outros tribunais) publica descritores anormalmente
-- longos OU agregados por um separador que o parser não quebra, resultando
-- numa única "linha" > 300 chars. O INSERT em descritores rebenta com
-- StringDataRightTruncation e o batch inteiro sofre rollback no pipeline.
--
-- Solução: converter descritores.nome e nome_normalizado para TEXT.
-- VARCHAR -> TEXT em Postgres é metadata-only quando não há CHECK constraint
-- baseado no tipo — não há table rewrite, lock é instantâneo.
--
-- O UNIQUE(nome_normalizado) e o índice idx_descritores_nome operam sobre
-- a coluna independentemente do tipo, ficam preservados pelo ALTER TYPE.
-- A view acordaos_recentes referencia d.nome via array_agg, que é
-- tipo-agnóstico — não precisa de DROP/RECREATE.

ALTER TABLE public.descritores
    ALTER COLUMN nome TYPE TEXT,
    ALTER COLUMN nome_normalizado TYPE TEXT;
