-- Distingue a origem do acórdão. Necessário para o spider TC oficial
-- (tribunalconstitucional.pt) que adiciona acórdãos do Tribunal
-- Constitucional ausentes do DGSI.
--
-- Default 'dgsi' garante que registos pré-existentes ficam classificados
-- sem backfill explícito. O CHECK constraint deixa a porta aberta para
-- novas fontes (ex.: tcas_official) sem mudar o schema.
--
-- Idempotente: ADD COLUMN IF NOT EXISTS + checks com DO blocks. O
-- DEFAULT preserva acórdãos existentes (~93k em produção).

ALTER TABLE public.acordaos
    ADD COLUMN IF NOT EXISTS source VARCHAR(20) NOT NULL DEFAULT 'dgsi';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE constraint_name = 'acordaos_source_check'
          AND table_name = 'acordaos'
    ) THEN
        ALTER TABLE public.acordaos
            ADD CONSTRAINT acordaos_source_check
            CHECK (source IN ('dgsi', 'tc_official'));
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_acordaos_source ON public.acordaos(source);
