-- Rollback da migration 023 — Multi-Acórdão.
--
-- WARNING: este rollback FALHA se já existem rows multi-acórdão
-- (mesmo `(tribunal, processo)`, diferente `url_original`) inseridas
-- pelo pipeline v2. Caso aconteceu, rollback é IMPOSSÍVEL sem
-- data loss — operador decide: drop excess rows ou aceitar permanent
-- forward-only migration.
--
-- Para detectar se rollback ainda viável:
-- SELECT tribunal, processo, COUNT(*) FROM acordaos
-- WHERE removed_at IS NULL
-- GROUP BY 1,2 HAVING COUNT(*) > 1;
-- Esperado: 0 rows (pre-flip de pipeline v2). Se > 0, NÃO correr este script.
--
-- Story 2.3 do PRD multi-acórdão.

SET lock_timeout = '120s';

ALTER TABLE acordaos DROP CONSTRAINT IF EXISTS acordaos_tribunal_source_url_key;

ALTER TABLE acordaos ADD CONSTRAINT acordaos_tribunal_processo_key
    UNIQUE (tribunal, processo);

-- Post-validation: confirma que rollback foi limpo
-- SELECT conname FROM pg_constraint
-- WHERE conrelid = 'acordaos'::regclass AND contype = 'u';
