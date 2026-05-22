-- Migration 026 — Email Verifications (PRD email-verification-welcome)
--
-- Cria tabela de tokens de verification + coluna watermark em
-- `utilizadores`. Backfill: marca todos os users existentes como
-- verified (são test/beta users — auto-trust).
--
-- Idempotente via IF NOT EXISTS.

SET lock_timeout = '60s';

CREATE TABLE IF NOT EXISTS email_verifications (
    id SERIAL PRIMARY KEY,
    utilizador_id INT NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
    token TEXT UNIQUE NOT NULL,
    expira_em TIMESTAMP NOT NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT NOW(),
    usado_em TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_email_verif_user
    ON email_verifications (utilizador_id);

CREATE INDEX IF NOT EXISTS idx_email_verif_token
    ON email_verifications (token) WHERE usado_em IS NULL;

ALTER TABLE utilizadores
    ADD COLUMN IF NOT EXISTS email_verified_em TIMESTAMP;

-- Backfill: existing users (13 testers/internal) auto-verified.
-- Idempotente — se já tinham email_verified_em, mantém.
UPDATE utilizadores
SET email_verified_em = NOW()
WHERE email_verified_em IS NULL;
