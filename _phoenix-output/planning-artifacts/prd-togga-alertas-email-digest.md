# PRD — Alertas com Email Digest (Pro-only)

> Os utilizadores Pro poderão criar alertas (keyword + filtros) e receber
> 1 email diário agregando todos os matches dos seus alertas. Pricing
> ainda em definição — esta PRD foca-se na funcionalidade.

**Versão:** 1.0
**Data:** 2026-05-21
**Autor:** Pedro (Product Owner) + Claude
**Estado:** Draft
**Origem:** review pós-deploy multi-acordao revelou que `pro/alertas.py` router existe mas a tabela `alertas` nunca foi criada. Worker `check_alertas.py` existe mas nunca foi acionado.

---

## 1. Problema

A feature de alertas está 90% scaffolded mas 0% funcional em produção:

| Componente | Estado |
|---|---|
| Resend (provider email) | ✅ funcional (usado em password-reset) |
| `check_alertas.py` worker | ✅ implementado, com Meili search + email HTML template |
| `pro/alertas.py` router (CRUD) | ✅ implementado |
| Frontend `/alertas` page | ✅ UI completa (criar/listar/toggle/delete) |
| Tabela `app.alertas` em DB | ❌ não existe |
| Schema mismatch | ❌ router queries `FROM alertas` (public.alertas), mas outras Pro tables em `app.` |
| Cron entry para worker | ❌ inexistente |
| User pref de digest hour | ❌ inexistente |
| Unsubscribe link/token | ❌ inexistente |
| Aggregação per-user (not per-alerta) | ❌ worker actual envia 1 email/alerta |

Utilizadores Pro que abrem `/alertas` e tentam criar um alerta recebem 500 (relation does not exist).

---

## 2. Objetivos

- **OBJ-1**: alertas como feature Pro funcional end-to-end
- **OBJ-2**: 1 email digest agregado por user/dia (não 1/alerta)
- **OBJ-3**: hora do digest configurável pelo user (0-23 Europe/Lisbon, default 08)
- **OBJ-4**: skip email se 0 matches em todos os alertas do user
- **OBJ-5**: free tier vê paywall, Pro tier vê app
- **OBJ-6**: unsubscribe RGPD-compliant (link no email, single-click disable)
- **OBJ-7**: pricing TBD — não bloqueia desenvolvimento

---

## 3. Personas e use cases

**P1: Advogada (Ana, 35)** quer estar atenta a novos acórdãos sobre "responsabilidade civil médica" especificamente em STJ + TRL. Cria alerta com query + filtros tribunais. Recebe digest diário 08h com novidades.

**P2: Magistrado (Ricardo, 52)** quer saber quando há nova jurisprudência sobre uma área temática específica que está a estudar. Cria alerta com query + filtro `area_tematica="Direito Penal"`. Digest 17h porque prefere ler ao fim do dia.

**P3: Académico (Sousa, 60)** segue 5 áreas temáticas para a sua investigação. Cria 5 alertas separados (limit 10/user). Digest agregado 09h.

---

## 4. Requisitos Funcionais (FR)

### 4.1 Schema (FR-A)
- **FR-A1**: nova tabela `app.alertas`:
  ```sql
  CREATE TABLE app.alertas (
      id SERIAL PRIMARY KEY,
      user_id INT REFERENCES utilizadores(id) ON DELETE CASCADE,
      nome VARCHAR(100),
      query TEXT NOT NULL,
      tribunais VARCHAR(20)[],
      area_tematica VARCHAR(500),
      ativo BOOLEAN NOT NULL DEFAULT true,
      criado_em TIMESTAMP NOT NULL DEFAULT NOW()
  );
  CREATE INDEX idx_alertas_user_ativo ON app.alertas (user_id, ativo);
  ```
- **FR-A2**: novos campos em `utilizadores`:
  ```sql
  ALTER TABLE utilizadores
      ADD COLUMN digest_hora INT NOT NULL DEFAULT 8 CHECK (digest_hora BETWEEN 0 AND 23),
      ADD COLUMN ultimo_digest_em TIMESTAMP,
      ADD COLUMN digest_unsub_token UUID UNIQUE NOT NULL DEFAULT gen_random_uuid();
  ```
- **FR-A3**: migration idempotente — DO block para skip se já aplicada

### 4.2 API (FR-B)
- **FR-B1**: corrigir `routers/pro/alertas.py` para usar `app.alertas` (não `alertas`)
- **FR-B2**: extender `AlertaCreate` model: adicionar `nome` e `area_tematica`
- **FR-B3**: novo endpoint `PATCH /api/auth/me/digest-hora` — actualiza `digest_hora` do user autenticado
- **FR-B4**: novo endpoint público `GET /api/alertas/unsubscribe?token={uuid}` — encontra user via `digest_unsub_token`, marca TODOS os alertas como `ativo=false`, retorna 200 + página confirmação
- **FR-B5**: GET endpoint inclui `digest_hora` na resposta de `/me`

### 4.3 Worker (FR-C)
- **FR-C1**: refactor `check_alertas.py`:
  - Itera **users Pro** (não alertas)
  - Filter: `digest_hora = CURRENT_HOUR_LISBON` AND (`ultimo_digest_em IS NULL` OR `ultimo_digest_em < today_lisbon_midnight`)
  - Para cada user: collect alertas ativos, search Meili per alerta, agregar matches
  - Envia 1 email **só se total_matches > 0** (skip-if-zero)
  - Update `ultimo_digest_em = NOW()` no fim
- **FR-C2**: email template HTML com:
  - Subject: `Togga — N novidade(s) nos teus alertas`
  - Header: "Olá {nome}, {N} novidades para os teus {M} alertas"
  - Secções per-alerta com header (nome ou query) + acordãos novos
  - Per-alerta link "remover este alerta"
  - Footer: link gerir alertas + link unsubscribe geral
- **FR-C3**: respeitar Resend rate limit (10 req/s free, batch sequencial)

### 4.4 Cron (FR-D)
- **FR-D1**: `/etc/cron.d/togga-alertas-digest`:
  ```
  0 * * * * root /opt/togga/scripts/run-alertas-digest.sh >> /var/log/togga-alertas.log 2>&1
  ```
- **FR-D2**: wrapper bash `scripts/run-alertas-digest.sh`:
  - flock anti-overlap
  - docker compose run crawler python -m scripts.check_alertas
  - HC ping start/end

### 4.5 Frontend (FR-E)
- **FR-E1**: `/alertas` page para Pro:
  - Form criar: nome (opcional), query (obrigatório), tribunais (multi-select), área temática (opcional)
  - Lista alertas com toggle ativo/inativo e delete
  - **Dropdown "Hora do digest"** (00-23, label "Lisboa") com PATCH on change
- **FR-E2**: `/alertas` page para Free:
  - Soft paywall: mostra UI desactivada + CTA "Subscrever Pro — {pricing TBD}"
  - Mensagem clara sobre o que ganham
- **FR-E3**: `/api/alertas/unsubscribe?token=...` page (Next.js route) renderiza confirmação + link "voltar"

### 4.6 Compliance (FR-F)
- **FR-F1**: cada email tem footer "Cancelar inscrição: {link}" — link único per-user, single-click
- **FR-F2**: Resend webhook handler para `email.bounced` / `email.complained` (opcional v1.1, marcar `email_invalid=true` em users)
- **FR-F3**: nada de tracking pixels para já

### 4.7 Observabilidade (FR-G)
- **FR-G1**: per-run log em `/var/log/togga-alertas.log` com users processed, emails sent, errors
- **FR-G2**: `admin_audit_log` entry após run com `{users_checked, emails_sent, total_hits}`

---

## 5. Não-objetivos

- Per-processo tracking (Modelo 2 descartado em discussion 2026-05-21)
- Per-relator tracking
- Real-time notifications (só daily digest)
- Múltiplas horas/dia
- Webhook bounce handling automatizado (manual v1)
- SMS / push notifications
- Configurar template do email
- Pricing (TBD em PRD separado)
- Welcome email no signup (out of scope)

---

## 6. Constraints

- **CON-1**: Resend free tier (3k emails/mês). OK até ~3k Pro subscribers
- **CON-2**: Manter Pro-only — `require_pro` middleware em todos os endpoints
- **CON-3**: Não criar nova tabela para user preferences — extender `utilizadores` (3 colunas)
- **CON-4**: Worker em python via docker compose run (mesma pool do crawler)

---

## 7. Roadmap (multi-commit PR)

| # | Commit | Files | FRs |
|---|---|---|---|
| 1 | PRD doc | `_phoenix-output/planning-artifacts/prd-togga-alertas-email-digest.md` | - |
| 2 | Migration 025 | `db/migrations/025_alertas_schema.sql` | FR-A1, A2, A3 |
| 3 | API router fix | `api/routers/pro/alertas.py` | FR-B1, B2 |
| 4 | User pref endpoints | `api/routers/auth.py` + `api/dependencies.py` | FR-B3, B5 |
| 5 | Unsubscribe endpoint | `api/routers/alertas_public.py` (novo) | FR-B4 |
| 6 | Worker refactor | `api/scripts/check_alertas.py` (mover de api/ para crawler/scripts/) | FR-C1, C2, C3, FR-F1 |
| 7 | Cron + wrapper | `scripts/run-alertas-digest.sh`, `scripts/cron.d/togga-alertas-digest` | FR-D1, D2 |
| 8 | Frontend paywall + digest hour picker + area_tematica | `frontend/app/alertas/page.tsx` | FR-E1, E2 |
| 9 | Unsubscribe page | `frontend/app/alertas/unsubscribe/page.tsx` (novo) | FR-E3 |

---

## 8. Critérios de aceitação

- [ ] Migration 025 aplicada em prod sem erros (idempotente)
- [ ] Free user em `/alertas` vê paywall
- [ ] Pro user cria alerta com keyword + tribunais → SELECT da DB confirma row em `app.alertas`
- [ ] Pro user muda hora digest → user_row.digest_hora actualiza
- [ ] Cron horário corre sem warnings
- [ ] Test manual: criar alerta para o que existe, force run worker, confirmar email chega
- [ ] Test manual: criar alerta para query impossível, force run, confirmar 0 emails (skip-if-zero)
- [ ] Click unsubscribe → todos os alertas do user passam a `ativo=false`
- [ ] Email tem subject correto, sumário per-alerta, unsubscribe link válido
- [ ] `admin_audit_log` row criada após cada cron run
