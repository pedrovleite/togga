# Coverage Gap Recovery — Incident & RCA (2026-05-17)

Documento único: root cause, fixes shipped, recovery em curso, follow-ups
que ficaram em aberto. **Lê isto antes de tocar em cursor logic, Scrapy
scheduler, ou de declarar a recovery completa.**

---

## TL;DR

Coverage gap de ~270k acórdãos faltantes no DGSI (STA 9.7%, STJ 14.7%,
TRL 20.4%, TRP 18.1%, ...) não era cursor a saltar por bug exterior.
**Root cause: Scrapy LIFO scheduler + `priority=0` em index e detail
requests faz indexes correrem à frente. Cursor avança baseado em pages
parseadas; ~99% dos details ficam na queue e morrem no
`CLOSESPIDER_TIMEOUT`.**

Coverage rate ≈ detail completion rate. Confirmado por smoke test:
- Pre-fix: 4 min de STA recovery → cursor 4 952, 50 items (1% coverage)
- Post-fix: 5 min → cursor 100, 123 items (100%+ coverage)

Fix: `priority=10` em details, `priority=-10` em next-index. PR #114.

Recovery em curso: 8 tribunais com `last_start=1`, cron aggressive (24/7
+ 7 paralelos + DELAY 1.5s). ETA Segunda 2026-05-18 ~16:00 UTC para
fechar o gap a < 10% deficit.

---

## Hipóteses do PRD vs realidade

PRD `prd-togga-coverage-gap.md` listou H1-H6. Status real após smoke
test:

| ID | Hipótese | Status | Evidência |
|---|---|---|---|
| H1 | Concurrent spider instances (race em `_max_start_seen`) | ELIMINATED | `flock` no overnight-crawl.sh + 1 spider per tribunal por slot |
| H2 | Lotus Notes "Last page" link com Start gigante | ELIMINATED | `all_next_starts` no NDJSON sempre `[current-99, current+99]` em runs normais; em end-of-index só backwards links |
| H3 | `_max_start_seen` corrompido via response.meta | ELIMINATED | Não usamos `meta` para Start values; só via response.url regex |
| H4 | delta phase termina em Start enorme por wrong cap count | ELIMINATED | Cap correctly applied em `_delta_pages_visited >= cap` |
| H5 | HTTPCACHE poison (RFC2616) entrega página antiga com Start anómalo | ELIMINATED | NDJSON `response_from_cache: false` em todos os events observados durante smoke |
| H6 | Concurrent same-tribunal write em `crawl_cursor` | ELIMINATED | flock + UPDATE atómico via psycopg2 |
| **H7** | **Scrapy LIFO + priority=0 inversion: indexes outpace details** | **CONFIRMED** | Smoke pre-fix: cursor 4 952, items 50 (1% match). Smoke post-fix: cursor 100, items 123 (100% match). 2× throughput. Correlação directa com coverage rates históricos (STA 9.7% ≈ 1/10 de catch-up) |

**Lição:** o "cursor jump" do smoking gun (STA 8 831 → 80 114 em 1h em
2026-05-10) não era um bug exterior. Era 23 min de pure-index crawling
(LIFO eats next-index primeiro) seguido de 37 min onde alguns details
foram processados ao acaso. O cursor "salto" é apenas o nome que demos
ao sintoma de o spider estar a passar por positions sem fetchar details.

---

## Fixes shipped (2026-05-17)

| PR | Título | Resumo |
|---|---|---|
| **#111** | `feat(crawler): cursor_debug NDJSON gated por CURSOR_DEBUG=1` | Story 1.1 — NDJSON debug em `/var/log/togga/cursor-debug-*.log`. Eventos `persist` e `next_page` com `prev_last_start`, `new_start`, `jump`, `picked_href`, `all_next_starts`, `response_from_cache`. Zero overhead sem flag. |
| **#112** | `fix(crawler): propaga CURSOR_DEBUG + monta /var/log/togga` | Plumbing — `docker compose run` não propagava env nem expunha o log dir ao container. |
| **#113** | `feat(crawler): cursor jump hard limit (Story 1.3)` | Migration 019: `crawl_cursor.max_cursor_jump_per_persist INT NOT NULL DEFAULT 1000`. `_persist_cursor` rejeita advances > 1000 (bypass para first-run + full_pass reset). |
| **#114** | `fix(crawler): prioriza details > indexes — ROOT CAUSE do coverage gap` | A peça crítica. `parse_index` yield com `priority=10` para details, `priority=-10` para next-index. Scrapy scheduler respeita priority sobre LIFO. |
| **#115** | `feat(crawler): recovery aggressive cron 24/7 + 7 paralelos + DELAY 1.5s` | Config temporária — single cron `0 0,5,10,15,20`, MAX_PARALLEL=7, DOWNLOAD_DELAY=1.5 (vs 2.0 default). |
| (direct push to main) | `chore: persiste CURSOR_DEBUG=1 no cron` | Repor a flag perdida no overwrite do cron file durante PR #115. |

---

## Estado da recovery (snapshot 2026-05-17 10:12 UTC)

### Cursores reset

```sql
UPDATE crawl_cursor
SET last_start = 1,
    last_completed_full_pass_at = NULL,
    consecutive_zero_inserts = 0
WHERE tribunal IN ('STA','STJ','TRP','TRL','TCAS','TCAN','TRE','TRC');
-- 8 rows updated
```

| Tribunal | Pre | Universe | Universe-Pre | Tempo @ 32.8 items/min |
|---|---:|---:|---:|---:|
| STA | 8 722 | 89 700 | 80 978 | **61h** ← bottleneck |
| STJ | 10 764 | 73 000 | 62 236 | 49h |
| TRP | 11 520 | 63 500 | 51 980 | 43h |
| TRL | 12 270 | 60 263 | 47 993 | 41h |
| TCAS | 9 372 | 30 281 | 20 909 | 20h |
| TCAN | 9 041 | 20 412 | 11 371 | 14h |
| TRE | 8 397 | 17 885 | 9 488 | 12h |
| TRC | 10 194 | 16 446 | 6 252 | 11h |
| **Total** | **80 280** | **371 487** | **291 207** | 252h spider-time |

Com 7 paralelos: wall time ≈ max(STA) ≈ 30-32h calendar.

### Aggressive cron (em prod, `/etc/cron.d/togga-overnight`)

```
0 0,5,10,15,20 * * * root CURSOR_DEBUG=1 OVERNIGHT_HOURS=5 MAX_PARALLEL=7 \
    /opt/togga/scripts/overnight-crawl.sh >> /var/log/togga-overnight.log 2>&1
```

- 5 slots/dia × 5h × 7 paralelos = 175 spider-hours/dia teóricos (capped ~160h por flock)
- `DOWNLOAD_DELAY=1.5` via `-s` em `overnight-crawl.sh` (vs default 2.0)
- `CURSOR_DEBUG=1` para alimentar RCA paralela

### Manual slot fired (10:12 UTC)

```bash
sudo CURSOR_DEBUG=1 OVERNIGHT_HOURS=4 MAX_PARALLEL=7 \
    /opt/togga/scripts/overnight-crawl.sh
# corre até ~14:12 UTC. Próxima cron-firing 15:00 UTC.
```

### Verificações operacionais

```bash
# Items por tribunal (esperado +5-10k/spider/slot durante recovery)
ssh togga 'docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c "
    SELECT tribunal, COUNT(*) AS db, 
           (SELECT estimated_universe_size FROM crawl_cursor c WHERE c.tribunal=a.tribunal) AS univ
    FROM acordaos a WHERE removed_at IS NULL AND tribunal IN (
      \$\$STA\$\$,\$\$STJ\$\$,\$\$TRP\$\$,\$\$TRL\$\$,\$\$TCAS\$\$,\$\$TCAN\$\$,\$\$TRE\$\$,\$\$TRC\$\$
    ) GROUP BY tribunal ORDER BY tribunal;"'

# Cursor advance (esperado +5k/slot/spider durante recovery)
ssh togga 'docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c "
    SELECT tribunal, last_start, max_cursor_jump_per_persist 
    FROM crawl_cursor ORDER BY tribunal;"'

# Hard limit triggers (esperado 0)
ssh togga 'sudo grep -c jump_rejected /var/log/togga/cursor-debug-*.log'

# Cache hits (validar não há HTTPCACHE poison reentrante)
ssh togga 'sudo jq -r "select(.event==\"next_page\") | .response_from_cache" \
    /var/log/togga/cursor-debug-*.log | sort | uniq -c'
```

---

## Revert plan (quando recovery terminar)

Quando coverage < 10% deficit em todos os 8 tribunais:

1. **Reverter cron aggressive** (PR #115):
   ```bash
   git revert <commit-hash-PR-115>
   ssh togga 'sudo cp /opt/togga/scripts/cron.d/togga-overnight /etc/cron.d/'
   ```
   Volta ao schedule 0,6,12,18 com MAX_PARALLEL=4/6 + DELAY 2.0.

2. **Remover CURSOR_DEBUG=1** do cron (carga inútil em condições normais):
   ```bash
   ssh togga 'sudo sed -i "s|CURSOR_DEBUG=1 ||" /etc/cron.d/togga-overnight'
   ```

3. **Mark full_pass nos cursores** (sair de backfill mode):
   ```sql
   UPDATE crawl_cursor SET last_completed_full_pass_at = NOW()
   WHERE tribunal IN ('STA','STJ','TRP','TRL','TCAS','TCAN','TRE','TRC')
     AND last_start >= estimated_universe_size;
   ```

4. **NÃO reverter** PR #111, #112, #113, #114 — são fixes permanentes.

---

## Stories do PRD: shipped vs deferred

PRD `prd-togga-coverage-gap.md` definiu 6 epics × 26 stories. Status:

### ✅ Shipped
- **Story 1.1** — Cursor debug logging (PR #111+#112)
- **Story 1.3** — Hard limit + migration (PR #113)
- **Não-PRD: priority fix** — root cause real (PR #114)
- **Não-PRD: recovery cron** — infra ad-hoc (PR #115)

### ⏸ Skipped (não bloqueante para recovery, valor após)
- **Story 1.2** — RCA formal `cursor-jump-rca.md` → conteúdo essencial integrado neste doc
- **Story 1.4** — Regression tests 5-case matrix → smoke validou mas sem CI guard
- **Story 1.5** — Advisory lock per tribunal → só necessário se H1/H6 confirmadas (não foram)
- **Epic 2** (4 stories) — Detecção contínua / alertas coverage < 50% mas full_pass marked
- **Epic 3** (6 stories) — `coverage_recovery_jobs` table + worker FOR UPDATE SKIP LOCKED
- **Epic 4** (5 stories) — `grid_hrefs_extracted` + yield_ratio telemetry com alert
- **Epic 5** (5 stories) — Range-aware re-discovery (`start_min/start_max` + `stop_at`)
- **Epic 6** — Prevenção long-term

---

## Follow-ups recomendados (prioridade ↓)

### P0 — Antes do próximo incidente similar

1. **Epic 4: yield_ratio telemetry** (~4h)
   - Adicionar `grid_hrefs_extracted INT` ao `crawl_run_stats`
   - Pipeline incrementa por cada link extraído de index
   - Cálculo: `yield_ratio = (inserts_new + updates_changed) / grid_hrefs_extracted`
   - Healthcheck transition-only: `WHEN yield_ratio < baseline_30d × 0.5 THEN alert`
   - **Esta era a peça que teria detectado o bug em 1 dia** em vez dos ~6 meses

2. **Story 1.4: regression tests** (~3h)
   - `crawler/tests/test_cursor_jump_limit.py` — 5-case matrix:
     - Normal advance (`prev=8500, new=8995`) permitido
     - Over-limit (`prev=8831, new=80114`) bloqueado
     - Full pass reset (`prev=89710, new=1`) permitido
     - First-ever run (`prev=NULL, new=500`) permitido
     - Custom per-tribunal (TC com `max_jump=5000`)
   - `test_priority_inversion.py` — verifica `priority=10` em parse_acordao Request

3. **Epic 2.1: detecção coverage stagnation** (~3h)
   - Cron diário que compara `coverage_pct` actual vs 7d ago
   - Se `delta < 1%` AND `full_pass_marked` AND `coverage < 80%` → alert healthchecks

### P1 — Backlog quando houver tempo
- **Epic 3** — `coverage_recovery_jobs` infra para re-crawl programado per-tribunal
- **Epic 5** — Range-aware shards para acelerar recoveries grandes
- **Story 1.5** — Advisory lock como defence-in-depth (não há evidência H1/H6 mas custo trivial)

### P2 — Documentação
- **Story 1.2 formal** — extrair secção RCA deste doc para `cursor-jump-rca.md` standalone
- ADR sobre Scrapy priority — explicar porquê `priority=10`/`-10` existe (futuros devs vão questionar)

---

## Lessons learned

1. **PRD foi conservador.** Estimava 6-8 semanas para algo que se resolveu em ~30h calendar de recovery + ~6h dev. Os hipóteses H1-H6 estavam todas erradas (eliminated). A análise da bug era over-focused no cursor mechanics e ignorou queue scheduling.

2. **Smoke test pode mudar tudo.** Implementar Story 1.1 (debug logging) + Story 1.3 (hard limit) + 5min de smoke produziu evidência conclusiva do root cause REAL. Não vale a pena planear 6 semanas sem reproduzir primeiro.

3. **Métrica certa = detecção rápida.** `yield_ratio = items / grid_hrefs` é a coisa única que teria gritado "bug" em 1 dia. PRD coloca isto no Epic 4 mas é arguably mais valuable que Epics 2/3/5/6 combinados.

4. **Scrapy default scheduler é LIFO.** Não óbvio na documentação. Para crawlers index→detail, **sempre** prioritizar details. Considerar adicionar isto ao `base_spider` docstring ou a um ADR.

5. **CURSOR_DEBUG NDJSON foi over-eng para o bug real.** Mas o investimento serve a próxima vez — `response_from_cache`, `all_next_starts`, `picked_href` continuam úteis para qualquer Lotus Notes weirdness futura.

---

## TC oficial — bug de paginação descoberto + fix (2026-05-17 22:00 UTC)

`tc_official` spider stagnou em 1 816 acordaos. Investigação inicial
focou anos não cobertos (1983-1998). Mas probe directo ao v22 revelou
o **bug REAL**:

**Bug:** `_maybe_next_page` contava `<a>` elements dentro do `.pager`
HTML. Mas v22 renderiza pager com elipsis ("1 2 3 ... 95") — só ~7
links visíveis. Spider parava após ~70 acordaos/ano, mesmo em anos
com 800+ acordaos REAIS.

**Evidência directa:**
```
$ curl ... AnoAcordaoInicio=2024 AnoAcordaoFim=2024 Page=1
Resultado da pesquisa: 947 registos.   ← TC tem 947 acordaos em 2024
$ ... | grep -c "tc/acordaos/" = 10    ← cada page = 10 acordaos
                                       ← 947/10 = 95 páginas reais
```

Nosso DB tinha 70/2024. Real: 947. **Coverage ~7%**.

Padrão repete para todos os anos pós-1983. Universe real estimado:
**~30 000 acordaos** (44 anos × ~700/ano avg), não 1 816.

**Fix shipped (PR #119):**
1. `parse_grid` parseia `"Resultado da pesquisa: N registos"` → calcula
   `expected_pages = ceil(N / 10)`
2. `_maybe_next_page` usa `expected_pages` em vez de pager HTML count
3. `PAGE_MAX` bumped 50 → 120 para suportar anos com 1200 acordaos

**Acção 2026-05-17 22:05 UTC após fix:**

```sql
DELETE FROM tc_backfill_jobs WHERE job_id='55f57343...';  -- old job (1983-1998)
INSERT INTO tc_backfill_jobs (idempotency_token, year_min, year_max, status)
VALUES (gen_random_uuid(), 1983, 2026, 'queued');
-- job_id: b3a83661-d1e3-40ac-b557-4d487dbe17f9 (full range com fix)
```

Worker apanha quando overnight slot inactive (>23:28 UTC). Tempo
estimado: **12-13h** para descobrir ~30k acordaos a 1.5s/req. ETA
~12:00 UTC Segunda.

**Follow-ups TC oficial pós-recovery:**

1. **Fix `tc_official_spider.__init__`** — `year_min` default →
   `YEAR_MIN_DEFAULT` (1983) em vez de `current_year`. Cron weekly
   passa a varrer tudo automaticamente.
2. **Adicionar `tc_official` ao FOCUS dinâmico** (já no override durante
   recovery, mas após recovery devia entrar no focus_logic.py).
3. **Re-estimar universe TC** após backfill — popular `crawl_cursor.tc_official`
   com universe size real para tracking.

---

## Plano de 4 fases para 100% coverage

Cobertura `DB / Universe = 99%` ≠ 100% real. O gap residual pode ter 3
fontes: universe sobreestimado, positions ainda não visitadas, ou falhas
durante o pass (timeouts skipped por errback Start+99). Para fechar
100% (ou declarar formalmente impossível) seguir o pipeline:

### Fase 1 — Full pass natural (em curso 2026-05-17)

Deixar cada spider correr até `cursor = estimated_universe_size`.
Durante recovery aggressive cron com `FOCUS_TRIBUNAIS_OVERRIDE`, cada
tribunal acaba por ter `cursor` igual ao seu universe ao fim de 1-3
slots dependendo do tamanho.

**Critério de saída:** `crawl_cursor.last_start >= estimated_universe_size`
para os 8 tribunais. Marcado pelo spider's `_reached_end_of_index = True`
no `closed()` hook.

**Output da fase:** snapshot honesto de `coverage_real = DB / Universe`
após visitar cada position pelo menos uma vez nesta recovery.

### Fase 2 — Triagem pós-pass

Para cada tribunal, comparar coverage_real com 100%:

| Coverage_real | Diagnóstico provável | Acção |
|---|---|---|
| ≥ 99.5% | Universe estimate ~correcto, 0-50 acordaos a faltar (universo crescente) | Declarar done; daily delta apanha o resto |
| 95-99.5% | Provavelmente combo de universe overestimate + algumas skip+99 do errback | Fase 3 — re-pass |
| < 95% | Universe estimate errado OU falhas extensivas | Fase 4 — re-estimação |

### Fase 3 — Re-pass agressivo

Para tribunais identificados na Fase 2 (coverage_real 95-99.5%):

```sql
-- Reset cursor para 1 para tribunais alvo
UPDATE crawl_cursor
SET last_start = 1,
    last_completed_full_pass_at = NULL,
    consecutive_zero_inserts = 0
WHERE tribunal IN (...);
```

Próximo slot do cron faz NOVO full pass. Cada repetição apanha ~50-90%
das positions que falharam na anterior (timeouts são tipicamente
transientes; segundo run resolve a maioria). Cap recomendado: 2 re-passes
por tribunal antes de declarar "good enough".

**Custo:** ~45h spider-time por tribunal grande (STA, STJ) por re-pass.
Realisticamente fazer só para os 4 pequenos (TCAN, TCAS, TRE, TRC) que
demoram <15h cada.

### Fase 4 — Re-estimação de universe

Se algum tribunal estagnar persistentemente em coverage_real < 95%
após 2-3 full passes, o `estimated_universe_size` provavelmente está
inflado. Causas:

- DGSI removeu acordaos do índice ao longo do tempo
- Universe foi calculado num momento de pico
- Bug no `discover_universe.py` (probe do "Last page" link)

Re-run da estimação:

```bash
ssh togga 'cd /opt/togga && docker compose -f docker-compose.prod.yml \
    --profile crawl run --rm crawler \
    python -m crawler.scripts.discover_universe --tribunal=TCAN'
```

Script faz binary search ao Start values do DGSI para identificar o
último Start com hits, depois calcula universe baseado em pagination
estrutural. UPSERT em `crawl_cursor.estimated_universe_size` com timestamp.

Após re-estimação, coverage_real recalcula automaticamente. Se ainda
< 95%, aceitar como ceiling real e mover para "monitoring mode" (só
daily delta, sem backfill).

### Critério final de "done" por tribunal

| Cenário | Conclusão | Acção |
|---|---|---|
| coverage_real ≥ 99.5% | ✅ Done | Mark `last_completed_full_pass_at` + delta-only mode |
| 95-99.5% após Fase 3 | ✅ Done (universe + transient) | Mark + accept |
| < 95% após Fase 4 | ⚠️ Ceiling estrutural | Document gap + delta-only mode |

### Estimativa de tempo total até 100%

- **Fase 1**: já em curso, completa ~Terça 09:00 UTC (bottleneck STA)
- **Fase 2**: < 1h (queries + análise)
- **Fase 3**: 2-3 dias adicionais se 3-4 tribunais precisarem
- **Fase 4**: 1h por tribunal estagnado

Realistic: gap residual zerado até **Quarta/Quinta 2026-05-19/20** se
seguirmos as 4 fases. Versão "good enough" (≥ 95% em todos) pronta
~Terça noite UTC.

---

## Apêndice: comandos úteis

### Monitorar recovery em tempo real

```bash
# Items processados nas últimas 24h
ssh togga 'docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c "
    SELECT tribunal, COUNT(*) FROM acordaos 
    WHERE created_at > NOW() - INTERVAL \$\$24 hours\$\$ AND removed_at IS NULL 
    GROUP BY tribunal ORDER BY tribunal;"'

# Cursor progression
ssh togga 'docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c "
    SELECT tribunal, last_start, estimated_universe_size,
           ROUND(100.0 * last_start / NULLIF(estimated_universe_size,0), 1) AS pct
    FROM crawl_cursor WHERE tribunal IN (...) ORDER BY tribunal;"'

# Run stats último slot (esperado inserts_new > 5000 por slot)
ssh togga 'docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -c "
    SELECT tribunal, inserts_new, updates_changed, updates_noop, started_at,
           finished_at - started_at AS duration
    FROM crawl_run_stats WHERE started_at > NOW() - INTERVAL \$\$6 hours\$\$
    ORDER BY id DESC LIMIT 20;"'

# Hard limit triggers (esperado 0)
ssh togga 'sudo jq -c "select(.event==\"jump_rejected\")" \
    /var/log/togga/cursor-debug-*.log'

# DGSI 429s (esperado 0, indicar se baixámos delay demais)
ssh togga 'sudo grep -c "429" /var/log/togga/overnight-*.log'
```

### Rollback de emergência

Se DGSI rate-limit ou load problems:

```bash
# 1. Parar cron temporariamente
ssh togga 'sudo mv /etc/cron.d/togga-overnight /etc/cron.d/togga-overnight.disabled'

# 2. Matar containers em curso
ssh togga 'docker ps -q --filter name=togga-overnight | xargs -r docker kill'

# 3. Reverter delay para 2.0
ssh togga 'sudo sed -i "s|DOWNLOAD_DELAY:-1.5|DOWNLOAD_DELAY:-2.0|" \
    /opt/togga/scripts/overnight-crawl.sh'

# 4. Restaurar cron normal (quando OK reativar)
ssh togga 'sudo mv /etc/cron.d/togga-overnight.disabled /etc/cron.d/togga-overnight'
```
