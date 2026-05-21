# PRD — Togga Coverage Gap Recovery

> Fechar gap estrutural de **~270 000 acórdãos faltantes** em 8 tribunais
> DGSI cuja cobertura está entre **9.7% e 62%** apesar do cursor ter
> chegado ao fim do índice e `full_pass` marcado. Diagnosticar e remover
> a causa-raiz que faz o cursor avançar sem crawlar (smoking gun: jump
> de **71 283 posições em 1h** em STA 2026-05-10), criar mecanismo
> permanente de auditoria e re-discovery, e drenar o gap em 8-10 semanas
> sem violar robots.txt nem disrupt o SLA de daily-update.

**Versão:** 1.0
**Data:** 2026-05-16
**Autor:** Pedro (Product Owner) — Phoenix workflow
**Estado:** ✅ COMPLETE — goal atingido via alternate path (arquivado 2026-05-21)
**Origem:** auditoria 2026-05-16 disparada por observação user-facing de
ritmo plano (0 inserts em 6h apesar de overnight 12:00 ter corrido).

> **Resolução**: Goal "coverage ≥90%" atingido (DGSI 100% em 11/11
> tribunais). Path real foi diferente do desenhado:
>
> - ✅ Fase 1 (cursor debug PR #111, hard limit #113)
> - ✅ Fase 2 (LIFO priority fix #114 — ROOT CAUSE = Scrapy LIFO inversion,
>   diferente das hipóteses H1-H6 do PRD)
> - 🚫 Fase 3-6 (re-discovery automation, range-aware, drenagem cron)
>   **NÃO shippadas** — recovery aconteceu via path alternativo
>   (`audit_coverage` scripts PR #129/#135 + cross-tribunal recovery
>   incorporada no PRD multi-acordao). Operator-triggered audits provaram
>   suficientes.
>
> **Follow-up minimal**: ver `scripts/coverage-health-check.sh` para
> alerta horário de coverage drift (substitui FR-B2/B3 com solução leve).
Ver `prd-togga-backfill-efficiency.md` (Phase 2 — eliminação de noop) e
`prd-togga-backfill-acceleration.md` (Phase 1 — capacidade) como
referência histórica. Esta PRD ataca um gap **estrutural** que sobrevive
às duas anteriores: items que nunca chegaram a entrar no pipeline.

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
12. [Apêndice A — Distribuição por década](#apêndice-a--distribuição-actual-por-década-party-mode-ni-2)

---

## 1. Visão e Objectivos

### Visão

Os PRDs anteriores entregaram **capacidade** (Phase 1: 45k/dia) e
**eficiência** (Phase 2: noop < 20%) — mas a cobertura real continua
plana porque uma parte estrutural dos acórdãos publicados nunca chegou
sequer a ser scraped. O cursor reporta full_pass mas o `db_count` é
9-62% do `universe_size` *real* (confirmado por probe directo a DGSI).
Esta Phase entrega:

- **Diagnóstico definitivo** do cursor jump (smoking gun não
  resolvido, hipóteses H1-H6 abertas — ver §2.4).
- **Auditoria contínua** que detecta divergência cursor ↔ db_count e
  sinaliza no admin (não só no monthly-rescan).
- **Re-discovery automático** quando coverage < threshold por tribunal,
  sem esperar pelo dia 1 do mês.
- **Telemetria yield_ratio** (items extraídos do grid vs items que
  reached pipeline) — métrica que hoje **não existe** e teria
  detectado o bug há semanas.
- **Drenagem do gap acumulado**: 270k acórdãos missing → < 10% deficit
  por tribunal em 8-10 semanas.

### Objectivos

- **OBJ-1:** Coverage por tribunal ≥ **90%** para STA, STJ, TRL, TRP,
  TCAS, TCAN, TRE, TRC (hoje: 9.7-62%). Janela: **8-10 semanas**
  (revisto post-party-mode BL-1; assumindo yield ratio 50% durante
  drenagem e 2 slots/semana × 3 paralelos).
- **OBJ-2:** Identificar e fixar a causa-raiz do cursor jump.
  Critério: zero cursor advances > 1000 positions per persist em 14d
  consecutivos pós-fix.
- **OBJ-3:** Detector de divergência activo. Critério: alerta
  healthchecks.io dispara em ≤ 30 min após `coverage < 80% AND full_pass=TRUE`
  para qualquer tribunal.
- **OBJ-4:** `yield_ratio` (grid_hrefs_extracted / items_reached_pipeline)
  registado por run em `crawl_run_stats`. Threshold de alerta < 50%.
- **OBJ-5:** Backfill drain mechanism *automático* — sem operador ter
  que correr `monthly-full-rescan` à mão.
- **OBJ-6:** Sem regressão no SLA daily-update (novos publicados em
  DGSI durante o dia entram em DB ≤ 24h, p95).
- **OBJ-7:** Re-discovery range-aware (FR-G) reduz tempo de re-crawl
  em **≥ 50%** vs full sweep, identificando target ranges com gap real
  (years 2000s-2010s no caso de STA/STJ). Critério: `pages_visited` em
  jobs com `start_min/start_max` definidos < 50% do equivalente full
  sweep (start_min=NULL).

### Não-objectivos desta versão

- Suportar fontes não-DGSI (TC oficial mantém-se via PRD anterior).
- Reescrever `base_spider.py` do zero — só patches cirúrgicos.
- Otimizar Meilisearch ou Postgres query performance.
- Mudar a definição de "acordao único" (`UNIQUE(tribunal, processo)`).
- Implementar dedup transversal entre tribunais (mesmo processo em STJ
  e STA é tratado como 2 entradas — design existente).

---

## 2. Diagnóstico — evidência

### 2.1 Estado actual (2026-05-16 13:55 UTC)

| Tribunal | DB | Universe | Coverage | Cursor | Δ universe-cursor | Inserts 14d | Noop 14d | Inserts/Run avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| STA  | 8 722  | 89 700 | **9.7%**  | 89 710 | +10 | 200   | 2 260 | 29  |
| STJ  | 10 764 | 73 000 | **14.7%** | 73 050 | +50 | 652   | 2 685 | 93  |
| TRL  | 12 270 | 60 263 | **20.4%** | 60 315 | +52 | 225   | 2 795 | 32  |
| TRP  | 11 520 | 63 500 | **18.1%** | 63 502 | +2  | 575   | 2 007 | 82  |
| TCAS | 9 372  | 30 281 | **31.0%** | 30 281 | 0   | 187   | 2 521 | 27  |
| TCAN | 9 041  | 20 412 | **44.3%** | 20 412 | 0   | 39    | 2 645 | 6   |
| TRE  | 8 397  | 17 885 | **46.9%** | 17 947 | +62 | 104   | 2 828 | 15  |
| TRC  | 10 194 | 16 446 | **62.0%** | 16 450 | +4  | 0     | 2 190 | 0   |
| TRG  | 12 712 | 15 439 | 82.3% | 1 (delta) | n/a | 0 | 2 256 | 0 |
| TC (dgsi) | 5 582 | 6 107 | 91.4% | 6 107 | 0 | 13 | 1 728 | 1 |
| TCON | 1 209  | 1 235  | 97.9% | 1 (delta) | n/a | 0 | 2 170 | 0 |

**Gap absoluto cumulativo**: **~270 000 acórdãos** entre o universe
estimado e o db_count para os 8 tribunais com coverage < 90%.

### 2.2 Universe é REAL (não inflacionado)

Probe directo a DGSI confirma que o universe não é overestimation:

```
STA Start=1     → 100 unique OpenDocument hrefs (93 processos únicos)
STA Start=101   → 100 hrefs distintos, ZERO overlap com Start=1
STA Start=10001 → 100 hrefs distintos, zero overlap
```

Para STA: `universe / 100 per page = 897 grid pages × ~100 acordaos =
89 700 acordaos únicos`. **Coincide exactamente com o universe estimate.**
A hipótese inicial de "DGSI inflaciona via duplicados" está **falsa**.

### 2.3 Pipeline NÃO está a perder items

Forensic dos overnight logs últimos 7 dias:

| Spider | Requests | 200 | 4xx | 5xx | Retries | Pipeline failures |
|---|---:|---:|---:|---:|---:|---:|
| STA  | 7 559  | 7 548  | 10 | 0 | 1   | **0** |
| STJ  | 17 978 | 17 969 | 8  | 0 | 0   | **0** |
| TRL  | 16 956 | 16 632 | 12 | 0 | 312 | **0** |
| TRP  | 19 160 | 18 824 | 12 | 0 | 324 | **0** |
| TCAS | 9 330  | 9 317  | 9  | 0 | 4   | **0** |
| TC   | 30 656 | 30 638 | 8  | 0 | 10  | 16 (deadlocks já resolvidos PR #100) |
| TCAN | 17 120 | 17 099 | 9  | 0 | 12  | 88 (varchar overflow — bug separado) |

**Total pipeline failures 7d: 110. Gap de coverage: 270 000.** Três
ordens de grandeza de diferença. **O gap não vem do pipeline.**

### 2.4 Smoking gun: cursor avança sem crawlar

`/var/log/togga/overnight-2026-05-10.log:`

```
22:07:00  STA cursor persisted (last_start=8 336)
22:07:24  STA cursor persisted (last_start=8 831)   ← +495 em 24s (5 pages, normal)
23:07:07  STA cursor persisted (last_start=80 114)  ← +71 283 em ~1h !!!
23:07:31  STA cursor persisted (last_start=80 609)  ← +495, ritmo normal
```

**71 283 posições em 1h são fisicamente impossíveis** com `DOWNLOAD_DELAY=2s
+ CONCURRENT_REQUESTS=1` (cap ~1 800 req/h).

#### Hipóteses (a validar na Phase 1 deste PRD)

- **H1** — `max(_max_start_seen, prev_last_start)` em
  `base_spider.py:268` capta valor absurdo via overlap entre spider
  runs concurrent. *Plausibilidade: alta. Custo de validação: baixo
  (adicionar log do "best_start picked" + auditar parallels).*

- **H2** — Lotus Notes index page inclui link "ultima página" ou
  "Start enorme" que o regex de `_maybe_next_page:496` apanha como
  next. *Plausibilidade: alta. Custo: probe DGSI manualmente.*

- **H3** — `_max_start_seen` corrompido por `meta` injection (alguma
  response transporta Start gigante). *Plausibilidade: média. Custo:
  audit completo de propagação de meta.*

- **H4** — Phase delta termina em Start enorme por cap pages mal
  calculado. *Plausibilidade: baixa, mas overnight tem `two_phase=false`,
  por isso só afecta daily-update.*

- **H5** — **HTTPCACHE serving stale response com Start poisoned**
  (adicionada party-mode MA-1). PR antigo (PRD Phase 1) activou
  `HTTPCACHE_ENABLED + RFC2616 30d`. Se uma response cached tem um
  next link com Start enorme (de uma rendition antiga do DGSI HTML, ou
  cache corrompido), o spider apanha esse Start sem ir ao server. *
  Plausibilidade: alta. Custo de validação: trivial (limpar cache prod
  e verificar se o jump repete num run novo).* **DEVE ser a primeira
  hipótese testada.**

- **H6** — **Mesma instância spider em 2 slots overnight simultâneos**
  (adicionada party-mode MA-1). H1 fala de "concurrent spider
  instances" mas H6 é o caso específico: cron `0 0,6,12,18` com
  duração `5h` significa que slot 00:00 (acaba 05:00) e slot 06:00 não
  se sobrepõem; mas se um spider entra em CLOSESPIDER_TIMEOUT exactly
  às 05:00 e o slot 06:00 começa, há 1h gap. Se um shutdown demorar
  >1h ou se watchdog atrasar, pode haver 2 instâncias STA writing
  `crawl_cursor` em race. *Plausibilidade: alta dado o histórico de
  watchdog kills.* Mitigação: advisory lock por tribunal antes de UPDATE.

### 2.5 Yield rate degradado

| Spider | Requests/14d | Inserts_new/14d | Yield ratio |
|---|---:|---:|---:|
| STJ  | 17 978 | 652 | **3.6%** |
| TRC  | 32 222 | 0   | **0%**   |
| TRL  | 16 956 | 225 | **1.3%** |
| TC oficial | 30 656 | 1 813 | 5.9% (high noop, mas legitimo Pass 2) |
| TCON | n/a (delta mode) | 0 | normal (já 97.9%) |

**O spider scrapes mas não insere.** Hoje não temos métrica que
distinga "scraped+inserted" de "scraped+noop" *por run*, apenas
totais. Yield ratio é tracking faltante (FR-D).

### 2.6 Year distribution invertida

STJ por década (década → count):

| Década | n |
|---|---:|
| 1930s | 38 |
| 1940s | 36 |
| 1950s | 47 |
| 1960s | 580 |
| 1970s | **2 805** |
| 1980s | **2 643** |
| 1990s | 909 |
| 2000s | **576** |
| 2010s | 573 |
| 2020s | 2 556 |

Anos modernos deveriam ter MAIS conteúdo (mais casos, melhor
digitalização). 2000s e 2010s estão **sub-representados em 5×** vs
1970s/1980s. Sugere que o índice das décadas modernas (provavelmente
no meio do range Start) **nunca foi fully crawled** — consistente com o
cursor jump teleporting past those positions.

STA por década:

| Década | n |
|---|---:|
| 1950s | 2 091 |
| 1960s | 1 928 |
| 1970s | 179  |
| 1980s | 432  |
| 1990s | 662  |
| 2000s | 442  |
| 2010s | 1 211 |
| 2020s | 1 777 |

Mesmo padrão — 1970-2000 esparso.

### 2.7 `monthly-full-rescan` é insuficiente

Story 4.5 implementou um re-rescan completo no dia 1 de cada mês. Em
prática:

- Próxima execução: 2026-06-01 (16 dias da gap discovery).
- Não tem retry automático se um spider falhar.
- Não respeita per-tribunal: ou corre tudo ou nada.
- Não tem mecanismo de "reset cursor selectivo" — corre delta+continue
  with `start_from=1` mas o cursor sanity check do bug original ainda
  está lá.

### 2.8 Files relevantes

- `crawler/togga_crawler/spiders/base_spider.py:268` (no-regress max
  rule), `:450, :522` (reached_end paths)
- `crawler/parsers/index_parser.py:28` (XPath — 100 links/page
  confirmed)
- `crawler/togga_crawler/full_pass_logic.py:39-41` (reached_end_hint
  trust override de coverage)
- `crawler/togga_crawler/delta_mode_logic.py:45-51` (95% threshold
  gate)
- `crawler/scripts/discover_universe.py:232` (universe estimation,
  monotonic)
- `scripts/overnight-crawl.sh:159` (`two_phase=false`)
- `scripts/monthly-full-rescan.sh` (Story 4.5)

---

## 3. Personas

### 3.1 Pedro — Product Owner / operador

Quer ver no admin/crawler **uma cobertura realista por tribunal** e
**confiar que `full_pass=TRUE` significa "real 95%+"**, não "cursor
chegou ao fim e está partido". Hoje tem que correlacionar 3 colunas
mentalmente para descobrir um spider stuck.

### 3.2 Linus — Dev maintainer do crawler

Quer **telemetria por run** que permita ver em 30 segundos: "spider X
extraiu Y hrefs do grid, yielded Z requests, pipeline got W items,
ratio ?". Hoje tem que ler logs raw e correlacionar com DB.

### 3.3 Sara — Cliente final (jurista)

Quer **encontrar acórdãos de 2010-2020 do STJ** (área onde temos
gap de 95%). Hoje pode pesquisar mas resultados são pobres porque
falta a maioria do conteúdo dessa década. Não vê o gap directamente
mas sente a falta indirectamente.

### 3.4 Forense — Anita (analyst auditor)

Quer um relatório semanal de **discrepâncias coverage por tribunal**
e **anomalias no histórico de cursor** (jumps suspeitos). Hoje não
existe esse relatório.

---

## 4. Requisitos Funcionais (FR)

### FR-A: Diagnosticar e fixar a causa-raiz do cursor jump

- **FR-A1** — Reproduzir o cursor jump em ambiente isolado. Spider
  com logging extra `(_max_start_seen, prev_last_start, picked_next_href,
  best_start_value)` em cada persist + cada `_maybe_next_page`. AC
  explícitos (validate MI-V1):
  - Log JSON estruturado escrito em
    `/var/log/togga/cursor-debug-{YYYY-MM-DD}.log`
  - **≥ 24h de cobertura** com runs reais de STA (mínimo 3 slots
    overnight)
  - Captura todos os eventos: persist, _maybe_next_page, response_url,
    cache_hit_y/n
  - Output parseable via `jq` (1 evento por linha NDJSON)
- **FR-A2** — Identificar qual das hipóteses H1-H6 é a causa real.
  Output: documento `_phoenix-output/incidents/cursor-jump-rca.md` com
  evidência e proposta de fix. **Ordem de validação obrigatória**:
  H5 (cache poisoning) primeiro — custo trivial. Se eliminada, então
  H6 (concurrent instances same tribunal). H1/H2/H3/H4 depois.
- **FR-A3** — Aplicar fix cirúrgico. Critérios:
  - Cursor advance > **`max_cursor_jump_per_persist`** (configurable
    per-tribunal em `crawl_cursor` — default 1000, party-mode MI-1)
    é **bloqueado** (excepção: phase reset to 1 após full_pass).
  - Migration adiciona coluna
    `crawl_cursor.max_cursor_jump_per_persist INT NOT NULL DEFAULT 1000`.
  - Se H1 ou H6 (concurrency): adicionar advisory lock por tribunal
    antes de UPDATE crawl_cursor (`SELECT pg_advisory_xact_lock(
    hashtext('crawl_cursor:' || tribunal))`).
  - Se H2 (Last page link): blacklist Start values em "next_links"
    que sejam > current_start + MAX_NEXT_JUMP (default 200, configurable
    em spider settings).
  - Se H5 (cache poisoning): flush HTTPCACHE prod + adicionar
    `HTTPCACHE_IGNORE_HTTP_CODES = [200]` para forms POST do grid (só
    cachear detail pages, não index pages).
- **FR-A4** — Adicionar regression test em `test_base_spider.py` que
  simula um response com link Start enorme e verifica que o cursor
  rejeita.

### FR-B: Detecção e alerta de divergência

- **FR-B1** — Migration: adicionar coluna
  `crawl_cursor.coverage_audit_at TIMESTAMP NULL` e
  `crawl_cursor.coverage_audit_status TEXT NULL` ("ok",
  "diverged", "recovering").
- **FR-B2** — Cron horário `togga-coverage-audit`: para cada tribunal,
  calcula `coverage = db_count / universe_size`. Se `coverage < 80%
  AND full_pass IS NOT NULL`, marca status="diverged". Se voltar a >
  80%, "ok". Ping healthchecks fail **só na transição** ok →
  diverged (party-mode MI-4) — não em cada tick. Cada transição
  envia payload com `{tribunal, coverage, transitioned_at}`.
- **FR-B3** — Endpoint `/admin/crawler-status` expõe `coverage_audit_status`
  por tribunal + última `coverage_audit_at`. Badge "⚠ diverged" na UI.
- **FR-B4** — Acção operador: botão "Trigger Re-discovery" na linha de
  cada tribunal divergente. POST a `/admin/crawler/{tribunal}/rediscover`
  enqueua run forçada (FR-C).

### FR-C: Re-discovery automático e selectivo

- **FR-C1** — Novo script `scripts/per-tribunal-rediscovery.sh` que
  corre 1 spider com `start_from=1 force_backfill=true two_phase=false
  CLOSESPIDER_TIMEOUT=21600` (6h cap). Permite progresso incremental:
  se cap timeout, persiste cursor para continuar próxima run.
- **FR-C2** — Cron `togga-rediscovery-auto` em **dois slots por
  semana** (Sat 22:00 + Sun 22:00 UTC, alinhado com Fase 5 do roadmap):
  scaneia `crawl_cursor` por `coverage_audit_status='diverged'`,
  enqueue até **3 tribunais mais divergentes** por slot para correr
  em paralelo (não sequencial — `MAX_PARALLEL=3` cap só para
  re-discovery). Cap 8h por tribunal = 24h spider-hours/slot ×
  2 slots/semana = 48h/semana. Job worker (FR-C4) respeita partial
  unique index (US-3.4) para evitar duplicação se um tribunal já tem
  job activo.
- **FR-C3** — Trigger manual via FR-B4 cria entry numa nova tabela
  `coverage_recovery_jobs` (similar à `tc_backfill_jobs`):
  `(id UUID, tribunal, queued_at, started_at, finished_at, status,
  pages_visited, items_yielded, items_inserted, error)`.
- **FR-C4** — Worker que processa `coverage_recovery_jobs` em status
  `queued` — gate vs overnight (não corre se overnight tem container
  desse tribunal activo).

### FR-D: Telemetria yield_ratio per run

**Revisto post-party-mode BL-2**: `requests_completed` é confounded
com HTTPCACHE hits. A métrica útil é `(inserts_new + updates_changed)
/ grid_hrefs_extracted` — captura "trabalho útil" sem distorção do
cache. Reduzir scope para 1 coluna nova; reaproveitar contadores já
existentes em `crawl_run_stats`.

- **FR-D1** — Migration: adicionar **uma única coluna** a `crawl_run_stats`:
  - `grid_hrefs_extracted INT NOT NULL DEFAULT 0`
- **FR-D2** — `parse_index_page` incrementa
  `spider.stats.set_value('togga/grid_hrefs_extracted', ...)` por cada
  href encontrado. `close_spider` lê do stats e persiste em
  `crawl_run_stats.grid_hrefs_extracted`.
- **FR-D3** — Yield ratio derivado em SQL na consulta do admin:
  `(inserts_new + updates_changed) / NULLIF(grid_hrefs_extracted, 0)`.
- **FR-D4** — `/admin/crawler-status` expõe `yield_ratio_7d` por
  tribunal (média ponderada por grid_hrefs ao longo dos 7d) e flag
  `low_yield` se < threshold dinâmico.
- **FR-D5** — Threshold **dinâmico** (não constante): alerta dispara
  quando `yield_ratio_7d < baseline_30d × 0.5` (regressão de 50% face
  ao baseline do tribunal). Pre-fix muitos tribunais têm yield ~3% —
  fixar constante a 30% só geraria spam. Apenas alerta na **transição**
  ok → low (FR-B3 pattern), não em cada tick do cron.

### FR-E: Drenagem do gap acumulado

- **FR-E1** — Plano calendarizado de re-discovery por prioridade —
  ver detalhe em **§11 Fase 5** (revisado post-party-mode BL-1).
  Ordem por gap absoluto: STA → STJ → TRP → TRL → TCAS → TCAN → TRE → TRC.
- **FR-E2** — Cada tribunal em re-discovery NÃO desliga overnight
  normal — overnight continua a apanhar novos via daily-update; o
  re-discovery corre em paralelo nos slots dedicados (Sat 22:00 +
  Sun 22:00).
- **FR-E3** — Output dashboard cumulativo: gráfico `coverage_pct` por
  tribunal × tempo, último 10 semanas, em `/admin/crawler/coverage-trend`.

### FR-G: Range-aware re-discovery (party-mode MA-3)

Re-crawl from Start=1 desperdiça 60-90% do tempo a re-fazer noop nas
posições onde já temos coverage. Year distribution invertida (STJ
2000s sub-representado vs 1970s) confirma que o gap está concentrado
em ranges específicos do índice DGSI.

- **FR-G1** — Adicionar a `coverage_recovery_jobs`:
  - `start_min INT NULL` — Start mínimo a crawlar (NULL = 1)
  - `start_max INT NULL` — Start máximo a crawlar (NULL = universe_size)
- **FR-G2** — Worker FR-C4 traduz `start_min/start_max` em parâmetros
  do spider (`-a start_from=N -a stop_at=M`). Adicionar
  `stop_at` ao base_spider (novo argumento).
- **FR-G3** — `coverage-recovery-auto` (FR-C2) usa **heurística por
  year-of-data_sessao** para identificar Start range com gap:
  1. Query: `(tribunal, year, count)` → identifica years com coverage
     < 50% do esperado (esperado: média dos 3 melhores years).
  2. Mapear year → Start range estimado via sample: pega 5 acordaos
     de cada year da BD, computa avg Start position (extraído de
     url_original ou via probe DGSI), interpola lower/upper bound.
  3. Enqueue job com `start_min/start_max` calculado.
- **FR-G4** — Operador pode override via `/admin/crawler/{tribunal}/rediscover`
  passando `start_min` e `start_max` no body.

### FR-F: Manutenção e prevenção

- **FR-F1** — Adicionar `full_pass_review_interval_days` (default 30).
  Cron `togga-full-pass-review` valida que cada tribunal com
  `full_pass=TRUE` está com coverage ≥ 90%. Se não, desmarca
  `full_pass` (`last_completed_full_pass_at=NULL`) e dispara
  re-discovery via FR-C.
- **FR-F2** — Reduzir delta-mode threshold de 95% → 90% **só após**
  todas as cobertura > 90%. Story bloqueada por FR-E.

---

## 5. Requisitos Não-Funcionais (NFR)

- **NFR-1 (Performance)**: Coverage audit cron (FR-B2) corre em ≤ 5s
  total (11 tribunais × 1 query simples).
- **NFR-2 (Reliability)**: Per-tribunal re-discovery (FR-C1) é
  idempotente. Pode ser interrompido e retomado via cursor advance.
  Filenames (`per-tribunal-rediscovery.sh`, `togga-rediscovery-auto`)
  mantêm forma sem hífen por convenção shell/cron — prose usa
  "re-discovery".
- **NFR-3 (Observability)**: Yield ratio (FR-D) disponível via query
  SQL agregada ≤ 500ms em `crawl_run_stats` (index existente em
  `(tribunal, started_at DESC)`); endpoint `/admin/crawler-status`
  responde em ≤ 1s com `yield_ratio_7d` incluído.
- **NFR-4 (Backwards compat)**: Coluna nova `coverage_audit_status`
  default NULL — endpoints existentes não quebram se ausente.
- **NFR-5 (Logging)**: Cursor jumps suspeitos (FR-A3 block) loggados
  em `crawl_run_stats.errors JSONB` com `(timestamp, from_start,
  to_start, picked_href)` para forense futura.
- **NFR-6 (Test coverage)**: Logic do cursor jump rejection (FR-A3)
  + coverage_audit decision (FR-B2) com unit tests dedicados (≥ 6
  cada).

---

## 6. Constraints (CON)

- **CON-1**: DGSI robots.txt — `DOWNLOAD_DELAY ≥ 1s` (já configurado
  2s no `base_spider`).
- **CON-2**: VPS — 4 vCPU, 8GB RAM. Re-discovery sequential (1
  spider de cada vez no slot dedicado) para não competir com overnight
  (4 paralelos weekday, 6 weekend per Intermediate A).
- **CON-3**: SLA daily-update — novos publicados em DGSI durante o
  dia entram em DB em ≤ 24h, p95. Re-discovery não pode bloquear
  daily-update.
- **CON-4**: Total re-crawl estimado — 270k acórdãos × 2s delay = 150h
  sequential **assuming yield ratio 100%**. Com yield ratio realista
  durante drenagem (estimado 30-50% nos primeiros runs até cache
  invalidar e items novos serem dominantes), capacidade efectiva é
  ~30-50 inserts/req. Recálculo (party-mode BL-1):

  | Tribunal | Gap | @100% yield | @50% yield | @30% yield |
  |---|---:|---:|---:|---:|
  | STA   | 81 k | 45h | 90h  | 150h |
  | STJ   | 62 k | 35h | 70h  | 115h |
  | TRL   | 48 k | 27h | 54h  | 90h  |
  | TRP   | 52 k | 29h | 58h  | 96h  |
  | TCAS  | 21 k | 12h | 23h  | 39h  |
  | TCAN  | 11 k | 6h  | 12h  | 21h  |
  | TRE   |  9 k | 5h  | 10h  | 17h  |
  | TRC   |  6 k | 4h  |  7h  | 12h  |
  | **Total** | **290 k** | **163h** | **324h** | **540h** |

  Cálculo de capacidade necessária: @ 50% yield para drenar 290k em
  6 semanas seria **9h crawl/dia médio** — impossível com 1 slot
  Sunday de 12h apenas (≈27 semanas). Plano realista (Fase 5) requer
  **2 slots/semana (Sat + Sun, 8h cada)** × **3 tribunais paralelos**
  dentro de cada slot = 48h spider-hours/semana. Em 8 semanas: 384h
  ≈ drena 290k @ 50% yield. Buffer de 2 semanas para 2ª passagem.
- **CON-5**: Frontend sem migration major — extensões a
  `/admin/crawler` mantêm API contract existente (adicionar campos
  opcionais).
- **CON-6**: Storage — yield_ratio fields em `crawl_run_stats` ≈ 12
  bytes × runs/dia (44 runs ≈ 530B/dia). Negligível.

---

## 7. User Stories

### Epic 1 — Diagnóstico e fix do cursor jump (FR-A)

- **US-1.1**: Como dev, quero correr STA em DEBUG mode com logging
  extra do `_max_start_seen` e `picked_next_href` para identificar
  source do jump. AC: log structured JSON gravado em
  `/var/log/togga/cursor-debug-{date}.log` por ≥ 24h de runs.
- **US-1.2**: Como dev, quero documento de RCA `cursor-jump-rca.md`
  com hipóteses validadas/eliminadas + decisão técnica. AC obrigatórios
  (party-mode MA-2):
  - **Reprodução documentada** do bug em ambiente staging ou prod, com
    spider/data/timestamp identificáveis. NÃO basta logging exhaustivo
    sem reprodução demonstrada.
  - Hipóteses H1-H6 cada uma marcada como `confirmed` /
    `eliminated` / `inconclusive` com evidência por trás.
  - Decisão técnica: qual hipótese ataca o fix de US-1.3, e qual o
    mecanismo (advisory lock / blacklist next link / cache invalidation /
    outro).
- **US-1.3**: Como dev, quero **bloquear cursor advance > 1000
  positions per persist** com warning log e abort, excepto após
  full_pass reset to 1.
- **US-1.4**: Como dev, quero **unit test regression** que simula
  next_links com Start enorme e verifica rejeição. **Test matrix
  obrigatório** (party-mode MI-2):
  1. Persist normal (advance 495) → permitido (last_start updated)
  2. Persist com advance 1001 → bloqueado, warning log, last_start
     mantém valor anterior, `crawl_run_stats.errors` JSONB
     incrementado com `{at, from, to, picked_href}`
  3. Full pass reset (advance NÃO positivo, set to 1) → permitido
  4. First-ever run (prev_last_start IS NULL) → permitido, sem check
  5. Custom `max_cursor_jump_per_persist=5000` num tribunal específico
     → advance 4500 permitido nesse tribunal mas 5500 bloqueado.

### Epic 2 — Detecção contínua (FR-B)

- **US-2.1**: Como operador, quero **cron horário** que calcula
  coverage e marca tribunais como "diverged" se < 80% com full_pass.
- **US-2.2**: Como operador, quero **badge ⚠ diverged** na linha do
  tribunal no `/admin/crawler` quando coverage_audit_status=diverged.
- **US-2.3**: Como operador, quero **ping healthchecks fail** quando
  qualquer tribunal entra em diverged (transição).
- **US-2.4**: Como operador, quero **botão "Trigger Re-discovery"**
  inline no admin que enqueue um job em `coverage_recovery_jobs`.

### Epic 3 — Re-discovery (FR-C, FR-E)

- **US-3.1**: Como dev, quero migration `coverage_recovery_jobs` com
  schema espelhando `tc_backfill_jobs` mas com `tribunal` em vez de
  year range.
- **US-3.2**: Como dev, quero **worker** `coverage-recovery-worker.sh`
  que processa jobs queued (a cada 10 min). Gate vs overnight active
  para o mesmo tribunal.
- **US-3.3**: Como operador, quero **cron Sun 22:00**
  `coverage-recovery-auto` que enqueue 2 tribunais mais divergentes
  por semana.
- **US-3.4**: Como operador, quero **rate-limit por tribunal**: máximo
  1 job em `running` por tribunal, evita corridas duplas. Implementação
  via partial unique index (party-mode MI-3):
  `CREATE UNIQUE INDEX uq_coverage_recovery_one_active_per_tribunal
  ON coverage_recovery_jobs (tribunal) WHERE status IN ('queued','running');`.
  Worker usa `FOR UPDATE SKIP LOCKED` no UPDATE…RETURNING para que
  jobs gated (overnight do mesmo tribunal activo) sejam saltados e o
  worker tente o próximo na queue em vez de bloquear.
- **US-3.5**: Como operador, quero **gráfico coverage_pct por tribunal
  × tempo** em `/admin/crawler/coverage-trend` para acompanhar drenagem.

### Epic 4 — Telemetria yield_ratio (FR-D, revisto BL-2)

- **US-4.1**: Como dev, quero migration que adiciona **só**
  `grid_hrefs_extracted INT` a `crawl_run_stats`.
- **US-4.2**: Como dev, quero **`parse_index_page`** incrementar
  `spider.stats.set_value('togga/grid_hrefs_extracted', ...)` por cada
  href; `close_spider` lê e persiste.
- **US-4.3**: Como operador, quero **coluna "Útil/Total 7d"** no admin
  table com `(inserts_new + updates_changed) / grid_hrefs_extracted`,
  color-coded (verde > baseline × 0.8, amarelo 0.5-0.8, vermelho < 0.5).
- **US-4.4**: Como operador, quero **baseline 30d** por tribunal
  computado em runtime na query do admin (não armazenado) — serve
  como referência dinâmica.
- **US-4.5**: Como operador, quero **alerta healthchecks fail** quando
  `yield_ratio_7d < baseline_30d × 0.5`, mas só **na transição** ok →
  low (não em cada tick).

### Epic 5 — Range-aware re-discovery (FR-G, party-mode MA-3)

- **US-5.1**: Como dev, quero migration que adiciona
  `start_min INT NULL, start_max INT NULL` a `coverage_recovery_jobs`.
- **US-5.2**: Como dev, quero `base_spider` aceitar argumento
  `stop_at=N` que termina o crawl quando cursor passar N.
- **US-5.3**: Como dev, quero **`coverage-recovery-auto`** computar
  Start range com gap via heurística year-of-data_sessao:
  1. Identifica years com coverage < 50% do top-3 do tribunal
  2. Sample 5 acordaos de cada year, computa avg Start
  3. Enqueue job com start_min/start_max derivado
- **US-5.4**: Como operador, quero poder **override start_min/start_max**
  no body do POST `/admin/crawler/{tribunal}/rediscover` para casos
  manuais (ex.: forensics descobre que falta exactly Start 30000-50000).
- **US-5.5**: Como operador, quero o **trend chart** (US-3.5) mostrar
  cobertura por year-of-data_sessao (heatmap), não só agregado por
  tribunal.

### Epic 6 — Prevenção (FR-F)

- **US-6.1**: Como dev, quero cron `togga-full-pass-review` mensal
  que valida full_pass tribunais ainda em coverage ≥ 90%, e desmarca
  + enqueue re-discovery se não.

---

## 8. Fora de Âmbito

- Reescrita do `base_spider.py` para arquitectura streaming/event-based.
- Migração de Scrapy para `httpx + asyncio` puro.
- Crawler de fontes externas (gov.pt, dre.pt, etc.).
- Dedup transversal entre tribunais (mesmo processo em STJ + STA).
- UI public-facing — sem mudanças nas páginas `/search`, `/acordao/[id]`.
- Backfill TC oficial (já coberto por PRD anterior).

---

## 9. Métricas de Sucesso

| KPI | Baseline (2026-05-16) | Target (T+10 semanas) | Como medir |
|---|---|---|---|
| Coverage STA  | 9.7%  | ≥ 90% | `db_count / universe_size` |
| Coverage STJ  | 14.7% | ≥ 90% | idem |
| Coverage TRL  | 20.4% | ≥ 90% | idem |
| Coverage TRP  | 18.1% | ≥ 90% | idem |
| Coverage TCAS | 31.0% | ≥ 90% | idem |
| Coverage TCAN | 44.3% | ≥ 90% | idem |
| Coverage TRE  | 46.9% | ≥ 90% | idem |
| Coverage TRC  | 62.0% | ≥ 90% | idem |
| Cursor jumps > `max_cursor_jump_per_persist`/persist | desconhecido (smoking gun) | **0** em 14d consecutivos | log forense + `crawl_run_stats.errors` JSONB |
| Yield ratio 7d (útil/grid) | n/a (não medido) | ≥ `baseline_30d × 0.8` por tribunal | `(inserts_new + updates_changed) / grid_hrefs_extracted` em `crawl_run_stats` |
| Detector divergência | inexistente | dispara ≤ 30 min após coverage cair (transition only) | healthchecks event log |
| Time to recovery após divergência | manual (dias) | < 7 dias (auto-enqueue weekend) | `coverage_recovery_jobs.queued_at → finished_at` |
| Re-discovery efficiency (range-aware vs full sweep) | n/a (não medido) | ≥ 50% redução em tempo per job | comparar `coverage_recovery_jobs.pages_visited` com/sem `start_min/start_max` |

---

## 10. Riscos e Mitigações

| Risco | Impacto | Probab. | Mitigação |
|---|---|---|---|
| Causa-raiz do cursor jump não é nenhuma das H1-H6 | Alto — bloqueia OBJ-2 | Médio | FR-A1 gera dados suficientes para identificar pattern novo; fallback é limit hard configurável (`max_cursor_jump_per_persist`) sem entender root cause |
| Re-discovery satura DGSI → ban temporário | Alto — bloqueia OBJ-1 | Baixo | Sequential por tribunal, 1 thread, delay 2s, AUTOTHROTTLE. Slot dedicado evita compounding com overnight; 3 paralelos é cap conservador |
| `yield_ratio` telemetry quebra spider stats existentes | Médio — corrupte crawl_run_stats | Baixo | Default 0 para coluna nova (só 1, BL-2). Populate só em código novo. Backwards compat preservada |
| Operador desabilita audit cron por causa de spam de alertas | Médio — perde detecção | Médio | Threshold 80% (não 90%) reduz noise; gate "só alerta na transição" (não em cada tick) — FR-B2/FR-D5 transition-only |
| 8-10 semanas é optimista demais | Médio — slip do roadmap | Médio | Checkpoints semanais por tribunal; reduzir scope para top-4 se necessário; plano B em §11. Yield ratio realista assumida 50% (não 100%) já no plano |
| Cursor jump bug retorna em spider novo no futuro | Médio — regressão | Médio | FR-A4 unit test + FR-A3 hard limit no max regress in code |
| Heurística year-based de FR-G3 falha em tribunais sem data_sessao confiável | Médio — re-discovery cai para full sweep | Baixo | FR-G3 fallback: se < 5 samples por year, usa `start_min=NULL, start_max=NULL` (full sweep). Não bloqueia drenagem |

---

## 11. Roadmap de Fases

### Fase 1 — Diagnóstico (Semana 1)

- US-1.1 (debug logging STA isolado)
- US-1.2 (RCA document)
- US-1.4 (regression test)

**Saída:** RCA confirmando hipótese H1-H6 ou nova. Decisão fix.

### Fase 2 — Fix + Detecção (Semana 1-2)

- US-1.3 (cursor jump hard limit)
- US-2.1, US-2.2, US-2.3 (audit cron + UI badge + alerta)
- US-4.1, US-4.2, US-4.3, US-4.4, US-4.5 (telemetria yield_ratio)

**Saída:** Bug fixed. Detector activo. Dashboard mostra yield ratio.

### Fase 3 — Re-discovery infra (Semana 2)

- US-3.1, US-3.2, US-3.4 (jobs table + worker + rate-limit)
- US-2.4 (botão UI trigger)

**Saída:** Mecanismo manual de re-discovery operacional. Operador pode
puxar gatilho via admin.

### Fase 4 — Automação (Semana 3)

- US-3.3 (auto Sunday cron)
- US-3.5 (coverage trend chart)
- US-4.6, US-4.7 (yield UI + alerta)

**Saída:** Self-driving. Domingos automaticamente preenchem gap.

### Fase 4.5 — Range-aware infra (Semana 3, party-mode MA-3)

- US-5.1, US-5.2, US-5.3 (start_min/start_max + stop_at + heurística
  year-based)
- US-5.4 (override manual operador)

**Saída:** Re-discovery não fica a re-fazer noop em ranges já
crawlados. Drenagem mais eficiente.

### Fase 5 — Drenagem (Semana 3-10, **revisto post-party-mode**)

Allocation realista (party-mode BL-1):

- **2 slots/semana** dedicados (Sat 22:00 + Sun 22:00, 8h cada = 16h
  total/semana de re-discovery).
- **3 tribunais paralelos** dentro de cada slot (1 por slot é
  insuficiente, 6 satura DGSI). Cap MAX_PARALLEL=3 só para
  re-discovery jobs.
- **Ordem por gap absoluto** (maior primeiro): STA (81k) → STJ (62k)
  → TRL (48k) → TRP (52k) → TCAS (21k) → TCAN (11k) → TRE (9k) → TRC (6k).

Estimativa @ 50% yield ratio:

| Semana | Slots | Tribunais activos | Cum. gap fechado |
|---|---|---|---|
| 3-4 | 4 slots × 16h × 3 paralelo = 192h | STA, STJ, TRL | ~100k |
| 5-6 | 4 slots × 16h × 3 = 192h | STA continua + TRP + TCAS | ~80k |
| 7-8 | 4 slots × 16h × 3 = 192h | TCAN + TRE + TRC + cleanup STA/STJ | ~50k |
| 9-10 | buffer para 2ª passagem nos que ficaram > 10% gap | — | 290k cumul |

**Saída (semana 10):** Coverage ≥ 90% para todos os tribunais DGSI.

### Fase 6 — Prevenção (Semana 11+, era 7+ pré-BL-1)

- US-6.1 (full pass review mensal, era US-5.1 pré-MA-3)
- FR-F2 (reduce delta threshold 95% → 90% após drenagem)

**Saída:** Sistema imune a re-introdução do bug. Manutenção on-going.

### Plano B se slip > 1 semana

Reduzir scope ao top-4 (STA, STJ, TRL, TRP — maior gap absoluto). Os
4 menores (TCAS, TCAN, TRE, TRC) ficam para fase pós-drenagem com a
infra já existente.

---

## Apêndice A — Distribuição actual por década (party-mode NI-2)

Baseline 2026-05-16 para identificar onde está o gap real:

**STA** (8 722 / 89 700 = 9.7%):

| Década | Count | Distribuição |
|---|---:|---:|
| 1950s | 2 091 | 24% |
| 1960s | 1 928 | 22% |
| 1970s | 179   | 2%  ⚠️ |
| 1980s | 432   | 5%  ⚠️ |
| 1990s | 662   | 8%  |
| 2000s | 442   | 5%  ⚠️ |
| 2010s | 1 211 | 14% |
| 2020s | 1 777 | 20% |

**STJ** (10 764 / 73 000 = 14.7%):

| Década | Count | Distribuição |
|---|---:|---:|
| 1930s | 38    | <1% |
| 1940s | 36    | <1% |
| 1950s | 47    | <1% |
| 1960s | 580   | 5%  |
| 1970s | 2 805 | 26% |
| 1980s | 2 643 | 25% |
| 1990s | 909   | 8%  |
| 2000s | 576   | 5%  ⚠️ |
| 2010s | 573   | 5%  ⚠️ |
| 2020s | 2 556 | 24% |

Padrão: 1970s/1980s + 2020s bem cobertos; **2000s e 2010s gravemente
sub-representados** (5× menos que 1970s). Heurística FR-G3 deve
identificar estes ranges e targetar.

Os 11 tribunais cobrem 25/95 anos consecutivos (TCAN começa 2004, TRG
2002). Para tribunais maiores, missing Start ranges são tipicamente o
"meio" do índice (2000s-2010s) — onde a primeira passagem do crawler
provavelmente entrou em erro retry-exhausted e o cursor avançou sem
items.
