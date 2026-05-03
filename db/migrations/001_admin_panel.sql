-- Epic 9: Painel de Administração
-- Story 9.1: flag is_admin
-- Story 9.5: tabela admin_audit_log

ALTER TABLE utilizadores
    ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS admin_audit_log (
    id              SERIAL PRIMARY KEY,
    admin_id        INT NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
    acao            VARCHAR(50) NOT NULL,
    alvo_user_id    INT REFERENCES utilizadores(id) ON DELETE SET NULL,
    detalhes        JSONB,
    criado_em       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_admin_id ON admin_audit_log(admin_id);
CREATE INDEX IF NOT EXISTS idx_audit_criado_em ON admin_audit_log(criado_em DESC);
