# Epics & Stories — Togga Backfill Efficiency (Phase 2)

> Decomposição implementacional do PRD `prd-togga-backfill-efficiency.md`.
> Cada story tem AC concretos, complexity (S/M/L/XL), dependencies e refs.
> Linus (dev) implementa em sequência ditada pelas Phases §11 do PRD.

**Versão:** 1.0
**Data:** 2026-05-15
**Origem:** PRD validado + party-mode revision (5 personas) + 6 exigências do validate-prd.

---

## Epic 1 — Foco automático no que falta ingerir

> Eliminar os ~14/16 slot-runs/dia desperdiçados em tribunais já cobertos. Concentrar capacidade em STA, TRL (e quaisquer que ainda estejam abaixo de 95%).

---

### Story 1.0: `estimated_universe_size` em `crawl_cursor` + auto-discover

**As a** dev, **I want** uma fonte autoritativa do universo estimado por tribunal, **so that** o `full_pass` (US-4.2) e o ETA (US-3.2) tenham base sólida em vez de constantes hardcoded.

**Acceptance Criteria:**
- [ ] Given a migration `db/migrations/0XX_estimated_universe_size.sql`, when aplicada, then `crawl_cursor` ganha coluna `estimated_universe_size INT NULL` e `universe_updated_at TIMESTAMP NULL`.
- [ ] Given valores iniciais conhecidos do PRD §2 (STA=89700, STJ=73000, TRL=60263, TRP=63500, TCAS=30281, TRE=17885, TCAN=20412, TRC=16446, TRG=15439, TC=6107, TCON=1235), when seed da migration corre, then todas as 11 linhas ficam populadas.
- [ ] Given um novo script `crawler/scripts/discover_universe.py`, when corrido, then para cada tribunal faz HEAD/GET ao último número de URL conhecido + small probe (e.g. 10 acima do current_universe) para ver se ainda há acórdãos publicados; actualiza `estimated_universe_size` e `universe_updated_at`.
- [ ] Given um cron novo `togga-universe-discover` (semanal, domingo 03h00), when corre, then executa `discover_universe.py` com lock dedicado.
- [ ] Given `discover_universe.py`, when corre com `--dry-run`, then imprime os valores actuais e propostos mas não escreve.
- [ ] Given tests `crawler/tests/test_discover_universe.py`, when corridos, then cobrem: actualização vai para frente apenas (universe_size nunca decresce); fault tolerance em HTTP errors (mantém valor anterior).

**Complexity:** L
**Dependencies:** Nenhuma (foundation para Epic 1+3)
**Refs:** FR-A4, MA-2 (validate-prd)

---

### Story 1.1: Delta-only mode em base spider

**As a** operador, **I want** spiders com cobertura ≥95% a operar em modo delta (cursor acima do `max(start_seen)`), **so that** o trabalho não desperdiça slots em re-scans inúteis.

**Acceptance Criteria:**
- [ ] Given `crawler/togga_crawler/spiders/base_spider.py`, when refactor, then o cálculo de `cursor_start` segue o algoritmo do PRD FR-A1:
  ```python
  if coverage_pct >= 95 and full_pass_completed and DELTA_ONLY_ENABLED:
      cursor_start = max(0, max_start_seen_in_db - LOOKBACK_BUFFER)
      mode = "delta"
  else:
      cursor_start = last_start
      mode = "backfill"
  ```
- [ ] Given `LOOKBACK_BUFFER` em settings, then default é 500, override via env `DELTA_LOOKBACK_BUFFER`.
- [ ] Given `DELTA_ONLY_ENABLED` em settings, then default `True`, override via env `DELTA_ONLY_ENABLED=0` activa o fallback "backfill clássico" (cobertura para US-4.4 rollback).
- [ ] Given `max_start_seen_in_db`, when calculado, then é `SELECT MAX(crawl_start_seen) FROM acordaos WHERE tribunal=X` (assumindo campo existente ou usar `id` numérico interno como proxy).
- [ ] Given log de cada run, then inclui `[mode: delta|backfill] cursor_start={N} max_seen={N}` para ser greppable.
- [ ] Given tests `test_delta_only_cursor.py`, then cobrem: tribunal <95% → backfill; ≥95% sem full_pass → backfill (rede de segurança); ≥95% com full_pass → delta; flag desligada → sempre backfill.
- [ ] Given um run real após delta-only activado para TRG (82.3% → considerar bump para 95%), then o `inserts_new / items_scraped` sobe de <30% para ≥80% em 2 runs consecutivos.

**Complexity:** L
**Dependencies:** 1.0 (precisa de `estimated_universe_size`), 4.2 (full_pass DB-driven)
**Refs:** FR-A1, NFR-1, BL-1 (validate-prd)

---

### Story 1.2: `FOCUS_TRIBUNAIS` dinâmico no cron overnight

**As a** operador, **I want** o cron `togga-overnight` calcule automaticamente que tribunais focar baseado em cobertura, **so that** os 4 slots paralelos vão sempre para os 2-4 tribunais com mais a ganhar.

**Acceptance Criteria:**
- [ ] Given `scripts/overnight-crawl.sh`, when refactor, then a lógica de cálculo de `SPIDERS` (linhas 47-56) é movida para `crawler/scripts/compute_focus_spiders.py` (Python helper) — bash apenas consome stdin.
- [ ] Given `compute_focus_spiders.py`, when corrido, then output é uma lista space-separated de spiders priorizando: cobertura < 70% primeiro (ordem ascendente), depois staleness (`last_run_finished_at` ascendente), depois resto (sem entrar em delta-only).
- [ ] Given env `FOCUS_TRIBUNAIS_OVERRIDE`, when definido, then bypassa o cálculo dinâmico e usa exactamente o que vier no env (mantém escape hatch de emergência).
- [ ] Given a cobertura overall ≥ 70%, when o helper corre, then volta a incluir todos os spiders (excepto delta-only) — não há mais "foco" agressivo.
- [ ] Given um log de cada run do cron, then a primeira linha é `=== FOCUS: <list> (overall_cov=<pct>) ===` para audit.
- [ ] Given tests `test_compute_focus_spiders.py`, then cobrem: cobertura overall <70% e 2 tribunais <25% → top 4 são os <25%; cobertura overall ≥70% → lista completa; override env activo → ignora cálculo.

**Complexity:** M
**Dependencies:** 1.0 (`estimated_universe_size` para calcular `coverage_pct`)
**Refs:** FR-A2, NI-2 (validate-prd)

---

### Story 1.3: Admin UI mostra modo por spider

**As a** operador, **I want** ver em `/admin/crawler` qual spider está em `backfill`, `delta-only`, ou `paused` (cobertura ≥95% + flag desligada), **so that** percebo onde o trabalho está concentrado sem ler logs.

**Acceptance Criteria:**
- [ ] Given a view `/admin/crawler` (frontend `app/admin/crawler/page.tsx`), when carrega, then cada linha de tribunal tem badge: 🟢 `backfill` / 🔵 `delta` / ⚪ `paused`.
- [ ] Given um tooltip no badge, when hover, then mostra `cursor_start`, `max_start_seen`, `mode_since` (timestamp da última transição de modo).
- [ ] Given o endpoint backend que serve a tabela (provavelmente `/api/admin/crawler/state`), when responde, then inclui campos `mode`, `cursor_start`, `max_start_seen` por tribunal.
- [ ] Given um spider que mude de `backfill` para `delta` após uma run, when o admin recarrega, then o badge actualiza para 🔵.
- [ ] Given uma run de testes E2E (Playwright ou similar — opt-out se não existir), then valida o render dos 3 estados.

**Complexity:** M
**Dependencies:** 1.1 (modo definido no spider)
**Refs:** FR-A1, FR-C1 (parcial)

---

## Epic 2 — Backfill TC oficial 1999–2025

> Fechar o gap de 27 anos entre `dgsi` (até 1998-10) e `tc_official` (só 2026). Estimativa: +4 000 a +7 000 acórdãos num único run de ~3h.

---

### Story 2.1: Endpoint admin para disparar TC backfill

**As a** operador, **I want** disparar via admin UI o backfill TC 1999-2025 sem SSH, **so that** posso fechar o gap quando quiser sem fricção operacional.

**Acceptance Criteria:**
- [ ] Given `POST /admin/crawler/tc-backfill` com body `{"year_min": 1999, "year_max": 2025, "idempotency_token": "<uuid>"}`, when invocado, then retorna `202 Accepted` com `{"job_id": "<uuid>", "status": "queued"}`.
- [ ] Given auth scope, when o caller não tem `is_admin=true`, then retorna `403 Forbidden`.
- [ ] Given um `idempotency_token` já visto (em qualquer estado: queued/running/completed/failed), when re-disparado, then retorna `409 Conflict` com `{"job_id": "<uuid_existente>", "status": "<estado>"}`.
- [ ] Given um job já a correr (qualquer token), when novo trigger sem token coincidente, then retorna `409 Conflict` com `{"reason": "tc_backfill_already_running"}` (lock por tipo de job, não só por token).
- [ ] Given o backend, when arranca o job, then spawna `scrapy crawl tc_official -a year_min=X -a year_max=Y` em subprocess detached, com PID guardado em `tc_backfill_jobs` table.
- [ ] Given um UI button "Disparar backfill TC 1999-2025" em `/admin/crawler`, when clicado, then gera novo UUID idempotency_token e chama o endpoint.
- [ ] Given um polling da UI a `/admin/crawler/tc-backfill/<job_id>`, when consultado, then retorna `{"job_id", "status", "started_at", "finished_at", "items_scraped", "inserts_new", "errors"}`.
- [ ] Given tests `test_admin_tc_backfill.py`, then cobrem: auth (403), idempotency (409), happy path (202 + job criado), lock global (409 quando outro a correr).

**Complexity:** M
**Dependencies:** 2.2 (state machine completa)
**Refs:** FR-A3, MI-4 (validate-prd)

---

### Story 2.2: Idempotência total + retomada parcial

**As a** dev, **I want** o backfill TC ser idempotente e retomar de onde parou em caso de falha, **so that** networks blips não obrigam a recomeçar do zero.

**Acceptance Criteria:**
- [ ] Given uma table nova `tc_backfill_jobs (job_id UUID PK, idempotency_token UUID UNIQUE, year_min INT, year_max INT, status TEXT, started_at, finished_at, last_processed_year INT, items_scraped INT, inserts_new INT, errors JSONB)`, when migration aplica, then existe.
- [ ] Given um job a meio (status='running'), when o spider crasha (subprocess exit != 0), then `status='failed'`, `last_processed_year` preservado, `errors` populado.
- [ ] Given um trigger com `idempotency_token` igual a um job `status='failed'`, when invocado, then retorna `409` com info, e oferece via header `X-Retry-Hint: /admin/crawler/tc-backfill/<job_id>/resume` o endpoint de retomada.
- [ ] Given `POST /admin/crawler/tc-backfill/<job_id>/resume`, when invocado num job failed, then retoma do `last_processed_year + 1` até `year_max`, mesmo subprocess pattern.
- [ ] Given um acórdão TC já em DB (qualquer source), when o spider processa duplicado durante backfill, then o pipeline reconhece e marca como `skipped_url_collision` (não duplica, não erra).
- [ ] Given um dedup por `(tribunal='TC', processo, data_sessao)`, when match com row existente, then UPDATE (não INSERT) — preserva `source=dgsi` se já tiver, OR upgrade para `source=tc_official` se mais autoritativo (decisão: tc_official ganha quando ambos existem).
- [ ] Given tests `test_tc_backfill_idempotency.py`, then cobrem: resume após failure; dedup; idempotency token.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-A3, FR-D2, MI-4 (validate-prd)

---

### Story 2.3: Pass 2 descritores TC automático após backfill

**As a** dev, **I want** o pass 2 (descritores TC oficial) disparar automaticamente quando o backfill completa, **so that** o gap fecha em qualidade total sem intervenção manual.

**Acceptance Criteria:**
- [ ] Given `tc_backfill_jobs.status` muda para `completed`, when transição acontece (via trigger ou poll), then dispara `scripts/tc_backfill_descritores.py --since-job-id=<uuid>` em subprocess.
- [ ] Given `tc_backfill_descritores.py`, when aceita arg `--since-job-id`, then só processa acórdãos com `source='tc_official'` que tenham sido criados/actualizados durante esse job (using `created_at` BETWEEN `job.started_at` AND `job.finished_at`).
- [ ] Given o script existente `tc_backfill_descritores.py`, when corre, then ratifica que `descritores` tem ≥1 entrada por acórdão TC ingerido, ou marca `descritores_pending=true` (a fix manual depois).
- [ ] Given o UI `/admin/crawler/tc-backfill/<job_id>`, when consultado pós-completion, then mostra também `descritores_pass2_status` e `descritores_coverage_pct`.
- [ ] Given critério de completude: `≥ 90%` dos acórdãos do job têm descritores. Abaixo disso, status fica `completed_with_warnings`.

**Complexity:** S
**Dependencies:** 2.2 (jobs table)
**Refs:** FR-D3, NI-1 (validate-prd)

---

## Epic 3 — Observabilidade de eficiência

> Tornar visível o trabalho útil vs desperdiçado, ETA dinâmico e alertas para o operador.

---

### Story 3.1: Métrica `% útil` no `/admin/crawler`

**As a** operador, **I want** ver por spider e por dia o ratio `(inserts_new + updates_changed) / items_scraped`, **so that** identifico onde estou a desperdiçar capacidade.

**Acceptance Criteria:**
- [ ] Given uma view materializada `mv_crawler_efficiency` em SQL, when criada, then agrega `crawl_run_stats` por `(tribunal, spider, day)` e calcula `pct_util = (inserts_new + updates_changed)::FLOAT / NULLIF(inserts_new + updates_changed + updates_noop + skipped_url_collision, 0)`.
- [ ] Given a view, when refresh corre, then é executado por cron a cada 5min (`REFRESH MATERIALIZED VIEW CONCURRENTLY` para não bloquear queries).
- [ ] Given o admin UI, when carrega, then cada tribunal mostra `pct_util últimos 7 dias` + sparkline de últimos 14 dias.
- [ ] Given `pct_util < 30%` num dia, when renderizado, then a célula tem fundo amber + tooltip "candidato a delta-only".
- [ ] Given a query, then é eficiente (<200ms p95) — NFR-7 mantém-se.
- [ ] Given testes de query, then cobrem: agregação correcta; divisão por zero não rebenta; viral data freshness ≤5min.

**Complexity:** M
**Dependencies:** Nenhuma (usa `crawl_run_stats` existente)
**Refs:** FR-C1, NFR-7

---

### Story 3.2: ETA dinâmico para 50/80/100% cobertura

**As a** operador, **I want** ver no admin a estimativa actualizada de quando atingiremos 50%, 80% e 100% de cobertura, **so that** posso comunicar prazos com confiança e ver impacto de mudanças.

**Acceptance Criteria:**
- [ ] Given um endpoint `/api/admin/crawler/eta`, when consultado, then retorna `{"current_coverage_pct": X, "milestones": [{"pct": 50, "eta_date": "2026-MM-DD", "days_remaining": N, "rate_used": "<3d|7d|14d>"}, ...]}`.
- [ ] Given o cálculo, when calcula `rate_3d` (novos/dia rolling 3 dias), when `rate_3d > 0` then usa para ETA; senão usa `rate_7d`; senão `rate_14d`; senão `"insufficient_data"`.
- [ ] Given `(target_count - current_count) / rate`, when divisão, then arredonda para cima (`ceil`) e adiciona à data actual.
- [ ] Given o admin UI, when carrega, then tem 3 cards grandes "50% em N dias / 80% em N dias / 100% em N dias" + tooltip explica qual ritmo está a usar.
- [ ] Given uma run em que o ritmo for >25k/dia sustained, when actualiza, then o ETA reflecte (vai descendo).
- [ ] Given uma run em que o ritmo for <5k/dia, when actualiza, then UI mostra warning vermelho "ritmo muito baixo".
- [ ] Given tests, then cobrem: rate fallback (3d → 7d → 14d → insufficient); aritmética com casos de borda (current >target).

**Complexity:** M
**Dependencies:** 1.0 (universo correcto para calcular `target_count`)
**Refs:** FR-C2, MA-6 (validate-prd, movido para Fase 1)

---

### Story 3.3: Alerta healthchecks.io ritmo <50% mediana 7d

**As a** operador, **I want** push notification (via healthchecks.io) quando o ritmo cai >50% da mediana 7d, **so that** apanho problemas antes de virarem crítico (como o drop 13→15 maio).

**Acceptance Criteria:**
- [ ] Given um cron novo `togga-rate-check` (cada hora), when corre, then calcula `rate_24h` (novos últimos 24h) e `rate_7d_median`.
- [ ] Given `rate_24h < rate_7d_median * 0.5` E `rate_7d_median > 1000`, when ambas satisfeitas, then envia ping fail para `HC_PING_RATE_DROP_URL` (env).
- [ ] Given a condição não é satisfeita, when corre, then envia ping success.
- [ ] Given o healthchecks.io configurado, when fail recebido, then envia push notification para canal do Pedro.
- [ ] Given o admin UI, when carrega, then tem widget "ritmo 24h: X (mediana 7d: Y) — Z%" com cor verde/amber/vermelho conforme `pct = rate_24h/rate_7d_median`.
- [ ] Given o cron, then o threshold (0.5) é configurável via env `RATE_DROP_THRESHOLD`.

**Complexity:** S
**Dependencies:** 1.0 (cálculo robusto requer universo correcto, mas threshold simples não)
**Refs:** FR-C3, MI-3 (validate-prd)

---

### Story 3.4: Medir latência publicação→DB (p95)

**As a** operador, **I want** saber quanto tempo passa entre o DGSI publicar um acórdão e ele aparecer na nossa DB, **so that** valido NFR-1 (<24h p95) e detecto regressões.

**Acceptance Criteria:**
- [ ] Given o spider, when processa um acórdão, then captura `dgsi_published_at` (do `data_sessao` se ausente, ou de meta-tag se existir).
- [ ] Given a tabela `acordaos`, when migration aplica, then ganha coluna `ingestion_lag_seconds INT NULL` (calculado em INSERT como `EXTRACT(EPOCH FROM (now() - data_sessao::timestamp))::INT`).
- [ ] Given a coluna calculada para acórdãos novos (não retroactivo), when query do admin, then é `SELECT PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY ingestion_lag_seconds) FROM acordaos WHERE created_at > NOW() - INTERVAL '7 days' AND ingestion_lag_seconds IS NOT NULL`.
- [ ] Given um endpoint `/api/admin/crawler/freshness`, when consultado, then retorna `{"p50_hours": X, "p95_hours": Y, "p99_hours": Z, "sample_size": N, "window_days": 7}`.
- [ ] Given o admin UI, when carrega, then tem widget "Latência publicação→DB: p95=Xh / target <24h" com cor verde/vermelho.
- [ ] Given backfill mode (não delta), when ingest, then NÃO regista lag (porque backfill apanha acórdãos antigos, lag artificial alto não é útil). Só regista quando `mode='delta'`.
- [ ] Given tests, then cobrem: cálculo lag; filtragem por mode; aggregação p95.

**Complexity:** L
**Dependencies:** 1.1 (mode definido), 1.0 (universe data)
**Refs:** NFR-1, MI-6 (validate-prd)

---

## Epic 4 — Limpeza estrutural e segurança operacional

> Eliminar duplicação, definir comportamento autoritativo de `full_pass`, monitorizar runs improdutivos, e garantir rollback rápido.

---

### Story 4.1: `daily-update` e `overnight` com responsabilidades disjuntas

**As a** dev, **I want** `daily-update` cobrir só publicações recentes (últimos 7 dias) e `overnight` só backfill histórico, **so that** eliminamos a duplicação que consome slots inúteis.

**Acceptance Criteria:**
- [ ] Given `/opt/togga/scripts/daily-update.sh`, when refactor, then chama `scrapy crawl <tribunal> -a delta_days=7` (limita scan aos últimos 7 dias de publicações) para cada tribunal.
- [ ] Given `base_spider.py`, when aceita arg `delta_days`, then no fim do scan trunca o cursor para `MIN(start_seen_in_last_N_days)`.
- [ ] Given `/opt/togga/scripts/overnight-crawl.sh`, when refactor, then explicitamente exclui acórdãos com `data_sessao > NOW() - INTERVAL '7 days'` do scope (deixa o daily-update cobrir).
- [ ] Given um run de cada cron, when logado, then o output inclui `=== mode: daily-update | overnight ===` na 1ª linha.
- [ ] Given um overlap acidental (mesmo acórdão apanhado por ambos), when acontece, then pipeline normaliza (dedup), mas log warns para detectarmos o caso.
- [ ] Given tests, then cobrem: daily-update só apanha últimos 7 dias; overnight só apanha >7 dias atrás.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-B1

---

### Story 4.2: `full_pass` autoritativo (DB-driven, 2 runs consecutivos)

**As a** dev, **I want** `full_pass` ser TRUE só após 2 runs consecutivos com `inserts_new=0` e `last_start ≥ estimated_universe_size`, **so that** evitamos falsos positivos quando spider termina por timeout.

**Acceptance Criteria:**
- [ ] Given `base_spider.py` no fim de cada run, when calcula `full_pass`, then query é `last_start >= estimated_universe_size` E `inserts_new=0` no run actual E `inserts_new=0` no run anterior (`crawl_run_stats` ORDER BY started_at DESC LIMIT 1 OFFSET 1).
- [ ] Given runs <2 disponíveis (e.g. primeira run após reset), when calcula, then `full_pass=False` (precisa de 2 runs para confiar).
- [ ] Given `crawl_cursor.last_completed_full_pass_at` é actualizado, when condição satisfeita, then com timestamp do run actual.
- [ ] Given um run aborted (closespider timeout / SIGTERM), when `inserts_new` ainda assim foi 0, then NÃO conta para a sequência de 2 (porque run incompleto).
- [ ] Given column nova `crawl_cursor.consecutive_zero_inserts INT DEFAULT 0`, when migration aplica, then tracks contador. Reset a 0 quando `inserts_new > 0`. Incrementa quando `inserts_new=0` num run completo.
- [ ] Given `consecutive_zero_inserts >= 2` E `last_start >= estimated_universe_size`, when condição satisfeita, then `full_pass = TRUE`.
- [ ] Given tests, then cobrem: 1 zero não dispara; 2 zeros disparam; reset por inserção; aborted run não conta.

**Complexity:** M
**Dependencies:** 1.0 (estimated_universe_size)
**Refs:** FR-A4, MI-5 (validate-prd)

---

### Story 4.3: Watchdog para spiders em re-scan inútil

**As a** operador, **I want** ser avisado quando um spider está claramente em re-scan inútil (`pct_util < 10%`) por ≥3 runs consecutivos, **so that** ajusto manualmente antes do desperdício se acumular.

**Acceptance Criteria:**
- [ ] Given um script `crawler/scripts/watchdog_rescan.py`, when corrido (cron a cada 4h), then identifica spiders com `pct_util < 0.10` em ≥3 runs consecutivos das últimas 12h.
- [ ] Given a detecção, when match, then marca em `crawl_cursor.rescan_watchdog_flag = TRUE` + `rescan_watchdog_since` timestamp + envia push notification ao operador.
- [ ] Given o admin UI, when carrega, then spiders com flag têm banner amarelo "⚠️ watchdog: re-scan inútil há N runs".
- [ ] Given o operador pode dismissar via UI (`POST /admin/crawler/<tribunal>/dismiss-watchdog`), when actuado, then flag reset.
- [ ] Given um spider em re-scan E ainda está activo a correr, when watchdog quer terminar, then **termination strategy explícita** (MA-3):
  - Envia SIGTERM ao processo após o batch atual finalizar (não a meio).
  - Espera até 60s pelo cursor commit (`crawl_cursor.last_start = X` deve estar persistido).
  - Se passa 60s sem commit clean, hard-kill com SIGKILL + log error "rescan_watchdog: hard_kill_after_60s".
- [ ] Given o handling de SIGTERM no `base_spider.py`, when received, then activa flag interna `_graceful_shutdown=True` que faz o spider parar de pedir URLs novas mas processa as pending.
- [ ] Given tests, then cobrem: detecção (mock data com 3 runs <10%); termination graceful; hard kill após 60s; dismiss reset.

**Complexity:** L
**Dependencies:** 3.1 (`pct_util` calculado)
**Refs:** FR-B2, MA-3 (validate-prd)

---

### Story 4.4: Feature flag `DELTA_ONLY_ENABLED` + rollback rápido

**As a** dev, **I want** poder desligar o delta-only em <1min sem redeploy, **so that** posso recuperar de regressões de freshness sem downtime do crawler.

**Acceptance Criteria:**
- [ ] Given env `DELTA_ONLY_ENABLED`, when não definida ou `=1`, then delta-only activo. Quando `=0`, todos os spiders ficam em backfill clássico (cursor = last_start).
- [ ] Given um script `scripts/disable-delta-only.sh`, when corrido, then faz `docker compose exec api sh -c 'export DELTA_ONLY_ENABLED=0'` (ou edit do `.env` + restart api+crawler).
- [ ] Given o script, when corrido, então preserva `max_start_seen_in_db` em cada `crawl_cursor` (para retomar delta-only depois sem perder publicações já apanhadas).
- [ ] Given um script complementar `scripts/enable-delta-only.sh`, when corrido, then reverte (volta a `DELTA_ONLY_ENABLED=1`).
- [ ] Given o admin UI, when env actual é `DELTA_ONLY_ENABLED=0`, then banner vermelho "⚠️ Delta-only mode disabled — todos spiders em backfill clássico" no topo.
- [ ] Given tests, then cobrem: spider respeita o flag; rollback preserva `max_start_seen_in_db`; banner aparece.
- [ ] Given documentação em `docs/runbook-delta-only.md`, then explica quando usar rollback, comandos exactos, como verificar.

**Complexity:** M
**Dependencies:** 1.1 (delta-only implementado)
**Refs:** BL-2 (validate-prd)

---

### Story 4.5: Monthly full re-scan (failsafe contra delta-only stale)

**As a** dev, **I want** todos os spiders fazerem 1 full re-scan completo por mês (ignorando delta-only), **so that** apanho publicações antigas que o DGSI possa ter re-publicado/editado e que delta-only iria perder.

**Acceptance Criteria:**
- [ ] Given um cron novo `togga-monthly-full-rescan` (1º dia do mês, 02h00), when corre, then chama `scripts/monthly-full-rescan.sh`.
- [ ] Given `monthly-full-rescan.sh`, when corre, then itera por todos os 11 tribunais com `DELTA_ONLY_ENABLED=0` no env local (apenas para este run; não persiste).
- [ ] Given cada spider corre com cursor = 1 (full pass), when ingest, then qualquer item encontrado é tratado como novo descoberto (não como re-scan no-op).
- [ ] Given um item com mudança de conteúdo (`updates_changed`), when detectado, then é flagged em `acordaos.last_changed_in_rescan = NOW()`.
- [ ] Given um item novo durante rescan mensal, when detectado, then é INSERT normal (publicação antiga re-descoberta).
- [ ] Given o relatório final do rescan mensal, when log, then sumariza `total_scanned, inserts_new_recovered, updates_changed_detected`.
- [ ] Given o admin UI, when carrega, then mostra "Última rescan mensal: 2026-MM-DD, recuperou N acórdãos antigos".
- [ ] Given tests, then cobrem: env override só dura para esse run; rescan apanha items que delta-only ignoraria; lock dedicado para não colidir com overnight.

**Complexity:** M
**Dependencies:** 4.4 (env flag funciona como override)
**Refs:** MA-5 (validate-prd), §10 risk #1

---

## Sumário de complexidade por epic

| Epic | Stories | S | M | L | XL | Estimativa |
|---|---|---|---|---|---|---|
| 1. Foco automático | 4 | 0 | 2 | 2 | 0 | 4–6 dias |
| 2. TC oficial backfill | 3 | 1 | 2 | 0 | 0 | 2 dias |
| 3. Observabilidade | 4 | 1 | 2 | 1 | 0 | 3–4 dias |
| 4. Limpeza + segurança | 5 | 0 | 3 | 2 | 0 | 4–5 dias |
| **Total** | **16** | **2** | **9** | **5** | **0** | **13–17 dias** |

---

## Cobertura PRD → Stories

| FR / NFR | Story(ies) | Nota |
|---|---|---|
| FR-A1 (delta-only) | 1.1 | Algoritmo completo + flag |
| FR-A2 (FOCUS_TRIBUNAIS) | 1.2 | Python helper + override env |
| FR-A3 (TC backfill one-shot) | 2.1, 2.2 | Endpoint + idempotency + lock |
| FR-A4 (full_pass DB-driven) | 4.2 | 2 runs consecutivos + universe-aware |
| FR-B1 (disjuntar overnight/daily) | 4.1 | delta_days flag no spider |
| FR-B2 (watchdog) | 4.3 | Termination strategy explícita |
| FR-C1 (% útil) | 3.1 | View materializada + UI |
| FR-C2 (ETA dinâmico) | 3.2 | Rolling rates fallback |
| FR-C3 (alerta healthchecks) | 3.3 | Hourly check + threshold env |
| FR-D1 (TC year_min/year_max) | 2.1 | (já no spider, expõe via endpoint) |
| FR-D2 (TC dedup) | 2.2 | dedup (tribunal, processo, data_sessao) |
| FR-D3 (TC pass 2 descritores) | 2.3 | Chain após completion |
| NFR-1 (freshness <24h p95) | 3.4 | Medição + admin widget |
| NFR-7 (admin TTFB <2s) | 3.1, 3.2 | View materializada |
| NFR-8 (tests <120s) | todas | (constraint, não story) |
| BL-1 (algoritmo delta-only) | 1.1 | Resolvido no PRD edit |
| BL-2 (rollback Fase 1) | 4.4 | Feature flag + script |
| MA-2 (`estimated_universe_size`) | 1.0 | Nova foundation story |
| MA-3 (watchdog termination) | 4.3 | AC explícito |
| MA-4 (tests <120s) | (PRD edit) | NFR-8 bumpado |
| MA-5 (monthly full re-scan) | 4.5 | Nova story Epic 4 |
| MA-6 (ETA cedo) | 3.2 | Movido para Fase 1 |
| MI-3 (alerta janela) | 3.3 | AC "rolling 7d mediana" |
| MI-4 (auth + idempotency) | 2.1, 2.2 | AC explícito |
| MI-5 (2 runs consecutivos) | 4.2 | AC explícito |
| MI-6 (latência publicação→DB) | 3.4 | Nova story Epic 3 |

**100% dos FRs e NFRs do PRD têm ≥1 story que os endereça.** Todos os gaps identificados pelo validate-prd foram fechados.

---

## Próximos passos

1. **Fase 0 (não-código, 30min):** Pedro autoriza, eu corro:
   - `FOCUS_TRIBUNAIS="sta trl"` no cron `togga-overnight`.
   - Disparar `scrapy crawl tc_official -a year_min=1999 -a year_max=2025` num one-shot.
2. **Fase 1 dev (Epic 1 + Story 3.2 + Story 4.2):**
   - Ordem: 1.0 → 4.2 → 1.1 → 1.2 → 1.3 → 3.2.
   - Marco: ritmo sustentado ≥ 15k/dia (50% target) em rolling 3 dias.
3. **Fase 2 dev (Epic 2):** depois de Fase 1 verde. 1–2 dias.
4. **Fase 3 dev (Stories 3.1, 3.3, 3.4):** 3–4 dias.
5. **Fase 4 dev (Epic 4 - 4.1, 4.3, 4.4, 4.5):** 4–5 dias.

Decisão para Pedro: queres que dispare a **Fase 0 quick-win** agora (correr 2 comandos no servidor) ou preferes que comecemos directamente pelo dev da Story 1.0?

---

## Epic 5 — Pós-rollout: bugs descobertos no /admin/crawler em prod (2026-05-16)

Após entrega das Stories 1.x + 2.x + 3.1 + 4.4, a UI de `/admin/crawler` revelou comportamentos que não foram apanhados pelos testes locais. Documentadas aqui com evidência real para hotfix.

### Story 5.1: Cobertura TC inflada a 121.1% — universo só DGSI, db_count inclui ambas as fontes

**As a** operador, **I want** ver a cobertura real do TC contando o universo do `tribunalconstitucional.pt`, **so that** a métrica reflecte o gap fechado pelo backfill 1999-2025 em vez de mostrar valores irreais >100%.

**Evidência (UI 2026-05-16 08:19):**
- TC `DB`: 7398 (5582 DGSI + 1816 tc_official)
- TC `Universo DGSI`: 6107
- TC `Cobertura`: 121.1% ❌ (deveria ser ~70% considerando que tc_official tem ~3500 acórdãos no site oficial)
- Causa: `crawl_cursor.estimated_universe_size` em Story 1.0 é único por tribunal, mas a Story 1.0 só faz probe HTTP ao índice DGSI — nunca contou o universo do tc_official.

**Acceptance Criteria:**
- [ ] Given o tribunal TC, when `discover_universe.py` corre, then também probe o site oficial (`acordaosv22.tribunalconstitucional.pt`) para descobrir o número total de acórdãos.
- [ ] Given dois sources distintos, when o universo é guardado, then a tabela `crawl_cursor` ganha um novo schema OU é introduzida uma tabela `tribunal_source_universe (tribunal, source, universe_size, updated_at)` que separa por fonte.
- [ ] Given o endpoint `/admin/crawler-status`, when calcula `coverage_pct`, then soma universos de todos os sources do tribunal antes de dividir pelo `db_count`. Coverage ≤ 100% para o TC.
- [ ] Given tribunais com só uma source (DGSI), then continuam a funcionar sem alterações de comportamento.
- [ ] Given testes, then cobrem: (a) tc_official universe é descoberto e persistido; (b) coverage do TC com 1816+5582 = 7398 / (3500+6107) = 77% (números aprox.); (c) outros tribunais não regridem.

**Complexity:** M
**Dependencies:** 1.0 (estimated_universe_size já existe), 2.x (backfill TC já popula DB)
**Refs:** Evidência empírica /admin/crawler 2026-05-16

---

### Story 5.2: TCON cursor=1 em modo delta com 949 inúteis na última run — investigar regressão do cursor

**As a** dev, **I want** confirmar que o cursor de spiders em delta-mode não regride para o início, **so that** o delta-only entrega o ganho prometido em vez de fazer full scan disfarçado.

**Evidência (UI 2026-05-16 08:19):**
- TCON: cobertura 97.9%, modo `delta` (badge azul), **cursor=1**
- TCON `Inúteis` na última run: **949** (de 1209 total na DB)
- Comportamento esperado: cursor_start = max(0, last_start - 500) ≈ ~709, com ~500 noops máx (lookback buffer)
- Comportamento observado: cursor=1 e 949 noops → spider fez full scan

**Hipótese:** o `_max_start_seen = max(self._max_start_seen, prev_last_start)` em `base_spider._persist_cursor` está a preservar `last_start` correctamente — mas se a run anterior já tinha persistido `last_start=1` (por bug, watchdog kill, ou outra razão), todos os deltas seguintes arrancam de cursor=1.

**Acceptance Criteria:**
- [ ] Given uma sessão de investigação, when leio `crawl_cursor` para TCON, then identifico se `last_start=1` foi escrito hoje e qual a run que o causou (via `last_run_started_at`).
- [ ] Given o ficheiro `togga_crawler/spiders/base_spider.py` + função `compute_full_pass_decision`, then identifico se há caminho de código onde `new_start` é overwritten para `1` apesar de `prev_last_start` ser > 1 (regressão ilegal).
- [ ] Given a investigação confirmar regressão, when é aplicado fix, then o cursor nunca pode descer (`new_start = max(...)` é robusto a todos os casos: 0 items, partial scan, watchdog kill).
- [ ] Given testes novos, then cobrem: (a) spider arranca com cursor_start=N (delta lookback), faz 0 items, persiste cursor=N (não 1); (b) spider arranca com cursor_start=N, watchdog kill após 10 items vistos, persiste cursor=`max(N, max_seen)`.
- [ ] Given após fix, when TCON corre próxima vez, then `last_start` sobe para ~1209 e `inúteis` cai a <500.

**Complexity:** L (investigação + fix + tests reproduz state)
**Dependencies:** 1.1 (delta-only mode implementado)
**Refs:** Evidência empírica /admin/crawler 2026-05-16; investigar se afecta TRG, TRP (outros com cobertura alta).

---

### Story 5.3: % útil 7d na UI vs % útil diário — clarificar a métrica exibida

**As a** operador, **I want** entender exactamente que janela é mostrada na coluna "Útil 7d" e ter alternativa para ver o trend diário, **so that** não interpreto mal o impacto de mudanças recentes (ex.: deploy de delta-only) como sendo menor do que é.

**Evidência (UI 2026-05-16 08:19 vs SQL):**
- UI "Útil 7d" para STJ: **24%** (média ponderada 7d)
- pct_util diário ontem (2026-05-15): 7.8%
- pct_util diário hoje (2026-05-16): 43.9%
- A média 7d esconde o salto recente. Operador olha para 24% e não vê que o sistema melhorou.

**Acceptance Criteria:**
- [ ] Given a coluna "Útil 7d", when o operador hover na célula, then o tooltip mostra adicionalmente: `Hoje: X%`, `Ontem: Y%`, `Há 7 dias: Z%` para contexto temporal.
- [ ] Given a sparkline, when há um salto >10pp entre dias adjacentes, then o segmento é desenhado mais espesso ou com indicador visual (★ ou highlight).
- [ ] Given os testes, then cobrem: (a) tooltip renderiza com os 3 dias correctos; (b) sparkline destaca delta grande.

**Complexity:** S
**Dependencies:** 3.1 (sparkline já existe)
**Refs:** Evidência empírica 2026-05-16; feedback honesto do Pedro sobre interpretação enganosa.

---

### Story 5.4: 18 watchdog kills hoje — investigado, é capacity issue durante TC backfill

**As a** operador, **I want** entender por que 18 spiders foram mortos pelo watchdog hoje (vs. 0-2/dia em runs normais), **so that** decido se é regressão do delta-only ou tuning normal de timeouts.

**Evidência (UI 2026-05-16 08:19):**
- Card "Watchdog kills (hoje)": **18**
- Baseline esperada (do PRD): 0-2/dia em runs saudáveis.

**Investigação 2026-05-16 (resultado):**

Breakdown dos 18 kills por spider:
- TCAS: 4 (stalled 279-281min!)
- TRP, TRL, TRE, TRC, TCAN, STJ, STA: 2 cada (stalled 10min)

Padrão temporal: **todos concentrados entre 00:00-01:00 UTC**, exactamente durante o **TC backfill 1999-2025** que correu 23:25-00:54 (1h29min). Os 4 kills de TCAS com 279min stall sugerem que a coluna `updated_at` ficou congelada porque o spider arrancou, fez 1-2 saves de cursor, e parou de progredir.

**Root cause:** capacity issue. O overnight crawl 22h:00 lançou 11 spiders em paralelo (4 slots) AO MESMO TEMPO que o TC backfill estava no peak. DGSI e DB ficaram saturados → spiders DGSI fizeram requests muito lentos → cursor parou de avançar → watchdog matou após 10 min.

**Conclusão:** não é bug nem regressão do delta-only. É concurrency. Validação no próximo overnight (00:00 UTC amanhã, sem TC backfill activo) — esperado voltar a 0-2 kills/dia.

**Acceptance Criteria (marcados após investigação):**
- [x] Identificar spiders mortos e correlação temporal — concentrados em 00:00-01:00 UTC durante TC backfill.
- [x] Confirmar que não é regressão do delta-only — Story 5.2 (cursor_start) foi merge só após estes kills; runs delta-mode não foram afectadas.
- [x] Identificar root cause: capacity contention TC backfill ↔ overnight DGSI.
- [ ] Validar baseline volta a 0-2/dia no próximo overnight (testar quando deploy 5.2 estiver em prod e sem TC backfill activo).

**Story de follow-up (registada como 5.5):** TC backfill deve adquirir lock exclusivo dos slots overnight enquanto corre, OU correr em janela horária separada.

**Complexity:** M (investigation done; remediation em 5.5)
**Dependencies:** 4.3 (watchdog implementado)
**Refs:** Evidência empírica 2026-05-16.

---

### Story 5.5: TC backfill scheduling exclusive vs overnight crawl

**As a** operador, **I want** o TC backfill 1999-2025 não correr em concorrência com o overnight crawl, **so that** os 11 spiders DGSI não ficam mortos pelo watchdog por saturação de DGSI/DB.

**Acceptance Criteria:**
- [ ] Given o worker `scripts/tc-backfill-worker.sh`, when arranca um job, then verifica se há container `togga-overnight-*` activo; se sim, exit silenciosamente (próximo tick a cada 5min tenta de novo).
- [ ] Given o cron `togga-tc-backfill-worker` (5 min), when tenta apanhar job mas overnight está activo, then log info "skipped: overnight running".
- [ ] Given documentação, then `docs/docs/deploy/runbook-tc-backfill.md` explica que TC backfill agendado roda automaticamente entre 02h-05h UTC (após overnight, antes de daily-update).
- [ ] Given a alternativa de scheduling: cron do worker passa a `*/5 2-5 * * *` (apenas 02-05 UTC) em vez de `*/5 * * * *`. Operadores podem disparar manualmente em qualquer momento.
- [ ] Given tests, then cobrem: worker detecta overnight container e exits; cron expression valida.

**Complexity:** S
**Dependencies:** 2.1, 2.2 (TC backfill worker)
**Refs:** Investigação Story 5.4 — 2026-05-16.

---

### Tabela de prioridade Epic 5

| Story | Severidade | Complexity | Bloqueia |
|---|---|---|---|
| 5.1 (TC coverage 121%) | major (métrica errada visível) | M | Comunicação interna sobre cobertura |
| 5.2 (TCON cursor=1) | major (delta-only não entrega ganho prometido) | L | Validação do PRD em prod |
| 5.3 (% útil tooltip) | minor (UX) | S | Decisões baseadas em dashboard |
| 5.4 (watchdog 18) | major (regressão potencial) | M | Estabilidade overnight |

**Sugestão de ordem:** 5.1 (rápido, alto impacto) → 5.2 (validar tese central do PRD) → 5.4 (descartar regressão) → 5.3 (polish).
