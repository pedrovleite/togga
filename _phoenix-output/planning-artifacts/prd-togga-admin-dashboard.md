# PRD — Admin Dashboard v1 (briefing, não monitoring)

> Pós party-mode 2026-05-22: convergência para **briefing page** focada
> em accionável (não vanity), 1 página, mobile-first. Scope ultra-tight
> para beta com 12 users.

**Versão:** 1.0
**Data:** 2026-05-22
**Autor:** Pedro (PO) + Claude
**Estado:** Draft
**Origem:** party-mode-admin-dashboard.md

---

## 1. Princípio

> "Product analytics com N=12 = vanity. Mas operacional + funnel +
> per-user state vale ouro." — consenso da equipa

Foco em **3 perguntas**:
1. O sistema está saudável agora?
2. Quem são os meus 12 users, em que estado, fazem o quê?
3. Há um drop-off no funnel signup→verify→1ª acção?

Tudo o resto = adiar até ter scale.

---

## 2. Scope

### Atacar agora

| Secção | Conteúdo | Source |
|---|---|---|
| **Health bar** | API ✅, DB conn, último overnight, último digest, watchdog kills 24h | pg_stat, crawl_run_stats, admin_audit_log |
| **3 KPIs** | Total users · % active 7d · Pro features count | utilizadores, sessoes, app.* |
| **Funnel signup** | Novos 7d · % verified · % com 1ª acção | utilizadores + app.* |
| **Users table** | last_login, verified, # alertas, # notas, # coleções, # searches 7d | LEFT JOIN aggregates |
| **Recent activity** | Últimas 10 acções relevantes | admin_audit_log + signups |

### Explicit non-goals

- Top queries / top acórdãos (insufficient data N=12)
- DAU/WAU/MAU charts (vanity em beta)
- MRR / churn / LTV (sem Pro paid em beta)
- 3rd-party analytics (Plausible/Umami) — adiar
- Time-series charts (sem volume para curva)
- Email open rate / bounce (precisa Resend webhook)
- Top descritores / áreas / relatores (precisa click tracking)

---

## 3. Requisitos Funcionais

### 3.1 Backend (FR-A)

- **FR-A1**: novo endpoint `GET /api/admin/dashboard` retorna single payload:
  ```json
  {
    "health": {
      "api": "ok",
      "db_connections": {"active": N, "max": M},
      "last_overnight_at": "...",
      "last_digest_at": "...",
      "watchdog_kills_24h": N
    },
    "kpis": {
      "total_users": N,
      "active_7d": N,
      "active_7d_pct": 0.X,
      "pro_features_total": N
    },
    "funnel": {
      "signups_7d": N,
      "signups_30d": N,
      "verified_pct": 0.X,
      "first_action_pct": 0.X
    },
    "users_enriched": [
      {
        "id": N, "email": "...", "nome": "...", "plano": "...",
        "email_verified": bool, "last_login_at": "...",
        "n_alertas": N, "n_notas": N, "n_colecoes": N, "n_searches_7d": N
      }
    ],
    "recent_activity": [
      {"at": "...", "kind": "signup|verify|alerta|...", "detail": "..."}
    ]
  }
  ```
- **FR-A2**: require_admin auth
- **FR-A3**: queries SQL aggregadas on-demand (sem cache); refresh on page load

### 3.2 Frontend (FR-B)

- **FR-B1**: refactor `/admin` (current page) para incluir as 5 secções
- **FR-B2**: Health bar — 5 indicadores green/yellow/red horizontal no topo
  - Green: tudo OK
  - Yellow: stale (e.g. overnight > 6h)
  - Red: down (e.g. db_connections >= max - 10)
- **FR-B3**: 3 KPIs cards (mobile: stack, desktop: row)
- **FR-B4**: Funnel mini bars/text "12 → 10 (83%) → 7 (58%)" visual
- **FR-B5**: Users table enriquecida — existing table + novas colunas
- **FR-B6**: Recent activity — lista 10 items
- **FR-B7**: Mobile-friendly — single column stack < lg

### 3.3 Privacy (FR-C)

- **FR-C1**: per-user stats (n_alertas, etc) só são contagens, não conteúdo
- **FR-C2**: zero tracking adicional fora do que já temos
- **FR-C3**: documentar na Política de Privacidade a finalidade "operações
  internas / suporte" para per-user counts (já coberto pela cláusula
  geral "interesse legítimo")

---

## 4. Decisões da party-mode (record)

- **Grace** queria minimal scope justificado (skip vanity)
- **Linus** confirmou queries SQL sub-second; sem materialized views
- **Quinn** insistiu em deltas onde aplicável; explicit non-goals
- **Sara** quer 1 página, mobile-first, briefing > dashboard
- **Marcus** quer health bar visible always
- **Jordan** abdicou de Plausible (adiar)
- **Priya** approved se per-user stats só agregados; documentar

---

## 5. Roadmap (single PR multi-commit)

| # | Commit | Files |
|---|---|---|
| 1 | PRD + party-mode doc | (já existe) |
| 2 | Backend `/admin/dashboard` endpoint | `api/routers/admin.py` + new models |
| 3 | Frontend health bar + KPIs | `frontend/app/admin/page.tsx` |
| 4 | Frontend funnel + users enriched + recent activity | same |

---

## 6. Critérios aceitação

- [ ] `/admin` carrega em < 1s
- [ ] Health bar mostra estado actual de 5 indicadores
- [ ] 3 KPIs visíveis no topo
- [ ] Funnel 7d e 30d com % verified e % 1st-action
- [ ] Users table tem 6 novas colunas
- [ ] Mobile (<640px): tudo single column stack
- [ ] Endpoint sub-second p/ N=12 users (escalar para N=100 sem mudanças)
