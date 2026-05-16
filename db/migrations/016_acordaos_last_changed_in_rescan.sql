-- Story 4.5 do PRD backfill-efficiency: monthly full re-scan failsafe.
--
-- Coluna que regista quando um acórdão foi flagged como modificado
-- durante a rescan mensal (1º dia do mês, 02h UTC). Permite auditar
-- quais acórdãos foram editados retroactivamente pelo DGSI/tribunal e
-- escapariam ao delta-only mode.
--
-- Não é retroactiva: acórdãos pré-existentes ficam com NULL até serem
-- detectados como `updates_changed` numa rescan futura.

ALTER TABLE public.acordaos
    ADD COLUMN IF NOT EXISTS last_changed_in_rescan TIMESTAMP NULL;

-- Index parcial para o admin UI listar facilmente quantos acórdãos
-- foram flagged na última rescan.
CREATE INDEX IF NOT EXISTS idx_acordaos_last_changed_in_rescan
    ON public.acordaos (last_changed_in_rescan DESC)
    WHERE last_changed_in_rescan IS NOT NULL;
