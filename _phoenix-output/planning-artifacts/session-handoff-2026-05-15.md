# Session Handoff — 2026-05-15

> Estado final da sessão para retomar em sessão futura sem perder
> contexto. Lê este ficheiro primeiro.

**Última actualização:** 2026-05-15
**Operador:** Pedro
**Branch main:** `43191e6` (PR #51 — Fase 4 do PRD backfill)

---

## Onde estamos

Saímos de uma sessão de hardening completo do Togga, dirigida por **2 PRDs**:

1. **`prd-togga-hardening.md`** — corrige bugs e gaps da auditoria 2026-05-14.
2. **`prd-togga-backfill-acceleration.md`** — acelera o backfill DGSI + integra TC oficial.

Ambos vivem em `_phoenix-output/planning-artifacts/`.

### Status dos 2 PRDs

| PRD | Fase | Estado | PR(s) |
|---|---|---|---|
| **#1 Hardening** | Fase 1 — TCAN truncation + SAVEPOINT | ✅ Done | #43, #44, #45, #46 |
| | Fase 2 — CI + testes API + /pro/saved | ⏳ **Pendente** | — |
| | Fase 3 — TC oficial spider | ✅ Done | #47 |
| | Fase 4 — Hardening (CSP, SameSite, eslint) | ⏳ **Pendente** | — |
| **#2 Backfill** | Fase 1 — cache 30d + concurrency 2/4 | ✅ Done | #48 |
| | Fase 2 — two-phase crawl + cursor preserva fim | ✅ Done | #49 |
| | Fase 3 — tc_official no overnight + cron descritores | ✅ Done | #50 |
| | Fase 4 — crawl_run_stats + UI Novos/Inúteis | ✅ Done | #51 |

---

## ⏳ Pendente — Ordem de prioridade

### 1. **Primeiro a fazer ao retomar**: validar 1ª run nocturna

Antes de mais nada, confirmar que as 4 fases do PRD #2 funcionam end-to-end.

```bash
# Stats da última run de cada spider
ssh togga "docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c \"
  SELECT tribunal, spider, started_at::timestamp(0), inserts_new,
         updates_changed, updates_noop, finish_reason
  FROM crawl_run_stats
  ORDER BY started_at DESC LIMIT 15;
\""
```

**Sinais de sucesso:**
- TC, TCON, TRG (cobertura alta) → `inserts_new` baixo, `updates_noop` baixo (Phase delta funcionou)
- STA, STJ, TRP, TRL → `inserts_new` em milhares (Phase continue + cursor preservado)
- Sinal de problema: TC/TCON com `updates_noop` em milhares = Fase 2 não funcionou

```bash
# Cache hit rate (verificar 304s do RFC2616)
ssh togga 'grep -E "response_status_count/304" /var/log/togga/overnight-$(date +%F).log | head -10'

# Cobertura overall
ssh togga "docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c 'SELECT COUNT(*) FROM acordaos;'"
```

Baseline: 97 749 em 2026-05-15.
Target: > 130 000 numa semana (ritmo deve ser ~5k/dia).

UI: `/admin/crawler` mostra colunas "Novos" e "Inúteis" — abrir e olhar.

---

### 2. PRD #1 Fase 2 — Rede de segurança (2-3 dias)

Pode arrancar quando o backfill estabilizar.

| US | O quê | Esforço |
|---|---|---|
| **US-5.1** | CI/CD GitHub Actions (`.github/workflows/ci.yml`) — `pytest` (crawler + api), `npm run build`, `tsc --noEmit` | ~1h |
| **US-5.2** | Smoke tests routers críticos da API (auth, admin, payments, search) | contínuo |
| **US-4.1** | `/pro/saved` ligar router à tabela `app.pesquisas_guardadas` que já existe no schema | ~2h |

PRD: `_phoenix-output/planning-artifacts/prd-togga-hardening.md` §6 Tema 4, 5.

---

### 3. PRD #1 Fase 4 — Hardening de segurança (2-3 dias)

| US | O quê | Esforço |
|---|---|---|
| **US-6.1** | CSP com nonce (remover `unsafe-eval` do `nginx/nginx.conf`) | 2-4h |
| **US-6.2** | `SameSite=Strict` ou double-submit CSRF token nos endpoints de mutação | 2-4h |
| **US-6.3** | `useCallback` em `frontend/app/admin/page.tsx:100,105` (remover `eslint-disable`) | 30min |

PRD: `_phoenix-output/planning-artifacts/prd-togga-hardening.md` §6 Tema 6.

---

### 4. Itens menores / decisões adiadas

- **US-2.3 do PRD backfill** — early-stop em página 100% BD. Adiado por baixo ganho marginal após Fases 1-4.
- **Backfill histórico TC oficial** (1983-2024, ~30-50k acórdãos) — só corre ano corrente no overnight. Quando quisermos: `ssh togga 'docker compose ... run crawler scrapy crawl tc_official -a year_min=1983 -a year_max=2023'` (~30h dedicado).
- **Compressão de logs >7 dias** (auditoria #14) — nice-to-have.
- **LAUNCH.md** (Stripe, Resend, RGPD) — fora de âmbito explícito.

---

## 🟢 Estado de produção (snapshot 2026-05-15 09h22)

| Item | Valor |
|---|---|
| Git HEAD prod | `43191e6` (Fase 4) |
| Acórdãos em BD | 97 749 (todos `dgsi` excepto 3 `tc_official` de smoke) |
| Cobertura overall | 24.2% |
| Containers | api/frontend/nginx recentes + healthy, db/meili/redis stable |
| Smoke | `https://togga.pt → HTTP 200` |
| Crons togga | overnight (aggressive 4×/dia × 5h), daily-update, backup, certbot, **tc-descritores (novo: sábado 04h)** |
| `MAX_PARALLEL` | 4 |
| `CONCURRENT_REQUESTS` | 2 |
| `HTTPCACHE_EXPIRATION_SECS` | 2 592 000 (30 dias) |
| `HTTPCACHE_POLICY` | RFC2616 |
| Cursor mode | two-phase + auto delta-only após full_pass |
| Migration mais recente | `010_crawl_run_stats.sql` |

---

## Como retomar (cheat sheet)

```bash
# 1. Onde estamos?
cat _phoenix-output/planning-artifacts/session-handoff-2026-05-15.md

# 2. Estado actual do main vs prod
git log --oneline -5
ssh togga "cd /opt/togga && git log --oneline -1"

# 3. Crawl health
ssh togga "docker compose -f /opt/togga/docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
  'SELECT tribunal, COUNT(*) as db FROM acordaos GROUP BY tribunal ORDER BY tribunal;'"

# 4. Stats da última run
ssh togga "docker compose -f /opt/togga/docker-compose.prod.yml exec -T db psql -U postgres -d togga -c \
  'SELECT * FROM crawl_run_stats ORDER BY started_at DESC LIMIT 11;'"

# 5. Log do último overnight
ssh togga 'tail -50 /var/log/togga/overnight-$(date +%F).log'
```

---

## Notas importantes

- **Sprint aggressive até 2026-05-20**: cron corre 4×/dia × 5h (modo aggressive). A partir de 21 de Maio, considerar voltar a modo nocturno (1×/dia × 8h) se cobertura já ≥ 80%.
- **TC oficial backfill histórico** ainda não foi feito — só temos os 3 acórdãos do smoke + o que o overnight apanha (ano corrente). Decisão de produto pendente sobre quando atacar 1983-2023.
- **Pedro prefere ritmo agressivo** ("temos de aumentar o pace"). Default a quick wins primeiro, rollback automático se DGSI bloquear.
- **Operacional crítico**: o `deploy.sh` aplica migrations idempotentemente mas **falha silenciosamente** se uma migration der erro (`|| true` no pipe). Sempre validar `\d <tabela>` ou contagens após deploy.
