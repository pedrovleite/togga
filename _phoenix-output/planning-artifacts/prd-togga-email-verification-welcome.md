# PRD — Email Verification + Welcome Email + Open Signup

> Abrir signup público (mantendo Pro gated em beta) + verification flow
> via email + welcome email no registo. Resend já configurado e domain
> verificado (2026-05-21).

**Versão:** 1.0
**Data:** 2026-05-22
**Autor:** Pedro (Product Owner) + Claude
**Estado:** Draft
**Origem:** sessão 2026-05-21: review de password recovery descobriu que
signup está hard-gated em beta. Pedro decidiu abrir signup mas manter
checkout Pro gated.

---

## 1. Problema

### 1.1 Signup público fechado
- `POST /api/auth/register` retorna 403 quando `BETA_MODE=1` (auth.py:24)
- Link "Registar" em `/auth/login` UI escondido em beta mode
- Resultado: anyone que descubra togga.pt **não pode criar conta**, só
  os 13 beta users criados manualmente

### 1.2 Sem email verification
- Anyone podia registar-se com email não-seu (typo, fraude)
- Sem garantia de email válido → password recovery falha silenciosamente
- Sem proof-of-life de email

### 1.3 Sem welcome email
- User regista, é auto-logado, mas não recebe nada
- Zero onboarding via email
- Branding miss — primeiro contacto importante

---

## 2. Objetivos

- **OBJ-1**: Abrir signup público (free tier). Pro continua gated em beta
- **OBJ-2**: Verification soft gate — login OK, banner para verificar,
  features sensíveis (alertas, billing) requerem verified
- **OBJ-3**: Welcome email automático com verify link no signup
- **OBJ-4**: Token expiry 24h. Re-send rate limited
- **OBJ-5**: Existing users (13) auto-verified — beta testers sem fricção

---

## 3. Decisões (sessão 2026-05-22)

| Decisão | Escolha |
|---|---|
| Gate | **Soft** (login imediato, banner + features bloqueadas) |
| Welcome email | **Minimal** (welcome + verify link + 1 CTA) |
| Existing users | **Auto-verify todos** (são test users) |
| Token expiry | **24h** |
| Re-send rate limit | 1 / 5min, max 5/dia |

---

## 4. Requisitos Funcionais

### 4.1 Schema (FR-A)

```sql
-- Migration 026
CREATE TABLE IF NOT EXISTS email_verifications (
    id SERIAL PRIMARY KEY,
    utilizador_id INT NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
    token TEXT UNIQUE NOT NULL,
    expira_em TIMESTAMP NOT NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT NOW(),
    usado_em TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_email_verif_user ON email_verifications (utilizador_id);

ALTER TABLE utilizadores
    ADD COLUMN IF NOT EXISTS email_verified_em TIMESTAMP;

-- Backfill existing users (13) — testers/internal
UPDATE utilizadores SET email_verified_em = NOW() WHERE email_verified_em IS NULL;
```

### 4.2 Open Signup (FR-B)
- **FR-B1**: remover `if settings.beta_mode: 403` de `/api/auth/register`
- **FR-B2**: `/auth/login` mostra link "Registar" sempre (não escondido em beta)
- **FR-B3**: `/pro` page continua mostrar paywall com mensagem "Pro chega em breve" em beta

### 4.3 Email Verification (FR-C)
- **FR-C1**: `POST /api/auth/verify-email { token }` — valida token, marca
  `email_verified_em = NOW()` no user, marca `usado_em` no token
- **FR-C2**: `POST /api/auth/resend-verification` (require_auth) — rate
  limited (1/5min via redis), max 5/dia. Cria novo token, envia email
- **FR-C3**: tokens expiram 24h após criação

### 4.4 Register flow (FR-D)
- **FR-D1**: register cria token + envia welcome+verify email
- **FR-D2**: welcome email template:
  - Subject: "Bem-vindo à Togga"
  - HTML com: "Olá {nome}, bem-vindo!" + "Verifica o teu email aqui: [link]"
  + "Começa por pesquisar acórdãos: [togga.pt]"
- **FR-D3**: register response inclui `email_verified=false` (user UI
  sabe mostrar banner)

### 4.5 Frontend (FR-E)
- **FR-E1**: nova page `/auth/verify-email?token=X` chama API, mostra
  loading/success/expired/error states
- **FR-E2**: novo componente `EmailVerificationBanner` em `layout.tsx` —
  mostra a users autenticados não-verified, com CTA "Re-enviar email"
- **FR-E3**: Login UI: link "Registar" sempre visível

### 4.6 Soft Gates (FR-F)
- **FR-F1**: `POST /api/pro/alertas` retorna 403 se user.email_verified_em IS NULL
- **FR-F2**: search rate limit non-verified free: 1/dia (vs 3/dia verified
  free) via redis key `rate:search:{user_id}:{date}` com limite reduzido
- **FR-F3**: payments.py /checkout sem alteração (já gated por beta_mode
  + verified gate adicional opcional)

---

## 5. Não-objetivos

- 2FA (overkill para um beta)
- Phone verification
- Email validation antes de registar (e.g. typo detection)
- Re-send via UI desktop notifications
- OAuth (Google/Apple sign-in)

---

## 6. Roadmap (multi-commit)

| # | Commit | Files | FRs |
|---|---|---|---|
| 1 | PRD doc | `_phoenix-output/planning-artifacts/prd-togga-email-verification-welcome.md` | - |
| 2 | Migration 026 | `db/migrations/026_email_verifications.sql` | FR-A |
| 3 | Open signup | `api/routers/auth.py`, `frontend/app/auth/login/page.tsx` | FR-B1, B2 |
| 4 | Verify API endpoints | `api/routers/auth.py`, `api/models/user.py` | FR-C1, C2, C3 |
| 5 | Welcome email + token in register | `api/routers/auth.py` | FR-D |
| 6 | Frontend verify page + banner | `frontend/app/auth/verify-email/page.tsx`, `frontend/app/layout.tsx`, novo componente | FR-E |
| 7 | Soft gates | `api/routers/pro/alertas.py`, `api/dependencies.py` | FR-F |

---

## 7. Critérios de aceitação

- [ ] Anonymous user pode aceder `/auth/register` (não 403)
- [ ] Após signup: user logged in + recebe email "Bem-vindo + verify link"
- [ ] Banner top mostra "Verifica o teu email" + botão re-enviar
- [ ] Click link → `/auth/verify-email?token=X` → success → banner desaparece
- [ ] Existing users (13) sem banner (já verified pelo backfill)
- [ ] Tentar criar alerta com user não-verified → 403 com mensagem clara
- [ ] Tentar checkout em beta_mode → 503 (inalterado)
