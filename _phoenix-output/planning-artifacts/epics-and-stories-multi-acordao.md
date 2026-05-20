# Epics & Stories — Togga Multi-Acórdão por Processo

> Decomposição implementacional do PRD `prd-togga-multi-acordao.md`
> v1.1. Cada story tem AC concretos, complexity (S/M/L/XL),
> dependencies, refs e files-to-touch. Linus (dev) implementa em
> sequência ditada pelas Phases §11 do PRD.

**Versão:** 1.0
**Data:** 2026-05-20
**Origem:** PRD validado v1.1 (party-mode + validate-prd round 1 + edit
+ validate-prd round 2). 0 BL, 0 MA remanescentes.
**Pace:** agressivo — implementação total **hoje** (autorização do PO).

---

## Sumário de complexidade

| Epic | Stories | S | M | L | XL | Total |
|---|---:|---:|---:|---:|---:|---|
| 1 — Data-Loss Audit | 3 | 0 | 2 | 1 | 0 | M+M+L |
| 2 — Migration Schema | 4 | 1 | 2 | 1 | 0 | S+M+M+L |
| 3 — Pipeline UPSERT | 4 | 1 | 2 | 1 | 0 | S+M+M+L |
| 4 — Frontend List View | 4 | 1 | 2 | 1 | 0 | S+M+M+L |
| 5 — Meilisearch Re-Index | 3 | 0 | 2 | 1 | 0 | M+M+L |
| 6 — Re-Crawl | 3 | 1 | 1 | 1 | 0 | S+M+L |
| 7 — Monitoring | 3 | 2 | 1 | 0 | 0 | S+S+M |
| **Total** | **24** | **6** | **12** | **6** | **0** | — |

Nenhum XL = scope manejável em 1 dia se executado sequencialmente sem
bloqueios. Critical path = Epic 1 → 2 → 3 → 6 → 7. Epics 4, 5 paralelizáveis.

---

## Epic 1 — Data-Loss Audit (gating, P0)

> Quantificar %distinct cross-tribunal antes de migrar. **Phase 1**.

### Story 1.1: Build `data_loss_audit.py` com Wilson 95% CI

**As a** dev, **I want** um script que amostra N=200 URLs por (tribunal,
source), fetcha, parseia, compara com DB e classifica SAME/DISTINCT/SKIPPED,
**so that** Grace pode decidir scope de migration data-driven.

**Acceptance Criteria:**
- [ ] `crawler/scripts/data_loss_audit.py` aceita args `--n=200`,
  `--seed=42`, `--output=path.md`.
- [ ] Para cada (tribunal, source) com URLs missing files
  existentes em `/tmp/{tribunal}_missing*.txt`: lê o file, amostra
  N URLs random.seed(seed).
- [ ] Para cada URL: fetch (com delay 1.5s TC / 1s DGSI), parse via
  parsers correspondente (`parse_acordao` para DGSI, `parse_tc_acordao`
  para tc_official), classifica:
  - `SAME`: n_doc igual, data igual, len ratio > 0.9
  - `DISTINCT`: qualquer um difere
  - `SKIPPED`: fetch/parse fail
- [ ] Calcula Wilson 95% CI sobre `%distinct = distinct / (distinct +
  same)` (excluindo skipped do denominador).
- [ ] Output table no relatório: `tribunal | source | n_samples |
  %distinct | %same | %skipped | wilson_lower | wilson_upper`.
- [ ] Caso %skipped > 30% num (tribunal, source), logga warning e
  marca decisão como "RE-RUN NEEDED" para esse tribunal.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-A1, FR-A2, FR-A4
**Files:** `crawler/scripts/data_loss_audit.py` (novo)

---

### Story 1.2: Generate cross-tribunal audit report

**As a** PM, **I want** correr o audit para os 12 (tribunal, source) e
ter um relatório consolidado, **so that** posso ler num sítio só.

**Acceptance Criteria:**
- [ ] Output em `_phoenix-output/studies/data-loss-audit-2026-05-20.md`.
- [ ] Header: data, seed, total samples processados, wall time.
- [ ] Tabela principal com 12 rows + Wilson intervals.
- [ ] Recomendação data-driven por tribunal: `defer | cross-tribunal-low |
  urgent-migration` baseado em FR-A3 thresholds (Wilson upper bound).
- [ ] Estimate wall-time de re-crawl por tribunal recomendado para
  migration (rows × 2.5s × concurrent_safe).

**Complexity:** M
**Dependencies:** Story 1.1
**Refs:** FR-A2, FR-A3, Story 3 (Grace)
**Files:** `_phoenix-output/studies/data-loss-audit-2026-05-20.md`

---

### Story 1.3: Decision document scope da migration

**As a** PM, **I want** ratificar a decisão de scope baseado em 1.2,
**so that** epics 2-7 sabem qual scope executar (TC-only vs cross-tribunal).

**Acceptance Criteria:**
- [ ] Documento `_phoenix-output/studies/migration-scope-decision-2026-05-20.md`
  com decisão final assinada.
- [ ] Lista tribunais classificados em 3 buckets (FR-A3).
- [ ] Estimate cumulativo de wall-time post-migration por bucket.
- [ ] Trigger: se decisão = "defer DGSI", Epic 6 Story 6.2 fica
  parked. Se decisão = "cross-tribunal-low", Story 6.2 agendada para
  semanas seguintes. Se "urgent", Story 6.2 in-line com Story 6.1.

**Complexity:** L (decision making, alignment)
**Dependencies:** Story 1.2
**Refs:** FR-A3
**Files:** novo doc

---

## Epic 2 — Migration Schema (P0)

> Trocar UNIQUE `(tribunal, processo)` → `(tribunal, source, url_original)`
> sob load. **Phase 2**.

### Story 2.1: Pre-check SELECT defensivo

**As a** dev, **I want** confirmar que não há duplicates em
(tribunal, source, url_original) antes de aplicar migration, **so that**
não corro o risco de migration abortar a meio.

**Acceptance Criteria:**
- [ ] Script `db/scripts/precheck_unique_url.sql` corre:
  `SELECT tribunal, source, url_original, COUNT(*) FROM acordaos
  GROUP BY 1,2,3 HAVING COUNT(*) > 1;`
- [ ] Output esperado: 0 rows. Logged.
- [ ] Caso > 0, abort migration e dispara Story 2.4 (dedup).

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-B4
**Files:** `db/scripts/precheck_unique_url.sql` (novo)

---

### Story 2.2: Migration 023 — CREATE INDEX CONCURRENTLY + ATTACH

**As a** dev, **I want** aplicar a migration com lock mínimo, **so
that** não causo downtime durante a janela CON-8.

**Acceptance Criteria:**
- [ ] `db/migrations/023_unique_url_original.notxn.sql` criado com:
  ```sql
  SET lock_timeout = '120s';
  ALTER TABLE acordaos DROP CONSTRAINT IF EXISTS acordaos_tribunal_processo_key;
  CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS
    acordaos_tribunal_source_url_uniq_idx
    ON acordaos (tribunal, source, url_original);
  ALTER TABLE acordaos ADD CONSTRAINT acordaos_tribunal_source_url_key
    UNIQUE USING INDEX acordaos_tribunal_source_url_uniq_idx;
  ```
- [ ] `scripts/deploy.sh` aprende a tratar suffix `.notxn.sql` (apply
  fora de transaction).
- [ ] Pre-check Story 2.1 corre primeiro como gate.
- [ ] Wall time da migration ≤ 2min em prod.
- [ ] Logged: timestamp, antes/depois constraint name, index size.
- [ ] Post-validation: `\d acordaos` mostra nova constraint e velha
  ausente.

**Complexity:** M
**Dependencies:** Story 2.1
**Refs:** FR-B1, FR-B2, NFR-2
**Files:** `db/migrations/023_unique_url_original.notxn.sql`,
`scripts/deploy.sh`

---

### Story 2.3: Rollback SQL + test em snapshot

**As a** dev oncall, **I want** SQL rollback testado, **so that** se
algo correr mal sei como reverter dentro da janela.

**Acceptance Criteria:**
- [ ] `db/migrations/023_rollback.sql` criado com SQL inverso
  + warning "one-way after pipeline v2".
- [ ] Test em snapshot de prod (`db/test-snapshot.dump` ou similar):
  apply 023 → rollback → confirma schema idêntico ao pre-migration.
- [ ] Runbook em `_phoenix-output/runbooks/multi-acordao-rollback.md`
  com steps + decisão tree (rollback ou forward-fix).

**Complexity:** M
**Dependencies:** Story 2.2
**Refs:** FR-B3
**Files:** `db/migrations/023_rollback.sql`, runbook

---

### Story 2.4: Dedup script (conditional)

**As a** dev, **I want** script para limpar duplicates se Story 2.1
falha, **so that** migration pode prosseguir.

**Acceptance Criteria:**
- [ ] `db/scripts/dedup_url_original.sql` identifica duplicates,
  soft-deleta losers (mantém MAX(id)), logga cada delete.
- [ ] Safety: aborta se total dups > 1% do total rows (sanity check —
  algo está MUITO errado).
- [ ] Manual review step: SELECT lista os top 100 dups antes de DELETE.
- [ ] Idempotente.

**Complexity:** L (edge case handling)
**Dependencies:** Story 2.1 (conditional)
**Refs:** FR-B5
**Files:** `db/scripts/dedup_url_original.sql` (novo)

---

## Epic 3 — Pipeline UPSERT (P0)

> Feature flag pipeline com revert instantâneo. **Phase 3**.

### Story 3.1: Feature flag `PIPELINE_CONFLICT_KEY` em pipelines.py

**As a** dev, **I want** env var que escolhe entre old e new ON
CONFLICT key, **so that** posso fazer flip sem rebuild.

**Acceptance Criteria:**
- [ ] `crawler/togga_crawler/pipelines.py` lê `PIPELINE_CONFLICT_KEY`
  (default `v1`).
- [ ] v1 → SQL com `ON CONFLICT (tribunal, processo)`.
- [ ] v2 → SQL com `ON CONFLICT (tribunal, source, url_original)`.
- [ ] Comportamento content-preserving (CASE longest-wins,
  COALESCE scalars) preservado em ambos.
- [ ] Log linha "PostgresPipeline using conflict_key=v1|v2" no
  startup.

**Complexity:** M
**Dependencies:** Nenhuma (pode preparar antes de Epic 2)
**Refs:** FR-C1, FR-C2
**Files:** `crawler/togga_crawler/pipelines.py`

---

### Story 3.2: Unit tests pipeline v2

**As a** dev, **I want** testes que confirmam v2 cria múltiplos rows e
preserva content, **so that** sei que está correcto antes de deploy.

**Acceptance Criteria:**
- [ ] `crawler/tests/test_pipelines.py` (criar se não existe) com
  fixtures: 2 items com mesmo (tribunal, processo), diferente url_original.
- [ ] Test 1: insert ambos com `PIPELINE_CONFLICT_KEY=v2` → 2 rows
  distinct em DB (count = 2).
- [ ] Test 2: re-insert mesmo `(tribunal, source, url_original)` faz
  UPDATE (count = 2, mas hash_conteudo updated).
- [ ] Test 3: content-preserving — insert v2 com texto curto sobre
  texto longo NÃO overwrites (longest-wins).
- [ ] CI green.

**Complexity:** M
**Dependencies:** Story 3.1
**Refs:** FR-C3, NFR-6
**Files:** `crawler/tests/test_pipelines.py`

---

### Story 3.3: Deploy sequence (7 passos)

**As a** dev oncall, **I want** seguir uma sequência ritualizada para
flip v1→v2 em prod, **so that** posso fazer revert se algo falha.

**Acceptance Criteria:**
- [ ] Runbook `_phoenix-output/runbooks/multi-acordao-pipeline-flip.md`
  com 7 passos:
  1. Confirmar Epic 2 done (migration aplicada)
  2. Build crawler image com Story 3.1 code
  3. Deploy image com `PIPELINE_CONFLICT_KEY=v1` (still legacy)
  4. Smoke test 1 spider run, confirmar inserts/updates normal
  5. Flip env var to `v2` em `docker-compose.prod.yml`
  6. Restart workers (`docker compose restart crawler`)
  7. Monitor 15min via `SELECT inserts_new, updates_changed FROM
     crawl_run_stats ORDER BY started_at DESC LIMIT 5`. Caso degradação
     (error > 5%), revert env var.
- [ ] Runbook executado smoke first em test env.

**Complexity:** L (operational)
**Dependencies:** Story 3.1, 3.2, Epic 2
**Refs:** FR-C4, Story 2 (Linus)
**Files:** runbook

---

### Story 3.4: v1 deprecation (deferred)

**As a** dev, **I want** remover suporte v1 do pipeline 7 dias após v2
estável, **so that** simplifico o código.

**Acceptance Criteria:**
- [ ] PR separado, scheduled +7d post-Story 3.3 deploy.
- [ ] Remove branching code v1/v2; pipeline só faz v2.
- [ ] Tests removed que referenciam v1.

**Complexity:** S (cleanup)
**Dependencies:** Story 3.3 + 7d soak
**Refs:** FR-C5
**Files:** `crawler/togga_crawler/pipelines.py`, tests

---

## Epic 4 — Frontend List View (P1)

> `/processo/{X}` retorna lista de N acórdãos. **Phase 4**.

### Story 4.1: API `/api/processos/{X}` paginated list

**As a** frontend dev, **I want** endpoint que retorna lista de rows
para um processo, **so that** o page pode renderizar N cards.

**Acceptance Criteria:**
- [ ] `api/routers/processos.py` (criar se não existe) com handler
  `GET /api/processos/{processo}`.
- [ ] Retorna `[{id, tribunal, source, n_documento, data_sessao,
  texto_snippet, url_original, primary: bool}]`.
- [ ] Ordenação: `data_sessao DESC NULLS LAST, n_documento DESC`.
- [ ] Paginação `?page=N&per_page=20`.
- [ ] Campo `primary: true` no row com maior data_sessao (tie-break
  por LENGTH(texto_integral)) — para FR-D5 canonical.
- [ ] Caso N=0, retorna 404.
- [ ] `texto_snippet` = primeiros 200 chars de texto_integral.

**Complexity:** M
**Dependencies:** Epic 2 (schema permite múltiplas rows)
**Refs:** FR-D1
**Files:** `api/routers/processos.py`, `api/main.py` (register)

---

### Story 4.2: Next.js page renders cards

**As a** Patricia (user), **I want** ver os acórdãos do processo X
listados com discriminator, **so that** posso escolher qual ler.

**Acceptance Criteria:**
- [ ] `frontend/app/processo/[id]/page.tsx` consume API 4.1.
- [ ] Renderiza N cards conforme mockup FR-D2:
  - Header card: `Acórdão {n_documento}` (ou "—") + data formatada
  - Body: texto_snippet
  - Footer: `[Ver mais →]` linka para `/acordao/{id}`
- [ ] Caso N=1: render minimal (sem header "X acórdãos:").
- [ ] Caso N≥2: render header "Este processo tem N acórdãos:"
- [ ] Paginação simples: botão "Carregar mais" se N>20.
- [ ] Funciona com Next.js 16 RSC pattern.

**Complexity:** M
**Dependencies:** Story 4.1
**Refs:** FR-D2, FR-D3
**Files:** `frontend/app/processo/[id]/page.tsx` (criar/editar)

---

### Story 4.3: SEO canonical link

**As a** SEO, **I want** Google ver o "primary" acórdão como canonical,
**so that** ranking não fragmenta entre N pages.

**Acceptance Criteria:**
- [ ] Page 4.2 inclui `<link rel="canonical" href="/acordao/{primary_id}">`
  no `<head>` (via Next.js `metadata`).
- [ ] Caso N=1, canonical aponta `/processo/{X}` (self).
- [ ] `/acordao/{id}` page já existente NÃO precisa mudança (continua
  canonical para si mesmo).

**Complexity:** S
**Dependencies:** Story 4.1, 4.2
**Refs:** FR-D5
**Files:** `frontend/app/processo/[id]/page.tsx`

---

### Story 4.4: E2E smoke tests

**As a** QA, **I want** tests automatizados que confirmam page 4.2
funciona em ambos cenários, **so that** não regredimos em mudanças
futuras.

**Acceptance Criteria:**
- [ ] Playwright test em `frontend/tests/e2e/processo.spec.ts`:
  - Visit `/processo/1059/04` → expect ≥2 cards.
  - Visit `/processo/{single_acordao}` → expect 1 card, no header.
  - Click "Ver mais →" → navigate to `/acordao/{id}`.
- [ ] CI passa.

**Complexity:** L (Playwright setup if not exists)
**Dependencies:** Story 4.2, Epic 6 Story 6.1 (para ter dados multi-acórdão)
**Refs:** FR-D4, Story 4 (Margaret)
**Files:** `frontend/tests/e2e/processo.spec.ts`

---

## Epic 5 — Meilisearch Re-Index (P1)

> Blue/green swap + delta-sync. **Phase 5**.

### Story 5.1: `meili-reindex.sh` blue/green

**As a** dev, **I want** script que cria index v2 sem tocar no v1
até estar 100% populated, **so that** search continua live durante.

**Acceptance Criteria:**
- [ ] `scripts/meili-reindex.sh` (criar) faz:
  1. Cria index `acordaos_v2` com mesma config do `acordaos` (settings,
     searchable fields).
  2. Populate batch de DB (10k rows/iter, sem lock).
  3. Verifica count v2 = count DB.
  4. Swap alias `acordaos` → `acordaos_v2` (atómico via Meili API).
  5. Drop old `acordaos_v1` após swap confirmed.
- [ ] Idempotente: re-run safe.
- [ ] Wall time ≤ 30min com 450k rows post-migration.

**Complexity:** M
**Dependencies:** Epic 2 + Epic 6 (para ter rows novos antes de reindex)
**Refs:** FR-E1, FR-E2
**Files:** `scripts/meili-reindex.sh`

---

### Story 5.2: `meili_resync.sh` delta-sync

**As a** dev, **I want** sync incremental que pega rows criados
durante o re-index window, **so that** novos acórdãos não ficam
invisíveis.

**Acceptance Criteria:**
- [ ] `scripts/meili_resync.sh` (criar) compara `acordaos_v2.count`
  com `SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL` e
  adiciona rows missing (por `id`).
- [ ] Run automaticamente após Story 5.1 swap.
- [ ] Wall time ≤ 2min para ≤ 100 rows missing.

**Complexity:** M
**Dependencies:** Story 5.1
**Refs:** FR-E3
**Files:** `scripts/meili_resync.sh`

---

### Story 5.3: Cron pause/resume integration

**As a** dev, **I want** parar `daily-update` cron durante re-index,
**so that** não conflito com rate-limit DGSI/TC.

**Acceptance Criteria:**
- [ ] `scripts/meili-reindex.sh` faz `docker compose stop`
  dos cron containers antes de step 2, restart após step 5.
- [ ] Logged: start/stop timestamps.
- [ ] Se step falha, retry resume cron (idempotente).

**Complexity:** L (operational risk)
**Dependencies:** Story 5.1, 5.2
**Refs:** FR-E3
**Files:** `scripts/meili-reindex.sh`

---

## Epic 6 — Re-Crawl (P1)

> TC obrigatório, DGSI conditional. **Phase 6+7**.

### Story 6.1: TC tc_official re-crawl mandatory

**As a** operator, **I want** re-crawl TC com novo pipeline v2, **so
that** rows multi-acórdão são criados.

**Acceptance Criteria:**
- [ ] Pre-condition: Epic 2 done + Epic 3 deployed com v2 flip.
- [ ] Comando: `docker compose --profile crawl run -d --name togga-tc-recrawl-v4 -v /tmp:/audit crawler scrapy crawl tc_official -a audit_urls_file=/audit/tc_missing_v3.txt`.
- [ ] Esperado: ≥ 3,000 inserts new (extrapolação 83% × 3,624).
- [ ] Logged: inserts_new vs updates_changed em crawl_run_stats.
- [ ] Wall time ≤ 6h.

**Complexity:** M
**Dependencies:** Epic 2, Epic 3 (v2 deployed)
**Refs:** FR-F1, FR-F5
**Files:** N/A (operational)

---

### Story 6.2: DGSI re-crawl conditional

**As a** PM, **I want** DGSI re-crawl só se FR-A3 outcome justifica,
**so that** não gasto spider-hours desnecessários.

**Acceptance Criteria:**
- [ ] Trigger: Story 1.3 decision = "cross-tribunal-low" OR "urgent".
- [ ] Per-tribunal: 1 sweep por semana, agendado weekend overnight.
- [ ] Usa audit_coverage scripts existentes para gerar missing files.
- [ ] Same wrap pattern de Story 6.1 com `PIPELINE_CONFLICT_KEY=v2`.

**Complexity:** S (per tribunal — copy/paste de 6.1)
**Dependencies:** Story 1.3, 6.1
**Refs:** FR-F2
**Files:** N/A

---

### Story 6.3: Kill switch + monitoring

**As a** operator, **I want** parar re-crawl com 1 comando se algo
falha, **so that** não corrompo data.

**Acceptance Criteria:**
- [ ] `docker stop togga-tc-recrawl-v4` para gracefully.
- [ ] Pipeline UPSERT idempotente — re-arrancar continua de onde parou.
- [ ] Monitor: query SQL `SELECT COUNT(*) FROM acordaos WHERE tribunal='TC'
  AND criado_em > '$start_ts'` mostra progress live.
- [ ] Documentado em runbook Story 3.3.

**Complexity:** L (operational, integrates múltiplas pieces)
**Dependencies:** Story 6.1
**Refs:** FR-F4
**Files:** runbook

---

## Epic 7 — Monitoring (P2)

> Métrica + dashboard + alert. **Phase 8**.

### Story 7.1: `rows_per_unique_proc` metric

**As a** SRE, **I want** ver ratio rows/unique_proc por (tribunal, source)
no admin, **so that** sei se migration está a produzir multi-acórdão.

**Acceptance Criteria:**
- [ ] SQL view `mv_rows_per_unique_proc` (materialized) com refresh
  cada 5min:
  ```sql
  CREATE MATERIALIZED VIEW mv_rows_per_unique_proc AS
  SELECT tribunal, source, COUNT(*) AS rows,
         COUNT(DISTINCT processo) AS unique_proc,
         ROUND(COUNT(*)::numeric / NULLIF(COUNT(DISTINCT processo),0), 3) AS ratio
  FROM acordaos WHERE removed_at IS NULL
  GROUP BY tribunal, source;
  ```
- [ ] Index `(tribunal, source)` para queries rápidas.
- [ ] Refresh via cron `refresh-mv-stats` (já existente).

**Complexity:** S
**Dependencies:** Epic 2 done
**Refs:** FR-G1
**Files:** `db/migrations/024_mv_rows_per_unique_proc.sql`

---

### Story 7.2: Dashboard col no admin /crawler

**As a** SRE, **I want** ver a métrica no admin, **so that** detecto
regressão rapidamente.

**Acceptance Criteria:**
- [ ] `api/routers/admin.py` `/crawler-status` adiciona campo
  `rows_per_unique_proc` por row.
- [ ] `frontend/app/admin/crawler/page.tsx` adiciona coluna "Ratio"
  na tabela.
- [ ] Cor: verde se ≥ 1.0, amarelo se < 0.95 (impossível mas defensivo).

**Complexity:** S
**Dependencies:** Story 7.1
**Refs:** FR-G2
**Files:** `api/routers/admin.py`, `frontend/app/admin/crawler/page.tsx`

---

### Story 7.3: Healthchecks alert com threshold variável

**As a** SRE, **I want** ser paged se ratio TC < 1.10 (sinal de
recovery incompleta), **so that** posso re-trigger Story 6.1.

**Acceptance Criteria:**
- [ ] Script `scripts/check-multi-acordao-ratio.sh` query view 7.1,
  compara com threshold por (tribunal, source) configurado.
- [ ] Threshold default: 1.10 para TC tc_official (post FR-F1
  expectation). Para DGSI: depende de Story 1.3 outcome — pode ser
  1.0 (any positive).
- [ ] Healthchecks.io ping se threshold violado.
- [ ] Cron entry `togga-multi-acordao-ratio-check` cada hora.

**Complexity:** M
**Dependencies:** Story 7.1, 7.2, Story 1.3
**Refs:** FR-G3
**Files:** `scripts/check-multi-acordao-ratio.sh`,
`/etc/cron.d/togga-multi-acordao-ratio-check`

---

## Tabela cobertura PRD → Stories

| PRD ref | Story | Status |
|---|---|---|
| FR-A1, A2, A4 | 1.1, 1.2 | covered |
| FR-A3 | 1.3 | covered |
| FR-B1, B2 | 2.2 | covered |
| FR-B3 | 2.3 | covered |
| FR-B4 | 2.1 | covered |
| FR-B5 | 2.4 | covered |
| FR-C1, C2 | 3.1 | covered |
| FR-C3 | 3.2 | covered |
| FR-C4 | 3.3 | covered |
| FR-C5 | 3.4 | covered (deferred) |
| FR-D1 | 4.1 | covered |
| FR-D2, D3 | 4.2 | covered |
| FR-D4 | 4.4 | covered |
| FR-D5 | 4.3 | covered |
| FR-E1, E2 | 5.1 | covered |
| FR-E3 | 5.2, 5.3 | covered |
| FR-E4 | 5.1 (count check) | covered |
| FR-F1, F3, F5 | 6.1 | covered |
| FR-F2 | 6.2 | covered (conditional) |
| FR-F4 | 6.3 | covered |
| FR-G1 | 7.1 | covered |
| FR-G2 | 7.2 | covered |
| FR-G3 | 7.3 | covered |
| NFR-1 (Disponibilidade) | 2.2 + 5.1 | covered |
| NFR-2 (Migration safety) | 2.2 | covered |
| NFR-3 (Pipeline perf) | 3.2 (test) | covered |
| NFR-4 (Re-crawl impact) | 6.1, 6.3 | covered |
| NFR-5 (Backwards compat) | 4.1 (single accept header) | covered |
| NFR-6 (Test coverage) | 3.2, 4.4 | covered |
| NFR-7 (Data integrity) | 2.2 (logged), 7.1 | covered |
| User Story 1 (Patricia) | 4.2 | covered |
| User Story 2 (Linus) | 2.2 + 2.3 | covered |
| User Story 3 (Grace) | 1.2 | covered |
| User Story 4 (Margaret) | 4.4, 5.1 | covered |
| User Story 5 (Operator) | 6.1, 6.3 | covered |

**100% PRD coverage.**

---

## Critical path & paralelismo

```
Epic 1 (audit) → Epic 2 (migration) → Epic 3 (pipeline) → Epic 6.1 (recrawl TC) → Epic 5 (meili) → Epic 7 (monitoring)
                                            ↘ Epic 4 (frontend) — paralelizable após Epic 2
```

**Sequência sugerida para hoje** (com paralelização aggressive):
1. Story 1.1 + 1.2 (~30min)
2. Story 2.1 (5min)
3. Story 2.2 (~30min testing + ~10min apply)
4. Story 3.1 (~30min)
5. Story 3.2 (~30min)
6. Story 3.3 deploy sequence (~20min)
7. Story 6.1 TC re-crawl (kick off, ~6h background)
8. Em paralelo: Story 4.1 + 4.2 + 4.3 (~2h)
9. Story 5.1 + 5.2 (~1h)
10. Story 7.1 + 7.2 (~1h)
11. Story 4.4 e2e (~30min)
12. Story 7.3 alert (~30min)

**Total wall**: ~8-10h focused work se nada falha. Stories 3.4 (v1 dep)
e 6.2 (DGSI) ficam fora do hoje.
