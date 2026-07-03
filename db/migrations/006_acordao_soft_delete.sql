-- Soft-delete para takedown (Story 11.7). Ver TAKEDOWN.md.
-- Acórdãos com removed_at NOT NULL são tratados como inexistentes
-- para o utilizador final mas ficam preservados na DB para auditoria.

-- Guardado (incidente 2026-07-03): ADD COLUMN IF NOT EXISTS apanha
-- ACCESS EXCLUSIVE em acordaos ANTES de verificar a coluna; CREATE
-- INDEX IF NOT EXISTS idem com ShareLock. Com os checks em
-- information_schema/pg_indexes, o re-run não toca na tabela.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name = 'removed_at'
    ) THEN
        ALTER TABLE public.acordaos
            ADD COLUMN removed_at TIMESTAMP NULL,
            ADD COLUMN removed_reason TEXT NULL;
    END IF;

    -- Filtro habitual será WHERE removed_at IS NULL — index parcial é
    -- mais barato que index completo nesta coluna.
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND indexname = 'idx_acordaos_removed_at'
    ) THEN
        CREATE INDEX idx_acordaos_removed_at
            ON public.acordaos (removed_at)
            WHERE removed_at IS NOT NULL;
    END IF;
END $$;
