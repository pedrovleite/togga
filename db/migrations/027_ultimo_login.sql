-- Migration 027 — ultimo_login_em em utilizadores.
--
-- Anteriormente o admin dashboard usava MAX(sessoes.criado_em) como
-- "last login", mas logout faz DELETE da session → MAX retorna NULL.
-- Resultado: 8/12 users mostravam "—" no admin mesmo tendo já feito
-- login várias vezes.
--
-- Solução: coluna directa em utilizadores, actualizada em login + register.
-- Backfill com criado_em (registo = primeira sessão para self-registered).

SET lock_timeout = '60s';

ALTER TABLE utilizadores
    ADD COLUMN IF NOT EXISTS ultimo_login_em TIMESTAMP;

-- Backfill: para users sem ultimo_login_em, usar MAX(sessoes.criado_em)
-- se existir, ou criado_em do user (primeira session aprox).
UPDATE utilizadores u
SET ultimo_login_em = COALESCE(
    (SELECT MAX(criado_em) FROM sessoes WHERE utilizador_id = u.id),
    u.criado_em
)
WHERE u.ultimo_login_em IS NULL;
