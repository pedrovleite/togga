-- Migration 025 — Alertas Email Digest schema (PRD alertas-email-digest)
--
-- Adiciona `app.alertas` + 3 novas colunas em `utilizadores`:
-- - digest_hora: 0-23 (Europe/Lisbon)
-- - ultimo_digest_em: watermark do último digest enviado
-- - digest_unsub_token: UUID único por user para unsubscribe via link
--
-- Idempotente via DO blocks + IF NOT EXISTS.

SET lock_timeout = '60s';

-- Schema app já existe (criado em migrations anteriores para anotacoes,
-- colecoes, etc). Garantir gen_random_uuid() disponível.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS app.alertas (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
    nome VARCHAR(100),
    query TEXT NOT NULL,
    tribunais VARCHAR(20)[],
    area_tematica VARCHAR(500),
    ativo BOOLEAN NOT NULL DEFAULT true,
    criado_em TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_alertas_user_ativo
    ON app.alertas (user_id, ativo);

-- Adicionar colunas a utilizadores. ALTER ADD COLUMN IF NOT EXISTS é
-- nativo em PG9.6+, mas com CHECK e DEFAULT prefer DO block para
-- mensagem clara em re-deploy.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'utilizadores' AND column_name = 'digest_hora'
    ) THEN
        ALTER TABLE utilizadores
            ADD COLUMN digest_hora INT NOT NULL DEFAULT 8
                CHECK (digest_hora BETWEEN 0 AND 23);
        RAISE NOTICE 'utilizadores.digest_hora criada';
    ELSE
        RAISE NOTICE 'utilizadores.digest_hora já existe, skip';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'utilizadores' AND column_name = 'ultimo_digest_em'
    ) THEN
        ALTER TABLE utilizadores ADD COLUMN ultimo_digest_em TIMESTAMP;
        RAISE NOTICE 'utilizadores.ultimo_digest_em criada';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'utilizadores' AND column_name = 'digest_unsub_token'
    ) THEN
        -- DEFAULT gen_random_uuid() é VOLATILE → PG11+ avalia por-row
        -- para existing data, dando UUID único a cada utilizador.
        ALTER TABLE utilizadores
            ADD COLUMN digest_unsub_token UUID NOT NULL DEFAULT gen_random_uuid();
        CREATE UNIQUE INDEX idx_utilizadores_unsub_token
            ON utilizadores (digest_unsub_token);
        RAISE NOTICE 'utilizadores.digest_unsub_token criada';
    END IF;
END $$;
