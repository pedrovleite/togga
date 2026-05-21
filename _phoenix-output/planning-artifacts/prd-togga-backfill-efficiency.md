# PRD — Togga Backfill Efficiency (Phase 2)

> Eliminar o desperdício estrutural que está a reduzir o ritmo real do
> backfill de **45k/dia (13 maio) para ~3.6k/dia (15 maio)**. Restaurar
> ≥ 25 000 novos/24h sustentados, fechar o gap do TC oficial e tornar
> visíveis as métricas que distinguem "trabalho útil" de "trabalho
> desperdiçado".

**Versão:** 1.0
**Data:** 2026-05-15
**Autor:** Pedro (Product Owner) — Phoenix workflow
**Estado:** ✅ COMPLETE (arquivado 2026-05-21)
**Origem:** auditoria de ritmo 2026-05-15. Ver `prd-togga-backfill-acceleration.md` (Phase 1) que entregou capacidade mas não eficiência sustentada.

> **Resolução**: Stories 1.0-5.5 todas merged (PRs #78-#99, 15-16/05).
> delta-only, FOCUS dinâmico, TC backfill 1999-2025, ETA admin,
> latência p95 publicação→DB, watchdog rescan, % útil per spider
> shippados. Sustained rate ≥25k/24h validado em prod.

---

## Índice

1. [Visão e Objectivos](#1-visão-e-objectivos)
2. [Diagnóstico — evidência](#2-diagnóstico--evidência)
3. [Personas](#3-personas)
4. [Requisitos Funcionais (FR)](#4-requisitos-funcionais-fr)
5. [Requisitos Não-Funcionais (NFR)](#5-requisitos-não-funcionais-nfr)
6. [Constraints (CON)](#6-constraints-con)
7. [User Stories](#7-user-stories)
8. [Fora de Âmbito](#8-fora-de-âmbito)
9. [Métricas de Sucesso](#9-métricas-de-sucesso)
10. [Riscos e Mitigações](#10-riscos-e-mitigações)
11. [Roadmap de Fases](#11-roadmap-de-fases)

---

## 1. Visão e Objectivos

### Visão
A capacidade existe (Phase 1 atingiu 45k/dia em 13 maio); o problema agora é **eficiência**. O crawler gasta a maior parte dos slots a re-scanear acórdãos já em DB. Phase 2 entrega:

- **Foco automático** nos tribunais que ainda têm coisa nova a apanhar.
- **Delta-only** para tribunais cuja cobertura está completa.
- **Backfill TC oficial** (gap 1999–2025) como one-shot dedicado.
- **Métrica útil/desperdiçado** visível para o operador.

### Objectivos

- **OBJ-1:** Ritmo sustentado ≥ **25 000 novos / 24h** em janela móvel de 3 dias, durante 4 semanas (hoje: ~3.6k/dia).
- **OBJ-2:** ≥ **80% dos items scraped resultam em INSERT ou UPDATE útil** (hoje: ~30%).
- **OBJ-3:** Fechar gap TC 1999–2025 via `tc_official` (estimativa: +4 000 a +7 000 acórdãos).
- **OBJ-4:** Cobertura overall ≥ **70%** em ≤ 2 semanas (hoje: 24.2%; a 25k/dia, ~7 dias para 80% mas damos buffer).
- **OBJ-5:** Operador vê em `/admin/crawler` o **ratio útil/total** e **ETA actual** sem ter que ler logs.

### Não-objectivos desta versão
- Mudar política de takedown ou retenção.
- Introduzir spiders novos (excepto reaproveitar `tc_official` em modo backfill).
- Migrar framework ou mudar Postgres performance tuning.
- Optimizar Meilisearch indexing throughput.

---

## 2. Diagnóstico — evidência

### Ritmo real (de `/var/log/togga/overnight-*.log`)

| Data / Run | Duração | Novos | Cumul DB |
|---|---|---|---|
| 11 maio overnight | 8h | **+9 397** | 37 808 |
| 12 maio 00:13 | 2h13 | +1 767 | 39 575 |
| 13 maio 06:02 | 8h | **+19 819** | 59 471 |
| 13 maio 15:58 | 5h | +11 230 | 70 758 |
| 13 maio 23:01 | 5h | +14 227 | 84 985 |
| 14 maio 05:01 | 5h | +4 442 | 89 427 |
| 14 maio 11:01 | 5h | +3 086 | 92 513 |
| 14 maio 17:01 | 5h | **+259** ⚠️ | 92 772 |
| 14 maio 23:01 | 5h | +1 584 | 94 356 |
| 15 maio 05:01 | 5h | +2 534 | 96 890 |
| 15 maio 11:01 | 5h | **+925** ⚠️ | 97 815 |
| 15 maio 14:09 | 2h10 | +125 | 97 940 |

**Tendência:** 13 maio total ≈ 45k/dia → 14 maio ≈ 9k → 15 maio (extrapolado) ≈ 3–4k. Queda de **92% em 48h**.

### Estado dos cursores (`crawl_cursor`)
```
STA  last_start=62381  full_pass=False  ← backfill activo
TRL  last_start=29404  full_pass=False  ← backfill activo
STJ  last_start=1      full_pass=False  ← re-scan inútil (rotação)
TC   last_start=1      full_pass=False
TCAN last_start=1      full_pass=False
TCAS last_start=1      full_pass=False
TCON last_start=1      full_pass=False
TRC  last_start=1      full_pass=False
TRE  last_start=1      full_pass=False
TRG  last_start=1      full_pass=False
TRP  last_start=1      full_pass=False
```

9 dos 11 tribunais estão a re-scanear desde o início do índice DGSI em cada run. `item_scraped_count: 991` por spider mas <30% resulta em INSERT novo.

### Gap TC (1999–2025)
- TC `source=dgsi`: 5 582 acórdãos, **1983 → 1998-10-05** (DGSI parou de receber TC em out/1998).
- TC `source=tc_official`: 70 acórdãos, **2026 only** (`year_min` default = `current_year` em `tc_official_spider.py:53-57`).
- **Gap não-ingerido: 1999 → 2025 ≈ 4 000 – 7 000 acórdãos**.

### Slots
- `overnight-crawl.sh`: 4 paralelos × 4 runs/dia = 16 slot-runs/dia.
- 2 spiders úteis (STA, TRL) → 16/11 ≈ ~1.5 slot-instances/dia cada.
- Restantes 14 slot-instances/dia gastos em re-scans inúteis.

---

## 3. Personas

### Pedro (Founder / Operator)
- Vê números no `/admin/crawler` e em logs.
- Precisa de saber **ETA real** e onde está o desperdício para tomar decisões.
- Dor actual: "sinto que está a aumentar pouquíssimo" — confirmada empiricamente.

### Linus (Developer)
- Implementa stories no crawler e cron.
- Risco principal: regressão em data freshness (novos publicados não serem apanhados <24h).

### Ana (Lawyer / End user)
- **Impacto indirecto.** Quando pesquisa "arrendamento", uma cobertura de 24% reduz drasticamente a probabilidade de encontrar o caso relevante.
- Não vê o backfill mas vê os resultados — total maior = mais valor.

---

## 4. Requisitos Funcionais (FR)

### A. Eficiência de slots

- **FR-A1 — Delta-only mode em tribunais com cobertura ≥ 95%.**
  Tribunais que atingem `coverage_pct ≥ 95` passam a operar em **modo delta**: o próximo run começa em `cursor = max(start_seen_in_db) - lookback_buffer`, onde `lookback_buffer` (default 500) cobre o caso raro de o DGSI re-publicar acórdãos abaixo do máximo já conhecido. O DGSI atribui IDs **crescentes** a publicações novas, portanto a lógica principal é "começar acima do max já visto"; o buffer negativo é uma rede de segurança, não a operação base. Algoritmo explícito:
  ```python
  if coverage_pct >= 95 and full_pass_completed:
      cursor_start = max(0, max_start_seen_in_db - LOOKBACK_BUFFER)
      mode = "delta"
  else:
      cursor_start = last_start  # backfill clássico
      mode = "backfill"
  ```
  `full_pass_completed` segue FR-A4 (DB-driven, não cursor=1).

- **FR-A2 — `FOCUS_TRIBUNAIS` default no cron overnight.**
  O cron passa por defeito `FOCUS_TRIBUNAIS="sta stj trl trp"` (os 4 com cobertura <25%) enquanto cobertura <70%. Quando algum desses passa de 80%, sai automaticamente da lista (calculado dinamicamente, override manual via env).

- **FR-A3 — `tc_official` em modo backfill one-shot.**
  Endpoint admin (`POST /admin/crawler/tc-backfill?year_min=1999&year_max=2025`) que dispara um run dedicado de `tc_official_spider` com janela completa. Idempotente (re-disparar não duplica). Não usa slots do overnight — corre como tarefa autónoma.

- **FR-A4 — Detectar `full_pass` por DB query autoritativa.**
  `full_pass = True` é definido quando `INSERT_NEW` numa run individual for 0 _e_ `last_start` é ≥ `max_known_universe_size` configurável por tribunal. Evita falsos positivos quando o spider termina por timeout antes de chegar ao fim do índice.

### B. Cron + scripts

- **FR-B1 — Eliminar duplicação entre `daily-update` e `overnight`.**
  `daily-update` cobre publicações novas (últimos 7 dias por tribunal). `overnight` foca exclusivamente em backfill histórico. Cada um tem responsabilidade clara, sem overlap.

- **FR-B2 — Watchdog detecta runs com `inserts_new / items_scraped < 0.10`** e marca o spider como "candidato a delta-only" para revisão manual via admin UI.

### C. Observabilidade

- **FR-C1 — Métrica "trabalho útil" no `/admin/crawler`.**
  Por spider e por dia: `inserts_new`, `updates_changed`, `updates_noop`, `% util = (inserts_new + updates_changed) / total_scraped`.

- **FR-C2 — ETA dinâmico em `/admin/crawler`.**
  Calculado em rolling 7-day window: `restantes / ritmo_3d`. Mostrado para 50/80/100% de cobertura.

- **FR-C3 — Alert healthchecks.io quando ritmo 24h < 50% do baseline 7d.**
  Avisa o operador via push antes do problema ficar crítico.

### D. Backfill TC oficial

- **FR-D1 — `tc_official_spider` aceita `year_min=1999 year_max=2025` por scrapy args** e completa o backfill em 1 run estimado ≤ 3h.

- **FR-D2 — Skip de URLs já em DB com `source=tc_official` ou `source=dgsi` que sejam o mesmo acórdão** (dedup por `processo`+`tribunal`+`data_sessao`). Evita re-fetch desperdício.

- **FR-D3 — Pass 2 descritores TC oficial** disparado automaticamente após o backfill completar.

---

## 5. Requisitos Não-Funcionais (NFR)

| ID | Requisito | Target |
|---|---|---|
| NFR-1 | Freshness novos publicados (DGSI → DB) | **< 24h** em 95% dos casos |
| NFR-2 | Requests/min/spider DGSI | **≤ 2** (já configurado, manter) |
| NFR-3 | Total requests DGSI / dia | **≤ 2× baseline actual** (não levantar bandeira de ban) |
| NFR-4 | CPU médio VPS | **< 70%** sustentado |
| NFR-5 | RAM | **< 12 GB** dos 16 GB |
| NFR-6 | Postgres write throughput | sem regressão (linhas de p95 lock-wait) |
| NFR-7 | Admin `/admin/crawler` TTFB | **< 2s** mesmo com novas métricas |
| NFR-8 | Tests do crawler | suite passa em < 120s (bump de 60s; acomoda fixtures novas de cursor states + golden insertions do delta-only) |

---

## 6. Constraints (CON)

- **CON-1:** DGSI respeita `robots.txt` — `DOWNLOAD_DELAY ≥ 1.0s` mantém-se obrigatório.
- **CON-2:** `tc_official`: `DOWNLOAD_DELAY = 1.5s`, `CONCURRENT_REQUESTS = 1` (não mexer).
- **CON-3:** VPS único; sem horizontal scaling possível nesta fase.
- **CON-4:** Cron topology actual (`overnight` 4×/dia + `daily-update` 06:30) mantém-se. Alterar **defaults dos crons existentes** (ex: variáveis env como `FOCUS_TRIBUNAIS`, separação de responsabilidades overnight vs daily-update) é OK; introduzir crons novos ou alterar a frequência das jobs existentes é opt-out (exige justificação dedicada).
- **CON-5:** Sem spiders novos para fontes não-DGSI/não-TC.
- **CON-6:** Sem migrations Postgres invasivas — adicionar colunas em `crawl_cursor`/`crawl_run_stats` é OK, refactor de `acordaos` não é.
- **CON-7:** PRD Phase 1 (`backfill-acceleration`) permanece como referência — Phase 2 **complementa**, não substitui.

---

## 7. User Stories

> Cada story é tratável como branch+PR independente, com AC explícitos
> para `Linus`. Lista alargada em `epics-and-stories-backfill-efficiency.md`.

### Epic 1 — Foco automático
- **US-1.1:** Como operador, quero que tribunais cobertura ≥ 95% deixem de consumir slots do overnight para que os 2 grandes (STA, TRL) corram com 4 slots cada.
- **US-1.2:** Como operador, quero `FOCUS_TRIBUNAIS` calculado dinamicamente baseado em cobertura, com override manual via env.
- **US-1.3:** Como operador, quero saber no `/admin/crawler` quais spiders estão em delta-only e quais em backfill.

### Epic 2 — TC oficial backfill
- **US-2.1:** Como operador, quero disparar via admin UI o backfill TC 1999–2025 sem ter que SSH para o servidor.
- **US-2.2:** Como dev, quero que o backfill seja idempotente (re-trigger não duplica nem perde estado).
- **US-2.3:** Como dev, quero pass 2 (descritores) automático após backfill completo.

### Epic 3 — Observabilidade
- **US-3.1:** Como operador, quero ver `% util / desperdiçado` por spider e por dia no admin.
- **US-3.2:** Como operador, quero ETA dinâmico para 50/80/100% de cobertura.
- **US-3.3:** Como operador, quero alerta healthchecks.io quando ritmo cai >50% do baseline.

### Epic 4 — Limpeza e segurança operacional
- **US-4.1:** Como dev, quero `daily-update` e `overnight` com responsabilidades disjuntas (deltas vs backfill).
- **US-4.2:** Como dev, quero `full_pass` detectado de forma autoritativa (DB-driven, não cursor=1).
- **US-4.3:** Como dev, quero watchdog que sinalize spiders em re-scan inútil.
- **US-4.4:** Como dev, quero **rollback rápido (< 1min) do modo delta-only** via feature flag `DELTA_ONLY_ENABLED=0` (sem redeploy) e script `disable-delta-only.sh` que repõe `cursor_start=last_start` mantendo o `max_start_seen_in_db` actualizado para retomar depois sem perder publicações deltas. Crítico para segurança da Fase 1.

---

## 8. Fora de Âmbito

- Spiders novos (e.g. para outros tribunais não-DGSI/não-TC).
- Mudar política de retenção de logs ou DB rotation.
- Implementar UI no `/admin/crawler` além das métricas listadas em FR-C.
- Refactor do `base_spider.py` excepto onde necessário para FR-A4.
- Testes de carga DGSI (assumimos `robots.txt` compliance suficiente).

---

## 9. Métricas de Sucesso

### KPIs principais

| Métrica | Baseline (2026-05-15) | Target pós-PRD |
|---|---|---|
| Ritmo médio novos/24h (3d rolling) | ~3 600 | **≥ 25 000** |
| % útil (`inserts_new + updates_changed` / `items_scraped`) | ~30% | **≥ 80%** |
| Cobertura overall | 24.2% | **≥ 80%** (4 semanas) |
| Cobertura TC real (1983–2026) | ~50% (estimado) | **≥ 95%** |
| Slots desperdiçados em re-scans (full_pass=True) | ~14/16 por dia | **≤ 2/16** |
| Latência publicação→DB (novos) | desconhecido (a medir) | **< 24h p95** |
| `/admin/crawler` mostra ratio útil | ❌ | ✅ |
| `/admin/crawler` mostra ETA dinâmico | ❌ | ✅ |
| Alerta healthchecks ritmo <50% | ❌ | ✅ |

### Cobertura — curva de ramp-up

Os 25k/dia não se atingem dia 1; há ramp-up à medida que Fase 1 entrega delta-only e Fase 2 entrega TC backfill. Tolerância documentada:

| Semana | Cobertura overall | Acordãos em DB (aproximação) |
|---|---|---|
| Sem 0 (hoje, 2026-05-15) | 24.2% | ~97 940 |
| Sem 1 (2026-05-22) | **≥ 35%** | ~141 000 |
| Sem 2 (2026-05-29) | **≥ 50%** | ~202 000 |
| Sem 3 (2026-06-05) | **≥ 70%** | ~283 000 |
| Sem 4 (2026-06-12) | **≥ 80%** | ~323 000 |

Se a curva atrasar > 5pp em qualquer marco, é gatilho para retrospetiva (não para abandonar o PRD).

---

## 10. Riscos e Mitigações

| Risco | Prob | Impacto | Mitigação |
|---|---|---|---|
| Delta-only pode perder publicações antigas re-publicadas pelo DGSI (rare) | Baixa | Médio | Watchdog mensal: 1× por mês, todos os spiders fazem full re-scan e qualquer descoberta nova é flag. |
| `FOCUS_TRIBUNAIS` dinâmico introduz bug que para um tribunal | Média | Alto | Tests unitários no script bash + override manual via env documentado. |
| TC oficial backfill batota o site (~5h sustained) | Baixa | Médio | `DOWNLOAD_DELAY=1.5s` é conservador; site público de tribunal sem rate-limit conhecido. |
| Postgres p95 lock-wait sobe com métricas novas | Baixa | Médio | Métricas calculadas com views materialized refreshed a cada 5min, não em query path. |
| Operator override de `FOCUS_TRIBUNAIS` esquecido pós-emergência | Média | Baixo | Admin UI mostra override activo em banner amarelo. |
| Watchdog spider-em-rescan dispara false positives no 1º dia | Alta | Baixo | Janela de avaliação ≥ 3 runs antes de flag. |

---

## 11. Roadmap de Fases

### Fase 0 — Quick win (2 horas)
- One-off manual: `FOCUS_TRIBUNAIS="sta trl"` no cron + disparar `tc_official year_min=1999`.
- Não-código. Não bloqueia o PRD. Pedro autoriza, eu corro.

### Fase 1 — Foco automático + ETA visível (4–6 dias)
- US-1.1, US-1.2, US-1.3, US-4.2, **US-3.2 (ETA dinâmico)**.
- Output: cron decide automaticamente; admin UI mostra estado por spider **e ETA actualizado para 50/80/100%**.
- *Rationale:* operador precisa de ver o impacto das mudanças logo em Fase 1; sem ETA visível, ganhos parecem invisíveis.

### Fase 2 — Backfill TC oficial (1–2 dias)
- US-2.1, US-2.2, US-2.3.
- Output: gap 1999–2025 fechado em 1 run.

### Fase 3 — Observabilidade complementar (2–3 dias)
- US-3.1 (útil%), US-3.3 (alerta healthchecks).
- Output: `/admin/crawler` com útil% por spider e alertas push.

### Fase 4 — Limpeza estrutural (2 dias)
- US-4.1, US-4.3.
- Output: cron com responsabilidades disjuntas, watchdog detecta re-scan inútil.

**Total:** 2 a 3 semanas dev + 4 semanas de operação validada (para fechar OBJ-1 sustained 25k/dia).
