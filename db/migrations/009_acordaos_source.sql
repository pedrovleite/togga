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

-- Guardado (incidente 2026-07-03): ADD COLUMN/CREATE INDEX IF NOT
-- EXISTS apanham lock em acordaos antes de decidir o skip. Com os
-- checks, o re-run não toca na tabela.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'acordaos'
          AND column_name = 'source'
    ) THEN
        ALTER TABLE public.acordaos
            ADD COLUMN source VARCHAR(20) NOT NULL DEFAULT 'dgsi';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE constraint_name = 'acordaos_source_check'
          AND table_name = 'acordaos'
    ) THEN
        ALTER TABLE public.acordaos
            ADD CONSTRAINT acordaos_source_check
            CHECK (source IN ('dgsi', 'tc_official'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = 'public' AND indexname = 'idx_acordaos_source'
    ) THEN
        CREATE INDEX idx_acordaos_source ON public.acordaos(source);
    END IF;
END $$;
