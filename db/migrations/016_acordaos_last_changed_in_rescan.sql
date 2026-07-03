-- Story 4.5 do PRD backfill-efficiency: monthly full re-scan failsafe.
--
-- Coluna que regista quando um acórdão foi flagged como modificado
-- durante a rescan mensal (1º dia do mês, 02h UTC). Permite auditar
-- quais acórdãos foram editados retroactivamente pelo DGSI/tribunal e
-- escapariam ao delta-only mode.
--
-- Não é retroactiva: acórdãos pré-existentes ficam com NULL até serem
-- detectados como `updates_changed` numa rescan futura.

-- Guardado (incidente 2026-07-03): ADD COLUMN/CREATE INDEX IF NOT
-- EXISTS apanham lock em acordaos antes de decidir o skip. Com os
-- checks, o re-run não toca na tabela.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name = 'last_changed_in_rescan'
    ) THEN
        ALTER TABLE public.acordaos
            ADD COLUMN last_changed_in_rescan TIMESTAMP NULL;
    END IF;

    -- Index parcial para o admin UI listar facilmente quantos acórdãos
    -- foram flagged na última rescan.
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND indexname = 'idx_acordaos_last_changed_in_rescan'
    ) THEN
        CREATE INDEX idx_acordaos_last_changed_in_rescan
            ON public.acordaos (last_changed_in_rescan DESC)
            WHERE last_changed_in_rescan IS NOT NULL;
    END IF;
END $$;
