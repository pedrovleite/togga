# Epics & Stories — Togga Coverage Gap Recovery

> Decomposição implementacional do PRD `prd-togga-coverage-gap.md`.
> Cada story tem AC concretos, complexity (S/M/L/XL), dependencies e
> refs. Linus (dev) implementa em sequência ditada pelas Phases §11 do
> PRD.

**Versão:** 1.0
**Data:** 2026-05-16
**Origem:** PRD validado + party-mode (6 personas, 10 edits) +
validate-prd (13 edits). 9 exigências específicas integradas.

---

## Sumário de complexidade

| Epic | Stories | S | M | L | XL | Total complexity |
|---|---:|---:|---:|---:|---:|---:|
| 1 — Diagnóstico + fix cursor jump | 5 | 0 | 2 | 2 | 1 | M+M+L+L+XL |
| 2 — Detecção contínua | 4 | 1 | 3 | 0 | 0 | S+M+M+M |
| 3 — Re-discovery infra | 6 | 0 | 3 | 3 | 0 | M+M+M+L+L+L |
| 4 — Telemetria yield_ratio | 5 | 1 | 3 | 1 | 0 | S+M+M+M+L |
| 5 — Range-aware re-discovery | 5 | 0 | 2 | 2 | 1 | M+M+L+L+XL |
| 6 — Prevenção | 1 | 0 | 1 | 0 | 0 | M |
| **Total** | **26** | **2** | **14** | **8** | **2** | — |

---

## Epic 1 — Diagnóstico e fix do cursor jump

> Resolver o smoking gun: STA cursor saltou de 8 831 → 80 114 em 1h
> em 2026-05-10 (71k posições sem crawl físico). RCA + fix +
> regression.

---

### Story 1.1: Debug logging instrumentation no `base_spider`

**As a** dev, **I want** logging estruturado de `_max_start_seen`,
`prev_last_start`, `picked_next_href` e `cache_hit` em cada persist +
`_maybe_next_page`, **so that** posso correlacionar exactly onde o
cursor salta sem crawl físico.

**Acceptance Criteria:**
- [ ] Given `crawler/togga_crawler/spiders/base_spider.py`, when patch
  aplicado, then `_persist_cursor` escreve linha NDJSON em
  `/var/log/togga/cursor-debug-{YYYY-MM-DD}.log` com
  `{ts, spider, event:"persist", prev_last_start, max_start_seen,
   new_start, run_id}`.
- [ ] Given `_maybe_next_page`, when corre, then escreve NDJSON com
  `{ts, spider, event:"next_page", current_start, picked_href,
   best_start, all_next_links:[...], response_from_cache:bool}`.
- [ ] Given response do scrapy downloader, when `cache_hit` é
  detectado via header `X-Cache-Hit` ou middleware introspection,
  then o campo `response_from_cache` reflecte true/false.
- [ ] Given env `CURSOR_DEBUG=1`, when spider arranca, then logging
  extra activa-se; sem env, comportamento normal (não adiciona
  overhead).
- [ ] Given log file > 100 MB, when rotate diário fires, then
  `togga-overnight-log-rotate` (cron existente) trata file de forma
  consistente com outros logs.

**Complexity:** M
**Dependencies:** Nenhuma (foundation Epic 1)
**Refs:** FR-A1, MI-V1 (validate-prd)

---

### Story 1.2: RCA `cursor-jump-rca.md` — reprodução + decisão técnica

**As a** dev, **I want** um documento RCA com reprodução documentada do
bug, H1-H6 marcadas, e decisão técnica para o fix, **so that** posso
implementar Story 1.3 com confiança na causa-raiz.

**Acceptance Criteria:**
- [ ] Given Story 1.1 deployed em prod por **≥ 24h** com ≥ 3 slots
  overnight de STA com `CURSOR_DEBUG=1`, when reviewer abre o doc,
  then encontra ≥ 1 ocorrência reproduzida do cursor jump
  com timestamp, spider, run_id, picked_href, e response_from_cache
  identificáveis.
- [ ] Given `_phoenix-output/incidents/cursor-jump-rca.md`, when
  reviewer abre, then encontra para CADA hipótese H1-H6:
  `status: confirmed | eliminated | inconclusive` + evidência
  (linha log, query SQL, ou test reproduction) por trás.
- [ ] Given ordem obrigatória de validação (PRD FR-A2): **H5
  (HTTPCACHE poison) é a primeira a testar** — custo trivial (flush
  cache prod + verificar se jump repete num run novo). Se eliminada,
  H6 (concurrent same-tribunal) segue-se.
- [ ] Given a hipótese confirmed, when secção "Decisão técnica" é
  lida, then identifica:
  - Mecanismo de fix (advisory lock / blacklist next link / cache
    invalidation / outro)
  - Estimativa de complexity para Story 1.3
  - Riscos colaterais (ex.: advisory lock pode bloquear daily-update?)
- [ ] Given o RCA é blocker explícito (party-mode MA-2), when Story
  1.3 ou 1.4 inicia, then linha 1 do PR refere `#cursor-jump-rca.md`
  por reference.

**Complexity:** L (research-heavy)
**Dependencies:** 1.1 (debug logging)
**Refs:** FR-A2, MA-2 (party-mode), MA-V4 (validate-prd)
**BLOCKER:** Stories 1.3, 1.4 dependem deste RCA.

---

### Story 1.3: Cursor jump hard limit + migration

**As a** dev, **I want** uma proteção em `base_spider._persist_cursor`
que rejeita advances > `max_cursor_jump_per_persist` (default 1000),
**so that** mesmo se o root cause não for totalmente entendido, o bug
não voltará a inflar cursor mais de 1000 posições num único persist.

**Acceptance Criteria:**
- [ ] Given migration `db/migrations/0XX_max_cursor_jump_per_persist.sql`,
  when aplicada, then `crawl_cursor` ganha coluna
  `max_cursor_jump_per_persist INT NOT NULL DEFAULT 1000`.
- [ ] Given `base_spider._persist_cursor`, when calcula
  `new_start = max(_max_start_seen, prev_last_start)`, then verifica:
  ```python
  jump = new_start - prev_last_start
  if jump > max_cursor_jump_per_persist and prev_last_start > 0:
      log.error("cursor jump blocked: ...")
      # write to crawl_run_stats.errors JSONB
      return  # don't persist new_start
  ```
- [ ] Given `prev_last_start IS NULL` (first run) OU
  `new_start < prev_last_start` (full_pass reset), then check is
  bypassed — não bloqueia inits ou resets legítimos.
- [ ] Given um jump bloqueado, when persist termina, then
  `crawl_run_stats.errors` JSONB inclui entry
  `{at, type:"cursor_jump_blocked", from:prev, to:attempted,
   picked_href, max_allowed}`.
- [ ] Given o fix derivado do RCA (Story 1.2), when é additionalmente
  necessário (ex.: H1/H6 → advisory lock, H5 → flush cache + cache
  config update, H2 → blacklist next link), then aplicado neste PR
  ou em sub-stories explícitas referenciadas.
- [ ] Given um deploy em prod, when overnight slot corre, then 0
  cursor_jump_blocked events nas primeiras 24h em condições normais
  (sem o bug a reproduzir).

**Complexity:** L
**Dependencies:** 1.2 (RCA decisão técnica), 1.1 (debug logging
permanece útil)
**Refs:** FR-A3, MI-1 (party-mode), MI-V1

---

### Story 1.4: Regression tests para cursor jump

**As a** dev, **I want** unit tests determinísticos que cobrem 5 casos
do test matrix obrigatório (party-mode MI-2), **so that** futuras
mudanças em `_persist_cursor` não re-introduzem o bug.

**Acceptance Criteria:**
- [ ] Given `crawler/tests/test_cursor_jump_limit.py`, when corrido,
  then cobre **exactly** o test matrix da Story PRD US-1.4:
  1. **Normal advance** — `prev=8500, new=8995 (advance 495)` →
     permitido, `crawl_cursor.last_start` updated para 8995.
  2. **Over-limit** — `prev=8831, new=80114 (advance 71283)` →
     bloqueado, warning log, `crawl_cursor.last_start` mantém 8831,
     `crawl_run_stats.errors` JSONB contém entry com
     `{from:8831, to:80114, picked_href:...}`.
  3. **Full pass reset** — `prev=89710, new=1 (advance NEGATIVE)` →
     permitido (regress não conta como jump).
  4. **First-ever run** — `prev=NULL, new=500` → permitido sem check.
  5. **Custom per-tribunal** — `tribunal=TC,
     max_cursor_jump_per_persist=5000`; advance 4500 permitido,
     advance 5500 bloqueado.
- [ ] Given cada test, when corre, then é determinístico (mock
  `crawl_cursor` row, sem rede, sem DB real — usar in-memory
  ou pytest fixtures).
- [ ] Given test count, then ≥ 6 unit tests (matrix de 5 + edge case
  exactly_at_limit `advance=1000` permitido).
- [ ] Given CI, when PR aberto, then estes tests correm como parte
  do `pytest crawler/tests/`.

**Complexity:** M
**Dependencies:** 1.3 (logic existe para testar)
**Refs:** FR-A4, MI-V1, MI-2 (party-mode)

---

### Story 1.5: Advisory lock por tribunal em `crawl_cursor` writes

**As a** dev, **I want** advisory lock antes de cada UPDATE em
`crawl_cursor` para um tribunal, **so that** caso a hipótese H1/H6
(concurrent spider instances) seja confirmada, está mitigada à raiz.

**Acceptance Criteria:**
- [ ] Given `_persist_cursor`, when inicia transaction, then
  primeiro statement é
  `SELECT pg_advisory_xact_lock(hashtext('crawl_cursor:' || tribunal))`.
- [ ] Given um segundo spider instance do mesmo tribunal a tentar
  fazer write, when chega à mesma linha, then bloqueia até o primeiro
  fazer commit (timeout 30s via `statement_timeout`).
- [ ] Given timeout ultrapassado, when handler dispara, then loga
  warning + skip persist desta run (não falha o spider inteiro).
- [ ] Given tests `test_cursor_advisory_lock.py`, when correm, then
  validam:
  - 2 spiders mesmo tribunal sequenciais → ambos succeed
  - 2 spiders mesmo tribunal concurrent (via threads/asyncio mock) →
    1º wins, 2º espera lock release
  - 2 spiders **tribunais diferentes** concurrent → ambos succeed em
    paralelo (lock é per-tribunal).
- [ ] Given decisão do RCA (Story 1.2) é de que H1/H6 NÃO é a causa,
  when esta story é considerada, then pode ser **skippada** —
  mantém-se como opt-in se for útil para futuro.

**Complexity:** XL (alto risco de bloquear daily-update se mal feito)
**Dependencies:** 1.2 (RCA decisão)
**Refs:** FR-A3 (concurrency branch), H1/H6 (PRD §2.4)

---

## Epic 2 — Detecção contínua de divergência

> Cron horário que detecta `coverage < 80% AND full_pass=TRUE` e
> sinaliza no admin + alerta healthchecks (transition-only).

---

### Story 2.1: Migration `coverage_audit_*` em `crawl_cursor`

**As a** dev, **I want** colunas em `crawl_cursor` que tracking o
estado de audit, **so that** FR-B endpoints podem expor estado sem
recalcular a cada request.

**Acceptance Criteria:**
- [ ] Given migration `db/migrations/0XX_coverage_audit.sql`, when
  aplicada, then `crawl_cursor` ganha:
  - `coverage_audit_at TIMESTAMP NULL`
  - `coverage_audit_status TEXT NULL CHECK (coverage_audit_status IN
    ('ok','diverged','recovering'))`
  - `coverage_audit_coverage_pct NUMERIC(5,2) NULL` (snapshot do valor
    que causou a transição).
- [ ] Given valores iniciais, when seed corre, then todas as 11 linhas
  têm `coverage_audit_status = NULL` (default — primeira run do cron
  preenche).
- [ ] Given migration reversa em comentário, when devs querem
  rollback, then DROP COLUMN seguro (sem foreign keys dependentes).

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-B1

---

### Story 2.2: Cron `togga-coverage-audit` horário

**As a** operador, **I want** cron horário que calcula coverage por
tribunal e marca status, **so that** divergências aparecem no admin
em ≤ 30 min após emergirem.

**Acceptance Criteria:**
- [ ] Given `scripts/coverage-audit.sh`, when corre, then para cada
  tribunal em `crawl_cursor`:
  ```sql
  coverage = db_count / universe_size
  ```
  com `universe_size` resolved via `tribunal_source_universe` (Story
  5.1 do PRD anterior) fallback `estimated_universe_size`.
- [ ] Given `coverage < 0.80 AND last_completed_full_pass_at IS NOT NULL`,
  when SQL UPDATE, then:
  - `coverage_audit_status` = `'diverged'`
  - `coverage_audit_at` = `NOW()`
  - `coverage_audit_coverage_pct` = `coverage`
- [ ] Given `coverage >= 0.80` e status anterior era `'diverged'`,
  when SQL UPDATE, then volta para `'ok'` + atualiza timestamp.
- [ ] Given transition `ok → diverged` (i.e., status anterior NULL ou
  `'ok'`), when detectada, then envia ping fail a
  `$HC_PING_COVERAGE_AUDIT_URL` (env) com payload JSON
  `{"tribunal":"STA","coverage":0.097,"transitioned_at":"..."}`.
- [ ] Given `tick subsequent` no mesmo status, when corre, then **NÃO
  envia ping** (transition-only, party-mode MI-4).
- [ ] Given cron file `scripts/cron.d/togga-coverage-audit`, when
  installed, then schedule `0 * * * *` (horário UTC).
- [ ] Given NFR-1, when 11 tribunais processados, then run total
  termina em ≤ 5s.

**Complexity:** M
**Dependencies:** 2.1
**Refs:** FR-B2, MI-V4, MI-V4 (transition-only)

---

### Story 2.3: Admin UI badge "⚠ diverged"

**As a** operador, **I want** ver visualmente quais tribunais estão
divergentes no `/admin/crawler`, **so that** não preciso de ler logs.

**Acceptance Criteria:**
- [ ] Given endpoint `/api/admin/crawler-status`, when responde, then
  cada tribunal inclui campos novos:
  - `coverage_audit_status: "ok" | "diverged" | "recovering" | null`
  - `coverage_audit_at: ISO timestamp | null`
- [ ] Given frontend `frontend/app/admin/crawler/page.tsx`, when render,
  then linha do tribunal divergente tem badge `⚠ diverged` + background
  amber (igual ao padrão watchdog do PRD anterior).
- [ ] Given tooltip no badge, when hover, then mostra
  `coverage: X% • há Yh`.
- [ ] Given coverage_audit_status = "recovering", when render, then
  badge `🔄 recovering` (azul) — indica re-discovery em curso.

**Complexity:** M
**Dependencies:** 2.1, 2.2, 3.1 (status recovering vem do job worker)
**Refs:** FR-B3

---

### Story 2.4: Botão "Trigger Re-discovery" no admin

**As a** operador, **I want** um botão inline na linha de cada
tribunal divergente que enqueue manualmente um job de re-discovery,
**so that** posso forçar recovery sem esperar pelo cron Sat 22:00.

**Acceptance Criteria:**
- [ ] Given endpoint POST `/admin/crawler/{tribunal}/rediscover`,
  when chamado com `{}`, then INSERT em `coverage_recovery_jobs` com
  `tribunal, status='queued', start_min=NULL, start_max=NULL`.
- [ ] Given POST com body `{"start_min": 30000, "start_max": 50000}`,
  when chamado, then valores armazenados (FR-G4, Story 5.x).
- [ ] Given partial unique index (Story 3.4), when há já job
  queued/running para esse tribunal, then INSERT falha e endpoint
  responde 409 Conflict + mensagem clara.
- [ ] Given frontend UI, when operador clica no botão, then confirma
  via modal ("Trigger re-discovery for STA? This will run on next
  worker tick.") antes de POST.
- [ ] Given auth scope `admin`, when não logged in ou role !admin,
  then endpoint 403.
- [ ] Given audit log, when job criado, then escreve em
  `admin_audit_log` (table existente) com
  `{admin_id, acao:"coverage_rediscover", detalhes:{tribunal, start_min, start_max}}`.

**Complexity:** M
**Dependencies:** 3.1 (jobs table), 3.4 (unique index)
**Refs:** FR-B4, FR-G4

---

## Epic 3 — Re-discovery infra

> Worker + jobs table + auto-enqueue Sun 22:00 cron + trend chart.

---

### Story 3.1: Migration `coverage_recovery_jobs`

**As a** dev, **I want** tabela espelhando `tc_backfill_jobs` mas
key por tribunal em vez de year range, **so that** o worker pode
queue/process jobs.

**Acceptance Criteria:**
- [ ] Given migration `db/migrations/0XX_coverage_recovery_jobs.sql`,
  when aplicada, then schema:
  ```sql
  CREATE TABLE coverage_recovery_jobs (
      job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      idempotency_token UUID NOT NULL UNIQUE,
      tribunal TEXT NOT NULL REFERENCES crawl_cursor(tribunal),
      start_min INT NULL,            -- Story 5.1 (FR-G1)
      start_max INT NULL,            -- Story 5.1
      status TEXT NOT NULL DEFAULT 'queued'
          CHECK (status IN ('queued','running','completed',
                            'completed_with_warnings','failed')),
      started_at TIMESTAMP NULL,
      finished_at TIMESTAMP NULL,
      pages_visited INT NOT NULL DEFAULT 0,
      items_yielded INT NOT NULL DEFAULT 0,
      items_inserted INT NOT NULL DEFAULT 0,
      errors JSONB NOT NULL DEFAULT '[]'::jsonb,
      created_at TIMESTAMP NOT NULL DEFAULT NOW(),
      updated_at TIMESTAMP NOT NULL DEFAULT NOW()
  );
  CREATE INDEX idx_coverage_recovery_status_created
      ON coverage_recovery_jobs (status, created_at DESC);
  ```
- [ ] Given migration reversa em comentário, when devs querem
  rollback, then DROP TABLE seguro.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-C3, FR-G1

---

### Story 3.2: `coverage-recovery-worker.sh` (worker)

**As a** dev, **I want** worker `*/10` cron que processa jobs queued,
**so that** jobs criados manual ou automaticamente são executados.

**Acceptance Criteria:**
- [ ] Given `scripts/coverage-recovery-worker.sh`, when corre, then:
  1. Lock `/var/lock/togga-coverage-recovery.lock` via flock (idem
     tc-backfill-worker do PRD anterior).
  2. Gate vs overnight active para o mesmo tribunal (similar PR #100
     gate pattern):
     ```bash
     OVERNIGHT=$(docker ps --filter "name=togga-overnight-${tribunal_lower}-" \
         --format '{{.Names}}' | head -1)
     [ -n "$OVERNIGHT" ] && skip_log_continue
     ```
  3. Pick next job via `UPDATE … FOR UPDATE SKIP LOCKED …
     RETURNING` (Story 3.4 detail).
  4. Launch `docker compose run --rm crawler scrapy crawl <spider>
     -a start_from=$start_min -a stop_at=$start_max
     -a force_backfill=true -a two_phase=false
     -s CLOSESPIDER_TIMEOUT=28800`. (8h cap)
  5. Após exit, persiste em job:
     `status, finished_at, pages_visited, items_yielded,
      items_inserted` (parse de scrapy stats output).
- [ ] Given cron file `scripts/cron.d/togga-coverage-recovery-worker`,
  when installed, then `*/10 * * * *`.
- [ ] Given todos os jobs em estados terminais (completed/failed),
  when worker corre, then sai cedo sem container start (zero-cost
  tick).

**Complexity:** L
**Dependencies:** 3.1, 3.4
**Refs:** FR-C1, FR-C4

---

### Story 3.3: Auto-enqueue cron `togga-coverage-recovery-auto`

**As a** operador, **I want** cron que **2 vezes por semana** (Sat
22:00 + Sun 22:00) enqueue jobs para os 3 tribunais mais divergentes,
**so that** drenagem corre automaticamente sem intervenção manual.

**Acceptance Criteria:**
- [ ] Given `scripts/coverage-recovery-auto.sh`, when corre, then:
  1. SELECT `tribunal, coverage_audit_coverage_pct FROM crawl_cursor
     WHERE coverage_audit_status = 'diverged' ORDER BY
     coverage_audit_coverage_pct ASC LIMIT 3`.
  2. Para cada tribunal: INSERT em `coverage_recovery_jobs`
     com `start_min/start_max` computado pela heurística (Story 5.3
     se já existe, senão NULL = full sweep).
  3. UPDATE `crawl_cursor SET coverage_audit_status = 'recovering'
     WHERE tribunal = ANY($1)`.
- [ ] Given cron file `scripts/cron.d/togga-coverage-recovery-auto`,
  when installed, then schedule
  `0 22 * * 6,0` (Sat 22:00 + Sun 22:00 UTC, alinhado com Fase 5,
  party-mode BL-1 + MA-V6).
- [ ] Given partial unique index, when 3 tribunais escolhidos já têm
  job activo, then INSERT é skipped (ON CONFLICT DO NOTHING) e log
  reporta "0 new jobs enqueued".

**Complexity:** M
**Dependencies:** 3.1, 3.4, 5.3 (heurística range-aware)
**Refs:** FR-C2, MA-V6

---

### Story 3.4: Partial unique index + `FOR UPDATE SKIP LOCKED`

**As a** dev, **I want** garantia de **≤ 1 job activo por tribunal**
e worker que skip jobs locked, **so that** não há race ou duplicação.

**Acceptance Criteria:**
- [ ] Given migration `db/migrations/0XX_coverage_recovery_jobs.sql`
  (continuação 3.1), then inclui:
  ```sql
  CREATE UNIQUE INDEX uq_coverage_recovery_one_active_per_tribunal
      ON coverage_recovery_jobs (tribunal)
      WHERE status IN ('queued','running');
  ```
- [ ] Given INSERT de novo job para tribunal com já 1 queued/running,
  when tenta, then PG raise UniqueViolation; endpoint catches e
  responde 409.
- [ ] Given worker (Story 3.2), when corre, then pick-job é
  exactly:
  ```sql
  UPDATE coverage_recovery_jobs
  SET status='running', started_at=NOW(), updated_at=NOW()
  WHERE job_id = (
      SELECT job_id FROM coverage_recovery_jobs
      WHERE status = 'queued'
      ORDER BY created_at ASC
      FOR UPDATE SKIP LOCKED
      LIMIT 1
  )
  RETURNING job_id, tribunal, start_min, start_max;
  ```
- [ ] Given 2 workers concurrent (multiple cron ticks slow), when
  ambos correm, then SKIP LOCKED garante que cada um pega job
  diferente; nunca o mesmo job é "picked" 2×.
- [ ] Given um job picked mas gated por overnight (FR-C4), when
  worker continua loop, then UPDATE status back para `'queued'`
  (não fica preso em running ad eternum).
- [ ] Given tests `test_coverage_recovery_concurrency.py`, when
  correm, then validam partial index + SKIP LOCKED.

**Complexity:** M
**Dependencies:** 3.1
**Refs:** US-3.4, MI-3 (party-mode)

---

### Story 3.5: Coverage trend chart `/admin/crawler/coverage-trend`

**As a** operador, **I want** ver gráfico `coverage_pct × tempo` por
tribunal nas últimas 10 semanas, **so that** consigo confirmar
visualmente que a drenagem está a progredir.

**Acceptance Criteria:**
- [ ] Given materialized view (ou snapshot table) `mv_coverage_history`,
  when refreshed diariamente, then armazena `(snapshot_date, tribunal,
   db_count, universe_size, coverage_pct)`.
- [ ] Given migration que cria MV + cron daily refresh, when corre
  pela primeira vez, then back-fill com base em `acordaos.criado_em`
  (snapshot retroactivo de 10 semanas).
- [ ] Given endpoint `/api/admin/crawler/coverage-trend`, when GET,
  then retorna array por tribunal × dia (últimas 70 dias).
- [ ] Given frontend `app/admin/crawler/coverage-trend/page.tsx`, when
  visitada, then renderiza chart SVG line-per-tribunal com x-axis 10
  semanas e y-axis 0-100% coverage.
- [ ] Given threshold lines a 80% (audit threshold) e 90% (target),
  when chart renderiza, then linhas horizontais dashed marked.

**Complexity:** L
**Dependencies:** 2.1 (audit cron escreve coverage_pct)
**Refs:** FR-E3, US-5.5 (heatmap por year referenced)

---

### Story 3.6: Per-tribunal re-discovery script (`per-tribunal-rediscovery.sh`)

**As a** dev, **I want** um script wrapper que recebe `(tribunal,
start_min, start_max)` e dispara spider correctamente configurado,
**so that** o worker consome este wrapper limpo em vez de inline
docker compose.

**Acceptance Criteria:**
- [ ] Given `scripts/per-tribunal-rediscovery.sh`, when invocado
  com `./per-tribunal-rediscovery.sh STA 1 89700` (tribunal,
  start_min, start_max), then dispara:
  ```bash
  docker compose -f docker-compose.prod.yml --profile crawl run --rm \
      --name "togga-rediscovery-sta-$(date +%s)" crawler \
      scrapy crawl sta \
      -a start_from=1 -a stop_at=89700 \
      -a force_backfill=true -a two_phase=false \
      -s CLOSESPIDER_TIMEOUT=28800
  ```
- [ ] Given `start_min` ou `start_max` é "NULL" string ou empty, when
  parse, then converte para defaults (1 e universe_size respectivamente).
- [ ] Given script exit code, when worker (Story 3.2) lê, then
  reflecte sucesso/falha do spider underlying.
- [ ] Given gate vs overnight tc_official, when overnight do mesmo
  tribunal está running, then script SKIPs com exit 0 + log
  (operador re-tenta depois).

**Complexity:** L
**Dependencies:** 3.2, 5.2 (stop_at no spider)
**Refs:** FR-C1

---

## Epic 4 — Telemetria yield_ratio per run

> **Revisto BL-2**: APENAS 1 coluna nova (`grid_hrefs_extracted`).
> Fórmula = `(inserts_new + updates_changed) / grid_hrefs_extracted`.

---

### Story 4.1: Migration `grid_hrefs_extracted` em `crawl_run_stats`

**As a** dev, **I want** uma coluna single em `crawl_run_stats` que
mede quantos hrefs foram extraídos pelo parser, **so that** posso
calcular yield ratio em SQL sem mudar mais nada.

**Acceptance Criteria:**
- [ ] Given migration `db/migrations/0XX_grid_hrefs_extracted.sql`,
  when aplicada, then `crawl_run_stats` ganha **única** coluna nova:
  `grid_hrefs_extracted INT NOT NULL DEFAULT 0`.
- [ ] Given migration reversa em comentário, then `DROP COLUMN`
  seguro.
- [ ] Given backfill, when corre, then NÃO retroactivo — runs
  pré-deploy ficam com `grid_hrefs_extracted = 0` (default), o que
  significa coluna não está disponível para análise antes do deploy.

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-D1, BL-2 (party-mode)

---

### Story 4.2: Instrumentar `parse_index_page` + `close_spider`

**As a** dev, **I want** `parse_index_page` incrementar
`spider.stats['togga/grid_hrefs_extracted']` por cada href encontrado,
e `close_spider` persistir o valor em `crawl_run_stats`, **so that**
cada run tem o numerador para yield ratio.

**Acceptance Criteria:**
- [ ] Given `crawler/parsers/index_parser.py`, when chamado com response
  + spider, then antes de retornar `links`, executa:
  ```python
  spider.stats.inc_value('togga/grid_hrefs_extracted', len(links))
  ```
- [ ] Given `crawler/togga_crawler/pipelines.py:close_spider`, when
  persiste `crawl_run_stats`, then o INSERT inclui novo campo:
  ```python
  grid_hrefs = stats.get_value('togga/grid_hrefs_extracted', 0)
  ```
- [ ] Given `crawl_run_stats.grid_hrefs_extracted` é populated, when
  query em prod, then valor reflecte sum across all parse_index_page
  calls dessa run.
- [ ] Given tests `test_grid_hrefs_extracted.py`, when correm, then
  validam:
  - Run sintética com 3 grid pages × 100 hrefs → stats = 300
  - Run sem grid pages (early exit) → stats = 0
  - `crawl_run_stats` row tem o valor correcto

**Complexity:** M
**Dependencies:** 4.1
**Refs:** FR-D2

---

### Story 4.3: Coluna "Útil/Total 7d" no admin

**As a** operador, **I want** ver no `/admin/crawler` table uma coluna
com yield ratio 7d, **so that** detecto spiders com yield baixo em
relação ao baseline.

**Acceptance Criteria:**
- [ ] Given endpoint `/api/admin/crawler-status`, when responde, then
  para cada tribunal calcula:
  ```sql
  SELECT SUM(inserts_new + updates_changed) * 1.0
         / NULLIF(SUM(grid_hrefs_extracted), 0) AS yield_ratio_7d
  FROM crawl_run_stats
  WHERE tribunal = $1 AND started_at >= NOW() - INTERVAL '7 days'
  ```
- [ ] Given frontend `frontend/app/admin/crawler/page.tsx`, when render,
  then coluna nova "Útil 7d" com valor pct.
- [ ] Given color-coding: verde > baseline × 0.8, amarelo 0.5-0.8,
  vermelho < 0.5 (baseline_30d, Story 4.4), when render, then
  background do cell reflecte.
- [ ] Given grid_hrefs_extracted é 0 (sem dados ainda), when render,
  then mostra "—" (não 0% ou divide-by-zero error).

**Complexity:** M
**Dependencies:** 4.2, 4.4 (baseline computed)
**Refs:** FR-D3, FR-D4, US-4.3

---

### Story 4.4: Baseline 30d dinâmico (runtime, não armazenado)

**As a** dev, **I want** baseline_30d por tribunal computado na query
do admin (não armazenado em coluna), **so that** referência é dinâmica
e não precisa de migration adicional.

**Acceptance Criteria:**
- [ ] Given endpoint `/api/admin/crawler-status`, when calcula yield,
  then também calcula:
  ```sql
  SELECT SUM(inserts_new + updates_changed) * 1.0
         / NULLIF(SUM(grid_hrefs_extracted), 0) AS baseline_30d
  FROM crawl_run_stats
  WHERE tribunal = $1 AND started_at >= NOW() - INTERVAL '30 days'
  ```
- [ ] Given resposta API, when retorna, then inclui ambos
  `yield_ratio_7d` e `baseline_30d` por tribunal.
- [ ] Given baseline_30d com < 5 runs no período (ex.: tribunal
  novo), when calcula, then retorna `null` em vez de valor
  estatisticamente inválido.
- [ ] Given a frontend usa baseline_30d para color-coding, when
  baseline_30d é null, then default amarelo (neutro — sem decisão).

**Complexity:** M
**Dependencies:** 4.3
**Refs:** FR-D4, US-4.4

---

### Story 4.5: Alerta healthchecks transition-only

**As a** operador, **I want** receber alerta quando yield_ratio
degrada **só na transição** (não em cada tick), **so that** não fico
inundado de notifications.

**Acceptance Criteria:**
- [ ] Given new cron `togga-yield-watchdog` *2h, when corre, then para
  cada tribunal calcula `yield_ratio_7d` e `baseline_30d`.
- [ ] Given `yield_ratio_7d < baseline_30d × 0.5`, when status
  anterior era ok, then envia ping fail a `$HC_PING_YIELD_WATCHDOG_URL`
  com payload `{"tribunal":"STA","yield":0.02,"baseline":0.7}`.
- [ ] Given status já era 'low' (subsequent tick), when corre, then
  **NÃO envia ping**. Sólo on-transition.
- [ ] Given novo flag em `crawl_cursor.yield_watchdog_status TEXT`
  (analog 2.1), when persistido, then permite tracking de transitions.
- [ ] Given `yield_ratio_7d >= baseline_30d × 0.5` (recuperação),
  when status volta para 'ok', then envia ping success/ok event ao
  healthchecks.

**Complexity:** L
**Dependencies:** 4.4, 2.1 (extensão schema crawl_cursor com mais um
status field)
**Refs:** FR-D5, MI-4 (party-mode)

---

## Epic 5 — Range-aware re-discovery

> Permitir que jobs especifiquem `start_min/start_max` para targetar
> ranges específicos do índice em vez de full sweep.

---

### Story 5.1: Migration `start_min/start_max` em `coverage_recovery_jobs`

**As a** dev, **I want** colunas opcionais em `coverage_recovery_jobs`
que delimitam o range a crawlar, **so that** jobs podem ser targetados
sem alterar schema base.

**Acceptance Criteria:**
- [ ] Given migration combinada com Story 3.1 OU separada
  `db/migrations/0XX_coverage_recovery_jobs_range.sql`, when aplicada,
  then `coverage_recovery_jobs` tem:
  - `start_min INT NULL` — Start mínimo (NULL = 1)
  - `start_max INT NULL` — Start máximo (NULL = universe_size)
- [ ] Given valores NULL/NULL, when worker (Story 3.2) lê, then
  trata como full sweep.
- [ ] Given valores válidos (e.g., 30000/50000), when worker invoca
  spider, then passa `-a start_from=30000 -a stop_at=50000`.
- [ ] Given check constraint, then validation:
  `CHECK (start_min IS NULL OR start_min >= 0)` e
  `CHECK (start_max IS NULL OR start_max > start_min)`.

**Complexity:** M
**Dependencies:** 3.1
**Refs:** FR-G1, MA-3 (party-mode)

---

### Story 5.2: `base_spider` argumento `stop_at=N`

**As a** dev, **I want** o `base_spider` aceitar `stop_at=N` argumento
que termina o crawl quando cursor passar N, **so that** o worker pode
limitar o range crawled.

**Acceptance Criteria:**
- [ ] Given `crawler/togga_crawler/spiders/base_spider.py:__init__`,
  when adiciona argumento, then:
  ```python
  def __init__(self, ..., stop_at: str | None = None, ...):
      self.stop_at = int(stop_at) if stop_at else None
  ```
- [ ] Given `parse_index` ou `_maybe_next_page`, when next_start
  excede `stop_at`, then NÃO yield next request — termina o crawl
  naturalmente.
- [ ] Given log no spider, when `stop_at` defined e atingido, then
  loga `STA: stop_at=N reached (last_start=M) — terminating phase`.
- [ ] Given tests `test_stop_at.py`, when correm, then validam:
  - `stop_at=NULL` → spider corre normal até universe end
  - `stop_at=5000` em STA → spider para exactly quando next_start > 5000
  - `stop_at=1` (degenerate) → spider termina após primeira página
- [ ] Given `force_backfill=true AND start_from=N AND stop_at=M`,
  when combinados, then spider corre Start=N → M sem two_phase, sem
  delta lookback.

**Complexity:** L
**Dependencies:** Nenhuma (extensão isolada do spider)
**Refs:** FR-G2

---

### Story 5.3: Heurística year-based para auto-enqueue range

**As a** dev, **I want** que `coverage-recovery-auto` (Story 3.3)
compute automaticamente `start_min/start_max` para o tribunal a
re-discoverar, **so that** drenagem fica concentrada nos ranges com
gap real (anos 2000s/2010s no caso de STA/STJ).

**Acceptance Criteria:**
- [ ] Given function `compute_recovery_range(tribunal)` em
  `crawler/scripts/coverage_recovery_range.py`, when invoked, then:
  1. Query `(tribunal, year, count)` por `data_sessao`:
     ```sql
     SELECT EXTRACT(YEAR FROM data_sessao)::int AS year, COUNT(*) AS n
     FROM acordaos WHERE tribunal = $1 AND removed_at IS NULL
       AND data_sessao IS NOT NULL
     GROUP BY 1 ORDER BY 1
     ```
  2. Identifica top-3 years por count → calcula `baseline = avg(top3)`.
  3. Identifica years com `count < baseline × 0.5` (gap years).
  4. Para cada gap year, sample 5 acordaos da BD:
     ```sql
     SELECT url_original FROM acordaos
     WHERE tribunal=$1 AND EXTRACT(YEAR FROM data_sessao)=$2
       AND removed_at IS NULL ORDER BY RANDOM() LIMIT 5
     ```
  5. Extrair Start position de cada `url_original` (regex
     `Start=(\d+)`); fallback: nenhum extract → skip year.
  6. Interpola lower/upper bound: `start_min = min(starts) − margin`,
     `start_max = max(starts) + margin` (margin = 5000).
  7. Retorna `(start_min, start_max)` ou `(NULL, NULL)` se < 5 samples
     totais (fallback safe — full sweep).
- [ ] Given `coverage-recovery-auto.sh` (Story 3.3), when chama esta
  função, então usa retorno na INSERT do job.
- [ ] Given tests `test_coverage_recovery_range.py`, when correm,
  then validam:
  - STJ com years 1970s/1980s/2020s heavy e 2000s/2010s sparse →
    range identifica positions 2000s/2010s
  - Tribunal sem data_sessao → fallback NULL/NULL
  - Edge case: < 5 samples → fallback NULL/NULL.

**Complexity:** XL (heurística com lots de edge cases)
**Dependencies:** 3.1, 5.1
**Refs:** FR-G3, OBJ-7

---

### Story 5.4: Override manual `start_min/start_max` em POST

**As a** operador, **I want** poder override range no body do POST
`/admin/crawler/{tribunal}/rediscover`, **so that** casos manuais
(forensics identificou range específico) são suportados.

**Acceptance Criteria:**
- [ ] Given POST com body `{"start_min": 30000, "start_max": 50000}`,
  when chamado, then valores armazenados no job (bypass heurística).
- [ ] Given POST com body `{}` (default), when chamado, then job
  fica com NULL/NULL — heurística aplica-se na auto-enqueue (Story
  3.3) ou full sweep manual.
- [ ] Given validation no endpoint, when start_min > start_max, then
  responde 400 Bad Request com mensagem clara.
- [ ] Given audit log (Story 2.4), when override é usado, then
  `detalhes` inclui valores `{tribunal, start_min, start_max}`.

**Complexity:** M
**Dependencies:** 2.4, 5.1
**Refs:** FR-G4

---

### Story 5.5: Heatmap coverage por year no trend chart

**As a** operador, **I want** o trend chart mostrar **cobertura por
year** (não só por tribunal), **so that** consigo identificar
visualmente que years estão drenados.

**Acceptance Criteria:**
- [ ] Given snapshot `mv_coverage_history` (Story 3.5), when refresh,
  then inclui breakdown adicional `(snapshot_date, tribunal, year,
   count)`.
- [ ] Given endpoint `/api/admin/crawler/coverage-trend`, when GET com
  query `?by=year`, then retorna data array tribunal × year × date.
- [ ] Given frontend, when GET `?by=year`, then renderiza heatmap
  (color intensity = count) tribunal × year. Cells "thin" representam
  years sub-representados.
- [ ] Given Apêndice A do PRD (STA 1970s = 179, STJ 2000s = 576),
  when heatmap renderiza pré-drenagem, then estes years aparecem como
  thin (claro).
- [ ] Given drenagem progressiva, when heatmap renderiza pós-recovery,
  then thin cells engrossam (escurecem).

**Complexity:** L
**Dependencies:** 3.5, 5.3
**Refs:** US-5.5, OBJ-7

---

## Epic 6 — Prevenção

### Story 6.1: Cron `togga-full-pass-review` mensal

**As a** operador, **I want** cron mensal que revalida `full_pass`
tribunais e desmarca + enqueue recovery se coverage < 90%, **so that**
o bug nunca regress silenciosamente.

**Acceptance Criteria:**
- [ ] Given `scripts/full-pass-review.sh`, when corre, then para cada
  tribunal com `last_completed_full_pass_at IS NOT NULL`:
  ```sql
  IF coverage < 0.90 THEN
      UPDATE crawl_cursor SET last_completed_full_pass_at = NULL,
                              consecutive_zero_inserts = 0
                          WHERE tribunal = $1;
      INSERT INTO coverage_recovery_jobs (tribunal, ...) VALUES ($1, ...);
  END IF;
  ```
- [ ] Given cron file `scripts/cron.d/togga-full-pass-review`, when
  installed, then `0 4 1 * *` (1º do mês 04:00 UTC, após
  `monthly-full-rescan`).
- [ ] Given log, when corre, then emite por tribunal:
  `STA: coverage=0.92 — keeping full_pass` ou
  `STA: coverage=0.45 — desmarcando full_pass + enqueue recovery`.
- [ ] Given idempotência, when corre 2× no mesmo dia (manual rerun),
  then 2ª run não duplica jobs (partial unique index Story 3.4
  bloqueia).

**Complexity:** M
**Dependencies:** 3.1, 3.4
**Refs:** FR-F1, US-6.1

---

## Cobertura PRD → Stories

| PRD ref | Story | Notas |
|---|---|---|
| FR-A1 (debug logging) | 1.1 | MI-V1 AC explícito |
| FR-A2 (RCA) | 1.2 | MA-2 + MA-V4 obrigatório |
| FR-A3 (cursor jump limit) | 1.3 | MI-1 per-tribunal config |
| FR-A3 (advisory lock) | 1.5 | XL — opt-in pós RCA decision |
| FR-A4 (regression test) | 1.4 | MI-2 5-case matrix |
| FR-B1 (coverage_audit migration) | 2.1 | — |
| FR-B2 (cron horário) | 2.2 | MI-V4 transition-only |
| FR-B3 (UI badge) | 2.3 | — |
| FR-B4 (botão trigger) | 2.4 | — |
| FR-C1 (script per-tribunal) | 3.6 | — |
| FR-C2 (auto-enqueue) | 3.3 | MA-V6 weekend slots |
| FR-C3 (jobs table) | 3.1 | — |
| FR-C4 (worker + gate) | 3.2 | — |
| US-3.4 (partial index + SKIP LOCKED) | 3.4 | MI-3 obrigatório |
| FR-D1 (migration) | 4.1 | BL-2 só 1 coluna |
| FR-D2 (instrumentation) | 4.2 | — |
| FR-D3, FR-D4 (yield UI) | 4.3, 4.4 | BL-2 fórmula correcta |
| FR-D5 (alerta transition-only) | 4.5 | MI-4 + MI-V4 |
| FR-E1, FR-E2 (drenagem plano) | (roadmap §11) | MA-V7 referenciado |
| FR-E3 (trend chart) | 3.5 | — |
| FR-F1 (full-pass review) | 6.1 | — |
| FR-F2 (delta threshold 95→90) | (pós-drenagem) | Bloqueado por FR-E1 completion |
| FR-G1 (start_min/max) | 5.1 | MA-3 |
| FR-G2 (stop_at spider) | 5.2 | MA-3 |
| FR-G3 (heurística year-based) | 5.3 | MA-3, XL |
| FR-G4 (override manual) | 5.4 | MA-3 |
| US-5.5 (heatmap year) | 5.5 | OBJ-7 |

---

## Ordem sugerida de implementação (alinhada com Fases §11 PRD)

| Fase | Semana | Stories | Output |
|---|---|---|---|
| 1 — Diagnóstico | 1 | 1.1, 1.2 | RCA confirmado |
| 2 — Fix + Detecção | 1-2 | 1.3, 1.4, 1.5 (se RCA pedir), 2.1, 2.2, 2.3, 4.1, 4.2, 4.3, 4.4, 4.5 | Bug fixed, audit cron live, yield ratio visible |
| 3 — Re-discovery infra | 2 | 3.1, 3.2, 3.4, 3.6, 2.4 | Worker operacional, trigger manual |
| 4 — Automação | 3 | 3.3, 3.5 | Self-driving Sat/Sun, trend chart |
| 4.5 — Range-aware | 3 | 5.1, 5.2, 5.3, 5.4 | Re-discovery range-aware activa |
| 5 — Drenagem | 3-10 | (executions — sem stories de código) | Coverage ≥ 90% |
| 6 — Prevenção | 11+ | 5.5, 6.1 | Sistema imune a regressão |

---

## Notas de execução

- **Story 1.5 é optional** — só se RCA (Story 1.2) confirmar H1/H6.
  Senão fica como tech debt opcional.
- **Story 5.3 é XL** — alocar tempo realista (1-2 dias). Heurística
  com edge cases.
- **Story 3.5 (trend chart) tem dependência forte de Story 5.5
  (heatmap)** se quisermos uma UI consolidada. Considerar implementar
  juntos em Fase 4-6.
- **Migrations cluster** — Stories 1.3, 2.1, 3.1, 3.4, 4.1, 5.1 todas
  envolvem migrations. Considerar uma migration consolidada
  `0XX_coverage_gap_recovery.sql` que cria tudo de uma vez para
  reduzir overhead de deploy.
