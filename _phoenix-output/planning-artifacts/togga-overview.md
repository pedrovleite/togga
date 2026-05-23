# Togga — Visão geral do produto

> Plataforma de pesquisa e leitura de jurisprudência portuguesa.
> Acórdãos dos tribunais superiores, finalmente legíveis.

**Versão:** 1.0
**Data:** 2026-05-23
**Estado:** Beta privado · 411.527 acórdãos · 14 utilizadores · pronto técnico para Pro launch

---

## 1. O problema

Em Portugal, **toda a jurisprudência dos tribunais superiores é pública**
por imposição constitucional (art. 206.º CRP). Está disponível, mas
acessá-la é dolorosamente mau:

- **DGSI** (dgsi.pt) — interface Lotus Notes de 1999, paginação não estável,
  pesquisa boolean limitada, leitura desformatada, mobile inutilizável.
- **Tribunal Constitucional** — site separado (tribunalconstitucional.pt),
  formato diferente, ainda mais frágil.
- **Concorrentes pagos** (juris.stj.pt, jurisprudencia.pt) — UX igualmente
  datada, agregação parcial, sem alertas decentes.

O resultado: um advogado, magistrado, académico ou estudante perde
**horas por semana** para encontrar acórdãos que já existem em texto puro
desde antes de eles próprios nascerem.

---

## 2. A solução

Togga agrega **todos os tribunais superiores portugueses num único motor
de pesquisa**, com texto formatado para mobile, descritores clicáveis,
alertas por email e leitura sem ruído visual.

### Visão de produto

> "Pesquisar jurisprudência portuguesa devia demorar 5 segundos, não 5
> minutos. Ler um acórdão devia caber num ecrã de telemóvel sem dor."

### O que existe hoje

| Tribunal | Cobertura | Source |
|---|---:|---|
| STA (Supremo Administrativo) | 100% (89.700) | DGSI |
| STJ (Supremo de Justiça) | 100% (71.147) | DGSI |
| TC (Constitucional) — dgsi | 100% (6.105) | DGSI |
| TC (Constitucional) — oficial | 98.94% (28.931) | tribunalconstitucional.pt |
| TCAN (Central Adm. Norte) | 100% (14.949) | DGSI |
| TCAS (Central Adm. Sul) | 100% (25.618) | DGSI |
| TCON (Contas) | 100% (1.235) | DGSI |
| TRC (Relação Coimbra) | 100% (16.479) | DGSI |
| TRE (Relação Évora) | 100% (17.889) | DGSI |
| TRG (Relação Guimarães) | 100% (15.454) | DGSI |
| TRL (Relação Lisboa) | 100% (60.298) | DGSI |
| TRP (Relação Porto) | 100% (63.537) | DGSI |
| **Total** | | **411.527 acórdãos** |

12 (tribunal, source) tuplos. Cobertura agregada **>99%** do universo
DGSI + TC oficial conhecido.

---

## 3. Quem usa

### Personas

**P1 — Ana, Advogada (35)** · litigation
- Pesquisa diariamente acórdãos para sustentar peças
- Quer encontrar rapidamente jurisprudência sobre tema X
- Lê em mobile durante deslocações
- Paga subscrição para alertas diários sobre o seu tema

**P2 — Ricardo, Magistrado (52)** · Tribunal da Relação
- Estuda jurisprudência de superiores antes de decidir
- Precisa comparar entendimentos entre tribunais
- Mobile e desktop indiferentes
- Free é suficiente; usa Togga por conforto

**P3 — Mariana, Estudante Direito (22)** · 4º ano
- Pesquisa para trabalhos académicos
- Precisa encontrar acórdãos sobre conceitos abstractos
- Mobile-heavy
- Free é suficiente; uso ocasional

**P4 — Prof. Sousa, Académico (60)** · investigação
- Estuda padrões de decisão num tema longo prazo
- Quer ver vários acórdãos de um relator específico
- Desktop preferido
- Subscreve Pro para exportar / anotar

**P5 — Cidadão curioso** · qualquer idade
- Quer entender uma decisão sobre tema mediático
- Mobile, ocasional
- Free, sem necessidade

---

## 4. Funcionalidades

### Free tier (qualquer pessoa)
- Pesquisa unificada full-text (Meilisearch)
- Filtros: tribunal, data, área temática, relator, descritor
- Leitura formatada de acórdãos (texto integral)
- Descritores clicáveis (navegação por tema)
- Páginas por tribunal e processo
- Mobile-first (responsive completo)
- Estatísticas agregadas (acórdãos por ano, top tribunais, etc)
- Verificação email obrigatória para 3 pesquisas/dia (não-verificado limitado a 1/dia)
- Histórico de pesquisas pessoal
- Coleções (organizar acórdãos por tema)
- Anotações privadas em acórdãos
- Recuperação de password por email

### Pro tier (subscrição)
- **Tudo o Free +**:
- **Pesquisas ilimitadas** (sem rate limit diário)
- **Alertas por email**: até 10 alertas por keyword/tribunal/área, com digest diário agregado, hora configurável (0-23 Europe/Lisbon)
- **Exportação**: PDF (justificado ou normal) e DOCX
- **Citações cruzadas** entre acórdãos
- **API**: futuro (B2B)

### Admin (interno)
- Dashboard `/admin` com health bar, KPIs, funnel signup→verify→1ª acção
- Lista enriquecida de utilizadores (last login, # alertas, # notas, etc)
- Actividade recente
- `/admin/crawler` — operacional: cobertura, watchdog, ritmo, ETA, freshness
- `/admin/logs` — viewer de logs por service
- `/admin/audit` — audit trail de actions

---

## 5. Arquitectura técnica

### Stack

```
┌──────────────────────────────────────────────────┐
│  Frontend: Next.js 16 + React 19 + Tailwind 4    │  ← togga.pt
│  Cookies HttpOnly, SSR, TypeScript               │
└──────────────────────────────────────────────────┘
              │
              │ HTTPS, JSON
              ▼
┌──────────────────────────────────────────────────┐
│  API: FastAPI (Python 3.14) + Uvicorn/Gunicorn   │
│  asyncpg, redis-py, Stripe SDK, Resend SDK       │
└──────────────────────────────────────────────────┘
        │           │             │
        ▼           ▼             ▼
   ┌────────┐  ┌──────────┐  ┌─────────────┐
   │ PG 16  │  │  Redis   │  │ Meilisearch │
   │ togga  │  │  cache + │  │   v1.6      │
   │ 411k   │  │ rate-limit│ │ search idx  │
   └────────┘  └──────────┘  └─────────────┘
        ▲
        │ writes
   ┌────────────────────────────────────────┐
   │  Crawler: Scrapy 2.15 + BeautifulSoup  │
   │  12 spiders (11 DGSI + tc_official)    │
   │  Pipeline UPSERT v2 com SAVEPOINT      │
   └────────────────────────────────────────┘
        ▲
        │ HTTP
   ┌────────────────────────────────────────┐
   │  Sources                               │
   │  · dgsi.pt (Lotus Notes 1999)          │
   │  · tribunalconstitucional.pt           │
   └────────────────────────────────────────┘

   Email: Resend SDK + DKIM/SPF/DMARC togga.pt verified
   Hosting: Hetzner CX42 (Alemanha) — 4 vCPU, 8GB RAM, 80GB SSD
   Payments: Stripe (Irlanda) — código pronto, BETA_MODE gate
```

### Decisões arquitecturais notáveis

- **Single VPS** (Hetzner Cloud) — não cloud-native nem k8s. Custo €17/mês. Suficiente até ~10k Pro subscribers.
- **PostgreSQL** como source of truth — Meili é só índice de search (rebuild-able). Backup = pg_dump nightly.
- **Meilisearch** > Elasticsearch por simplicidade operacional e portuguesa stemming OK.
- **Sem cookies de tracking** — RGPD-friendly, sem consent banner.
- **Cookies essenciais** apenas: `session_token` HttpOnly+Secure+SameSite.

---

## 6. Crawler — coração do sistema

### Spiders (12 no total)

11 DGSI (Lotus Notes uniform pattern):
`sta`, `stj`, `tc`, `tcon`, `trl`, `trp`, `trc`, `trg`, `tre`, `tcas`, `tcan`

1 oficial:
`tc_official` (acordaosv22 grid no tribunalconstitucional.pt)

### Modos

**Backfill (overnight)**: cursor sequencial Lotus Notes (`Start=N&Count=100`),
percorre todo o universo do tribunal. Cron a cada 5h, paralelo 7 spiders,
timeout 4.5h por slot.

**Delta (daily-update)**: cada spider apanha primeiras N páginas do
índice (delta_pages=3 = ~300 acórdãos mais recentes). Captura
publicações do dia anterior. Cron diário 04:35 UTC.

**Audit + recovery**: scripts on-demand (`audit_coverage.py`,
`audit_coverage_tc.py`) que comparam hex IDs do grid DGSI vs `url_original`
em DB. Output = URLs missing, recuperadas via spider em modo `audit_urls_file`.

**TC stubs retry**: cron semanal (Domingos 06:00 UTC) re-tenta 312 URLs
known-empty stubs no TC oficial. Se o tribunal preencher conteúdo,
apanhamos automaticamente.

**Monthly rescan**: 1º dia do mês 02:00 UTC, re-walk full grid de todos.

### Pipeline (Scrapy → PostgreSQL)

```
HTML → BS4 parser → dict item → pipeline → DB
                                    │
                                    ├─ SAVEPOINT item_save
                                    ├─ UPSERT acordaos
                                    │    ON CONFLICT (tribunal, source, url_original)
                                    │    DO UPDATE SET ... WHERE hash_conteudo != EXCLUDED.hash_conteudo
                                    ├─ UPSERT descritores
                                    │    INSERT ... ON CONFLICT (nome_normalizado) DO NOTHING
                                    │    (sorted by name para evitar deadlock)
                                    ├─ INSERT acordao_descritores (FK)
                                    ├─ RELEASE SAVEPOINT
                                    └─ Per-item rollback se erro
```

### Schema crítico

Migração 023 (mais recente importante): UNIQUE `(tribunal, source, url_original)`
em vez de `(tribunal, processo)`. Permite **múltiplos acórdãos por
processo** (decisão sumária + plenário no TC, republicações com novos
hex doc_ids no DGSI). Antes colapsava silenciosamente.

Migração 024: `ingestion_lag_seconds INT → BIGINT`. Acórdãos pre-1958
(STJ tem desde 1932) ultrapassavam INT max em segundos desde data_sessao.

Migração 027: `ultimo_login_em` em utilizadores. Logout apaga session,
perde signal de "último login" — agora persiste.

---

## 7. Frontend

### Pages principais
- `/` — landing
- `/search?q=...&tribunal=X` — pesquisa
- `/acordao/{id}` — leitura
- `/processo/{X}/{tribunal}` — todos os acórdãos para o mesmo processo
- `/tribunais` — lista
- `/tribunal/{codigo}` — todos do tribunal
- `/estatisticas` — agregadas
- `/faqs`
- `/alertas` (Pro) — gerir alertas + dropdown hora digest
- `/alertas/unsubscribe?token=...` — opt-out RGPD
- `/colecoes`, `/historico` (autenticado)
- `/auth/login`, `/auth/register`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/verify-email`
- `/privacidade`, `/termos`, `/cookies` (RGPD compliance)
- `/admin` (admin) — dashboard
- `/admin/crawler`, `/admin/logs`, `/admin/audit`

### Princípios UX
- Mobile-first (desktop = enhancement)
- Minimal greyscale + amber accents
- Server-side rendered (SSR) onde possível
- WCAG AA accessibility (acordao-ux PRD)
- JSON-LD structured data para SEO
- Sitemap.ts dinâmico
- Hamburger menu mobile/tablet (<1024px), nav inline ≥1024px
- Light/dark theme com prefers-color-scheme + localStorage

---

## 8. Backend / API

### Endpoints principais

```
POST /api/auth/register      — signup público
POST /api/auth/login          — auth
POST /api/auth/logout
GET  /api/auth/me             — current user (incl. digest_hora + email_verified)
POST /api/auth/forgot-password — envia email reset via Resend
POST /api/auth/reset-password — valida token + hash nova password
POST /api/auth/verify-email   — public, token validation
POST /api/auth/resend-verification — rate limited 1/5min, max 5/dia
PATCH /api/auth/me/digest-hora — actualiza hora preferida digest

GET  /api/search?q=...        — Meilisearch full-text
GET  /api/acordaos/{id}       — leitura
GET  /api/processos/{X}       — multi-acórdão por processo
GET  /api/tribunais
GET  /api/descritores
GET  /api/relatores
GET  /api/stats               — homepage stats

POST /api/pro/saved           — saved searches
POST /api/pro/notes           — notas
POST /api/pro/collections     — coleções
POST /api/pro/alertas         — alertas (require_pro + email_verified)
POST /api/alertas/unsubscribe — public via token (RGPD)

POST /api/payments/checkout   — Stripe Checkout (BETA_MODE gated)
POST /api/payments/webhook    — Stripe webhook handler
POST /api/payments/cancel     — Stripe Subscription cancel

GET  /api/admin/dashboard     — admin briefing payload
GET  /api/admin/users         — paginated users
GET  /api/admin/crawler-status, /eta, /freshness — operacional
GET  /api/admin/logs          — per-service log viewer
GET  /api/admin/audit         — audit trail
POST /api/admin/acordaos/{id}/takedown — pedidos remoção
```

### Auth

- Sessões em DB (`sessoes` table)
- Cookie `session_token` HttpOnly + Secure + SameSite=lax + 30 days
- Single active session per user (`ON CONFLICT utilizador_id DO UPDATE`)
- Passwords: bcrypt
- Rate limits: 3 searches/day free (1 se unverified), unlimited Pro

---

## 9. Email — Resend integration

Domain `togga.pt` verificado (SPF + DKIM + DMARC propagados via dominios.pt → AWS SES Ireland).

### Emails que enviamos

1. **Welcome + verify** — no signup, contém botão "Verificar email"
2. **Password reset** — no /forgot-password, link expira 1h
3. **Email re-verification** — pedido manual via banner ou rate-limited
4. **Alertas digest** — diário às `digest_hora` do user (Pro), agregando matches de todos os alertas activos
5. **Unsubscribe link** em cada digest (RGPD requirement)

Provider: Resend free tier cobre até ~3k emails/mês (suficiente até
~3k Pro subscribers). Upgrade $20/mês quando necessário.

---

## 10. Compliance RGPD / PT

Documentação legal publicada em 2026-05-22:

- **Política de Privacidade** (`/privacidade`) — RGPD art. 13 informação
- **Termos e Condições** (`/termos`) — DL 24/2014 livre resolução, lei PT
- **Política de Cookies** (`/cookies`) — só essenciais, sem consent banner
- **Footer** com links visíveis
- **Checkbox obrigatório** no signup "Aceito termos + privacidade"

Sub-processors documentados (Hetzner DE, Stripe IE, Resend US com SCC).
Pedidos de remoção via mailto: `togga.law@gmail.com`.

Pendente para sair de beta:
- NIF + endereço fiscal (Pedro a definir estatuto)
- Revisão por advogado (recomendado, não bloqueante)

---

## 11. Operations — crons + monitoring

### Crons activos

| Cron | Schedule (UTC) | Purpose |
|---|---|---|
| `togga-overnight` | `0 0,5,10,15,20 * * *` | Backfill full grid, 4.5h timeout/slot, paralel=7 |
| `togga-daily-update` | `35 4 * * *` | Delta-crawl 12 spiders, tc_official incluído |
| `togga-alertas-digest` | `0 * * * *` | Hourly worker, dispara para users com matching digest_hora |
| `togga-tc-stubs-retry` | `0 6 * * 0` | Domingo 06:00 — retry 312 known-empty stubs |
| `togga-monthly-full-rescan` | `0 2 1 * *` | 1º dia mês 02:00 — re-walk completo |
| `togga-tc-descritores` | `0 3 * * 2` | Terça 03:00 — backfill descritores TC |
| `togga-multi-acordao-ratio-check` | `0 * * * *` | Hourly health: ratio rows/unique_proc por (tribunal,source) |
| `togga-coverage-health-check` | `5 * * * *` | Hourly: alerta se coverage cai >2pp ou >100 errors no log |
| `togga-rate-check` | `*/5 * * * *` | Healthcheck.io ping crawl rate vs median |
| `togga-rescan-watchdog` | `0 * * * *` | Detecta stuck spiders |
| `togga-tc-backfill-worker` | `*/5 * * * *` | Pass 2 TC oficial (descritores, sumários, votação) |
| `togga-universe-discover` | `0 1 * * 1` | Refresh universe sizes em tribunal_source_universe |
| `togga-mv-efficiency-refresh` | `*/5 * * * *` | REFRESH MV crawler stats |
| `togga-backup` | `0 4 * * *` | pg_dump nightly |
| `togga-certbot-renew` | `0 0 * * *` | SSL renewal |

### Healthchecks.io integration

Pings:
- Overnight slot success
- Daily-update success (com body summary)
- Coverage drop alert
- Multi-acordão ratio violation
- Alertas digest run
- Rate-check (median deviation)

### Admin dashboard /admin

- Health bar (5 indicators green/yellow/red)
- 3 KPIs (total users, % active 7d, Pro features count)
- Funnel signup→verify→1ª acção
- Users table enriquecida (last_login, n_alertas, n_notas, n_colecoes, n_searches_7d)
- Recent activity (10 last)

---

## 12. Modelo de negócio

### Posicionamento

> "Toda a jurisprudência PT, finalmente legível. Free para uso ocasional;
> Pro (€/mês) para quem trabalha com isto diariamente."

### Tiers

**Free**: paywall por rate limits + features. Hook conversion.
**Pro**: subscrição mensal ou anual.

Preço pendente decisão (alvo €9.90-12.90/mês, €99-129/ano).

### Custos operacionais

| Item | €/mês |
|---|---:|
| Hetzner CX42 | €17 |
| Domínio togga.pt | ~€2 |
| Stripe (% revenue) | 1.4% + €0.25/tx |
| Resend free tier | €0 (até 3k emails/mês) |
| Backups off-site (futuro) | €5 |
| **Total fixed** | **~€20** |

Margem brutal a partir de 5 Pro subscribers (~€50/mês recurring).

### Custos pré-launch (one-off)

| Item | € |
|---|---:|
| Registo fiscal (recibos verdes ou Lda) | €0 - €500 |
| Revisão advogado (recomendada) | €200 - €500 |
| **Total** | **€200 - €1000** |

---

## 13. Roadmap

### Já entregue (2025-05 → 2026-05)

- ✅ MVP: pesquisa, leitura, descritores, tribunais
- ✅ Crawler 12 spiders + 100% cobertura DGSI
- ✅ Multi-acordão por processo (PRD complete)
- ✅ Backfill efficiency: ETA, delta-only, FOCUS dinâmico, watchdog
- ✅ Coverage gap recovery (LIFO priority fix)
- ✅ Acórdão UX redesign (mobile-first, a11y, JSON-LD)
- ✅ Hardening: CSP, dependabot, healthchecks, security headers
- ✅ Email infra (Resend domain verified)
- ✅ Auth completo (signup, verify, password reset)
- ✅ Alertas Pro funcionais
- ✅ Compliance RGPD draft
- ✅ Admin dashboard v1

### Pendente bloqueante para sair de beta

- 🟡 Pricing decidido
- 🟡 Estatuto fiscal + NIF
- 🟡 Stripe production config
- 🟡 Banking IBAN no Stripe KYC
- 🟡 Revisão advogado (recomendada)
- 🟡 Marketing copy actualizada (/pro, /faqs)

### Fase 3 — Diferenciação (não feito)

- ❌ Resumos automáticos por IA (1 sem effort)
- ❌ Pesquisa semântica (embeddings) (2-3 sem)
- ❌ API pública B2B (1-2 sem)
- ❌ Comparação entre tribunais (3-4 sem)
- ❌ Tendências jurisprudenciais analytics (3-4 sem)
- ❌ Sugestão de jurisprudência relevante (4+ sem)

---

## 14. Métricas-chave actuais (snapshot 2026-05-23)

- **411.527 acórdãos** em DB
- **14 utilizadores** (12 verified + 2 não)
- **0 Pro subscribers** (beta)
- **0 MRR** (beta)
- **Coverage**: 99.1% TC, 100% DGSI
- **Daily-update**: ~50min wall (parallel=3), 0 erros, 0 watchdog
- **Overnight**: 32min/slot, 5 slots/dia, 0 erros pós-BIGINT fix
- **Alertas activos**: 0 (será > 0 após primeiro Pro)
- **Searches/dia**: <50 (beta)

---

## 15. Decisões arquitecturais a documentar para futuras revisões

### O que escolhemos e porquê

- **PostgreSQL** > MySQL: JSON nativo, partial indexes, generated columns (search_vector tsvector), full RGPD-grade transactions.
- **Meilisearch** > Elastic/Algolia: $0, portuguesa stemming OK, simple ops.
- **Resend** > SendGrid/Mailgun: developer-first API, EU SCC, free tier suficiente.
- **Stripe** > Mollie/Easypay: subscription primitives, Customer Portal, webhook reliability.
- **Hetzner** > AWS/GCP: 10x cheaper, EU jurisdiction, performance suficiente.
- **Next.js 16 + React 19** > Vue/Svelte: ecosystem, SSR, TypeScript-first.
- **Scrapy** > custom HTTP loop: middleware (cookies, retries, throttle), pipelines.
- **No analytics** (Plausible/GA): RGPD-friendly default, future opt-in via privacy policy update.

### O que evitámos

- **k8s** — overkill, single VPS suficiente
- **Microservices** — monolith é fine
- **GraphQL** — REST chega
- **Tracking cookies** — RGPD friction
- **Self-hosted email** — Resend resolve, sem deliverability nightmare
- **AWS Lambda / serverless** — VPS é mais barato e debug-able

---

## 16. Apêndice — Stack versions

| Component | Version |
|---|---|
| PostgreSQL | 16-alpine |
| Meilisearch | 1.6 |
| Redis | 7-alpine |
| Nginx | alpine |
| Python | 3.14 |
| FastAPI | 0.136+ |
| Scrapy | 2.15.x (pin <2.16) |
| Node.js | 22 |
| Next.js | 16.2.4 |
| React | 19.2.5 |
| TypeScript | 6.x |
| Tailwind CSS | 4.x |

---

## 17. Contactos e links

- **Site**: https://togga.pt
- **Operador**: Pedro Vasconcelos Leite
- **Email**: togga.law@gmail.com
- **Repo**: github.com/pedrovleite/togga (private)
- **Healthchecks**: https://healthchecks.io/...
- **Stripe dashboard**: configurar em dashboard.stripe.com
- **Resend dashboard**: resend.com (domain togga.pt verified)

---

**Documento mantido por Pedro + Claude (Anthropic).**
**Última actualização: 2026-05-23.**
