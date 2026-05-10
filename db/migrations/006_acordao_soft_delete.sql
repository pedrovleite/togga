-- Soft-delete para takedown (Story 11.7). Ver TAKEDOWN.md.
-- Acórdãos com removed_at NOT NULL são tratados como inexistentes
-- para o utilizador final mas ficam preservados na DB para auditoria.

ALTER TABLE public.acordaos
    ADD COLUMN IF NOT EXISTS removed_at TIMESTAMP NULL,
    ADD COLUMN IF NOT EXISTS removed_reason TEXT NULL;

-- Filtro habitual será WHERE removed_at IS NULL — index parcial é
-- mais barato que index completo nesta coluna.
CREATE INDEX IF NOT EXISTS idx_acordaos_removed_at
    ON public.acordaos (removed_at)
    WHERE removed_at IS NOT NULL;
