# Epics & Stories — Togga Search Redesign

> Decomposição implementacional do PRD `prd-togga-search-redesign.md` v1.0
> e da arquitectura `architecture-togga-search-redesign.md` v1.0. Cada
> story tem AC concretos, complexity (S/M/L/XL), dependencies, refs FR-X
> e files-to-touch.

**Versão:** 1.0
**Data:** 2026-05-29
**Origem:** PRD validado + ADRs S1-S6 + research report Phoenix party-mode round 2 (5 agents).
**Pace:** scope deliberadamente NÃO agressivo — wall time esperado 4-5 semanas calendar para Pedro a meio tempo. Phase 0 (Epic 1) é gating obrigatório.

---

## Sumário de complexidade

| Epic | Phase PRD | Stories | S | M | L | XL | Critical path |
|---|---|---:|---:|---:|---:|---:|---|
| 1 — Golden set & baseline | Phase 0 | 4 | 0 | 2 | 2 | 0 | ✅ blocking |
| 2 — Meili 1.12 upgrade | Phase 1 | 3 | 0 | 1 | 2 | 0 | ✅ blocking |
| 3 — Embedder container | Phase 1 | 3 | 0 | 2 | 1 | 0 | ✅ blocking |
| 4 — Embedding pipeline | Phase 2 | 4 | 0 | 2 | 2 | 0 | ✅ blocking |
| 5 — Hybrid retrieval | Phase 3 | 4 | 0 | 1 | 3 | 0 | ✅ blocking |
| 6 — Cohere Rerank | Phase 4 | 3 | 1 | 1 | 1 | 0 | sequential |
| 7 — UX integration | Phase 5 | 4 | 2 | 2 | 0 | 0 | parallelizable |
| 8 — Observability | Phase 5 | 3 | 1 | 2 | 0 | 0 | parallelizable |
| 9 — Soak & acceptance | Phase 6 | 2 | 1 | 1 | 0 | 0 | sequential gate |
| **Total** | — | **30** | **5** | **14** | **11** | **0** | — |

Nenhum XL — scope manejável. Critical path: Epic 1 → 2 → 3 → 4 → 5 → 6 → 9. Epics 7 e 8 paralelizáveis durante 5 ou 6.

---

## Epic 1 — Golden set & baseline (gating, P0)

> **Phase 0 do PRD.** Cria a infra de medição. Bloqueia tudo o resto.

### Story 1.1: Curar golden set 50 queries com expectations

**As a** PM, **I want** 50 queries categorizadas com 10 acordaos ground-truth cada, **so that** posso medir objectivamente se os fixes melhoram qualidade percebida.

**Acceptance Criteria:**
- [ ] `crawler/scripts/search_eval/golden_set.json` com 50 entries
- [ ] 5 categorias × 10 queries cada: "conceitos clássicos", "spelling antigo", "sinónimos conceptuais", "artigos legais", "descritores"
- [ ] Cada query tem ≥10 docs labelled com `relevance ∈ {relevant, partial, not_relevant}`
- [ ] Schema validated por JSON schema em `golden_set.schema.json`
- [ ] Diversificação: ≥10 queries vêm de Pedro, ≥10 de trainee jurista, ≥10 das categorias canónicas, ≥10 do log de queries reais

**Complexity:** L (12-20h humano)
**Dependencies:** Nenhuma
**Refs:** FR-A1, FR-A2, FR-A3
**Files:** `crawler/scripts/search_eval/golden_set.json` (novo), `crawler/scripts/search_eval/golden_set.schema.json` (novo)

---

### Story 1.2: Implementar eval harness Python

**As a** dev, **I want** correr o golden set contra Meili prod e obter métricas, **so that** posso medir baseline e regressão.

**Acceptance Criteria:**
- [ ] `crawler/scripts/search_eval/eval_harness.py` aceita args `--golden=path.json --output=report.json`
- [ ] Para cada query: faz HTTP GET ao `/api/search?q=...` com sort=relevance, fetch top-20
- [ ] Calcula `recall@10`, `MRR`, `nDCG@10` agregado e per-categoria
- [ ] Output JSON inclui per-query detail (hits returned, expected vs actual top-10)
- [ ] Output markdown report human-readable
- [ ] Read-only (não escreve em DB nem Meili)
- [ ] Dry-run mode `--dry-run` que imprime queries que iam ser feitas sem hits

**Complexity:** M (4-6h dev)
**Dependencies:** 1.1
**Refs:** FR-A4
**Files:** `crawler/scripts/search_eval/eval_harness.py` (novo), `crawler/scripts/search_eval/__init__.py` (novo), `crawler/tests/test_eval_harness.py` (novo)

---

### Story 1.3: Run baseline + commit metrics

**As a** PM, **I want** snapshot das métricas baseline antes de qualquer mudança, **so that** posso comparar deltas após cada epic.

**Acceptance Criteria:**
- [ ] Corre eval_harness contra prod actual, output em `crawler/scripts/search_eval/results/baseline-2026-XX-XX.json` + .md
- [ ] Tabela de métricas no commit message + PR description
- [ ] Markdown report commitado em `_phoenix-output/studies/search-eval-baseline-2026-XX-XX.md`
- [ ] Não muda código de produção

**Complexity:** M (2h dev + 30min review)
**Dependencies:** 1.2
**Refs:** FR-A5
**Files:** `crawler/scripts/search_eval/results/baseline-...json/.md`, `_phoenix-output/studies/search-eval-baseline-...md`

---

### Story 1.4: CI integration (optional)

**As a** dev, **I want** correr eval harness em CI/cron contra prod, **so that** apanho regressões silenciosas em PRs futuros.

**Acceptance Criteria:**
- [ ] Cron weekly em prod corre eval e POST resultados a endpoint admin
- [ ] Admin dashboard expõe último report (link)
- [ ] Alert healthchecks.io se recall@10 desce > 5pp vs último report

**Complexity:** M (3-4h)
**Dependencies:** 1.3
**Refs:** FR-G3 (extension)
**Files:** `scripts/cron.d/togga-search-eval` (novo), `scripts/search-eval-weekly.sh` (novo)

---

## Epic 2 — Meili 1.12 upgrade

> **Phase 1 do PRD.** Major version jump. Reindex obrigatório. Blue-green para evitar downtime.

### Story 2.1: Pre-flight check — Meili 1.6 → 1.12 breaking changes

**As a** dev, **I want** mapear breaking changes entre 1.6 e 1.12, **so that** evito surpresas no upgrade.

**Acceptance Criteria:**
- [ ] Ler release notes 1.7, 1.8, ..., 1.12 e listar breaking changes em `_phoenix-output/studies/meili-upgrade-1.6-to-1.12.md`
- [ ] Identificar settings que mudaram semântica (e.g. `rankingRules`, `pagination`, `synonyms`)
- [ ] Mapear API client `meilisearch-python` version necessário
- [ ] Listar mudanças em `index_meilisearch.py` + `meili_bluegreen.py` + `meili_resync.py` + `search_service.py`
- [ ] Snapshot do schema do índice antes do upgrade (`curl meili/indexes/acordaos | jq > snapshot.json`)

**Complexity:** M (4h)
**Dependencies:** 1.3 (baseline existe para validar post-upgrade)
**Refs:** FR-B1
**Files:** `_phoenix-output/studies/meili-upgrade-1.6-to-1.12.md` (novo)

---

### Story 2.2: Upgrade Meili image + client lib + re-create index 1.12 nativo

**As a** dev, **I want** swap Meili 1.6 → 1.12 + reindex completo a partir do Postgres, **so that** o índice fica em formato nativo 1.12 sem migration silenciosa.

**Acceptance Criteria:**
- [ ] `docker-compose.prod.yml`: `image: getmeili/meilisearch:v1.12` (ou latest stable v1.x ≥ 1.12)
- [ ] `crawler/requirements.txt` + `api/requirements.txt`: `meilisearch>=0.X` (versão compatível com 1.12 server)
- [ ] Reindex full via `meili_bluegreen.py` (modificado se necessário para v1.12 API differences)
- [ ] Migrate settings: `pagination`, `synonyms` (16 entries), `searchableAttributes`, `filterableAttributes`, `sortableAttributes`, `rankingRules`, `typoTolerance`
- [ ] Post-deploy: corre eval harness, valida métricas não regrediram > 2pp
- [ ] Rollback documentado: `docker compose down meilisearch; tar -xzf .pre-phase1.tar.gz -C /var/lib/; restart com 1.6`

**Complexity:** L (6-8h dev + 2h reindex + 1h validação)
**Dependencies:** 2.1
**Refs:** FR-B1, NFR-5
**Files:** `docker-compose.prod.yml`, `crawler/requirements.txt`, `api/requirements.txt`, `crawler/scripts/meili_bluegreen.py` (potential touch), `crawler/scripts/index_meilisearch.py` (potential touch)

---

### Story 2.3: Reordenar rankingRules — sort para posição final

**As a** dev, **I want** mover `sort` de posição 1 para 5 nas rankingRules, **so that** `sort=date` se torna tiebreaker em vez de primary order.

**Acceptance Criteria:**
- [ ] `INDEX_SETTINGS["rankingRules"]` em `index_meilisearch.py` passa de `[sort, words, typo, proximity, attribute, exactness]` para `[words, typo, proximity, attribute, sort, exactness]`
- [ ] Re-aplicar settings via `meili.update_settings()` (sem necessidade de reindex)
- [ ] Eval harness valida que recall melhora vs upgrade-only baseline
- [ ] Documentar trade-off: queries com `sort=date_asc` agora dão precedência a relevance antes de inverter ordem — esperar comportamento ligeiramente diferente

**Complexity:** L (3h dev + 1h test + 1h decision se aceita comportamento)
**Dependencies:** 2.2
**Refs:** FR-D1 (parcial)
**Files:** `crawler/scripts/index_meilisearch.py`

---

## Epic 3 — Embedder container (Serafim PT-PT)

> **Phase 1 do PRD.** Stand-alone service. Pode desenvolver em paralelo ao Epic 2.

### Story 3.1: Dockerfile + minimal FastAPI app servindo Serafim

**As a** dev, **I want** novo container `embedder` que carrega Serafim 335m e expõe `/embed`, **so that** Meili e API podem chamar para vector generation.

**Acceptance Criteria:**
- [ ] `embedder/Dockerfile` baseado em `python:3.13-slim` + `sentence-transformers` + model pre-pulled
- [ ] `embedder/app.py` com FastAPI servindo `POST /embed`, `POST /embed_batch`, `GET /health`
- [ ] Modelo lazy-loaded no startup (≤5s) com warm-up em /health
- [ ] Endpoint /embed devolve `{"embeddings": [[1024 floats]]}` para input `{"texts": ["query"]}`
- [ ] Build local funciona; imagem ≤ 2GB
- [ ] Latency P95 single /embed ≤ 150ms em CPU

**Complexity:** M (4-5h dev + 2h Docker build test)
**Dependencies:** Nenhuma (paralela a 2.x)
**Refs:** FR-B2, NFR-1
**Files:** `embedder/Dockerfile` (novo), `embedder/app.py` (novo), `embedder/requirements.txt` (novo), `embedder/.dockerignore` (novo)

---

### Story 3.2: Add embedder service a docker-compose.prod.yml

**As a** dev, **I want** embedder a correr em prod alongside dos outros services, **so that** Meili e API podem chamar por nome DNS.

**Acceptance Criteria:**
- [ ] `docker-compose.prod.yml` adiciona service `embedder` com build path + healthcheck + memory limit 1500M
- [ ] Deploy via `deploy.sh` regular faz pull + rebuild
- [ ] `curl http://embedder:8001/health` from api container devolve 200
- [ ] `embedder` aparece em `docker ps` com status healthy
- [ ] RAM usage do servidor ≤ 60% após arranque

**Complexity:** M (2h)
**Dependencies:** 3.1
**Refs:** FR-B2, NFR-2
**Files:** `docker-compose.prod.yml`, `scripts/deploy.sh` (potencial touch para image build)

---

### Story 3.3: Benchmark embedder em CPU prod

**As a** dev, **I want** medir latency + throughput real do embedder em prod, **so that** confirmo budget de NFR-1 e dimensionamento.

**Acceptance Criteria:**
- [ ] Script `embedder/benchmark.py` mede p50/p95/p99 single /embed e batch_50 /embed_batch
- [ ] Loop 1000 queries diversas (lidas do golden set se já existe)
- [ ] Output report em `_phoenix-output/studies/embedder-benchmark-2026-XX-XX.md`
- [ ] Aceita se p95 single ≤ 150ms e batch_50 ≤ 2500ms
- [ ] Se falha, ADR-S2 revisitado (switch para BGE-M3 ou hosted)

**Complexity:** L (2h dev + 1h bench + 1h analyse)
**Dependencies:** 3.2
**Refs:** NFR-1, ADR-S2
**Files:** `embedder/benchmark.py` (novo), `_phoenix-output/studies/embedder-benchmark-...md` (novo)

---

## Epic 4 — Embedding pipeline (index 411k docs)

> **Phase 2 do PRD.** Bottleneck temporal — ~17 min embed + 5 min ingest = 22 min para reindex completo. Daily-update incremental.

### Story 4.1: Adicionar embedder config ao Meili index settings

**As a** dev, **I want** Meili saber como chamar embedder via REST configuration, **so that** vector field é gerido nativamente.

**Acceptance Criteria:**
- [ ] `INDEX_SETTINGS["embedders"]["serafim"]` em `index_meilisearch.py` (e replicado em `meili_bluegreen.py`) com `source: "rest"`, `url: "http://embedder:8001/embed"`, `dimensions: 1024`, `request/response` templates
- [ ] Aplicar settings via `meili.update_settings()` em arranque do reindex
- [ ] `embedderSettings` com `binaryQuantization: true` (NFR-2 disk budget)
- [ ] Validar via `GET /indexes/acordaos/settings` que embedder está configurado

**Complexity:** M (3-4h dev — Meili settings format pode ter caveats v1.12)
**Dependencies:** 2.2, 3.2
**Refs:** FR-B3, FR-D1
**Files:** `crawler/scripts/index_meilisearch.py`, `crawler/scripts/meili_bluegreen.py`

---

### Story 4.2: Indexer pre-computa embedding por doc no batch

**As a** dev, **I want** indexer chamar embedder API para gerar embeddings em batches de 50 antes de enviar a Meili, **so that** controlo o pipeline e posso medir.

**Acceptance Criteria:**
- [ ] `transform_row()` em `index_meilisearch.py` retorna doc sem `_vectors` (vector é adicionado em camada acima)
- [ ] Nova função `_attach_embeddings(batch: list[dict]) -> list[dict]`:
  - extrai texts (`sumario or texto_integral[:2000]`)
  - chama `POST embedder:8001/embed_batch` com retry 3x backoff
  - attaches `_vectors.serafim` em cada doc
- [ ] Telemetry: log `embed_batch_ms` por batch
- [ ] Idempotência: re-correr produz mesmo output (Serafim CPU determinístico)

**Complexity:** L (5-6h dev + 2h test)
**Dependencies:** 4.1
**Refs:** FR-C1, FR-C2, FR-C5
**Files:** `crawler/scripts/index_meilisearch.py`, `crawler/tests/test_index_meilisearch_embeddings.py` (novo)

---

### Story 4.3: Bluegreen reindex completo com embeddings

**As a** ops, **I want** correr `meili_bluegreen.py` modificado para popular embeddings em todos os 411k docs, **so that** prod fica com índice híbrido completo.

**Acceptance Criteria:**
- [ ] `meili_bluegreen.py` reusa `_attach_embeddings()` do indexer (single source of truth)
- [ ] Reindex total ≤ 30 min wall time (NFR + acceptance)
- [ ] `meili_resync.py` corre após swap para apanhar delta da janela (existe, valida que ainda funciona)
- [ ] Smoke amostra 10 docs random: todos têm `_vectors.serafim` populado com 1024 floats
- [ ] Disk usage Meili pós-embeddings medido e documentado

**Complexity:** L (3h dev + 30 min reindex + 1h validação + 1h docs)
**Dependencies:** 4.2
**Refs:** FR-C3, FR-C5
**Files:** `crawler/scripts/meili_bluegreen.py`, `crawler/tests/test_meili_bluegreen_sql.py` (atualizar para incluir embedding text columns)

---

### Story 4.4: Daily-update incremental embedding

**As a** ops, **I want** que daily-update gere embeddings só para acordaos novos/modificados, **so that** não estoura budget de embedder em runs diários.

**Acceptance Criteria:**
- [ ] `index_meilisearch.py` em modo incremental usa o mesmo `_attach_embeddings()`
- [ ] Throughput target ≥ 20 docs/s, validado contra delta de 500 docs (testar com dataset)
- [ ] Telemetry no `daily-update.sh` mostra `embed_total_ms` agregado

**Complexity:** M (2h)
**Dependencies:** 4.3
**Refs:** FR-C4
**Files:** `crawler/scripts/index_meilisearch.py`

---

## Epic 5 — Hybrid retrieval (query path)

> **Phase 3 do PRD.** A integração no API. Mudanças no `search_service.py`.

### Story 5.1: embed_service.py wrapper

**As a** dev, **I want** wrapper HTTPX para chamadas ao embedder com retry + timeout, **so that** `search_service.py` fica clean.

**Acceptance Criteria:**
- [ ] `api/services/embed_service.py` com `async embed_query(text: str) -> list[float]`
- [ ] Timeout 500ms (NFR budget); retry 1x em failure
- [ ] Test fixture para mock embedder em `api/tests/test_embed_service.py`
- [ ] Logger captures embed latency

**Complexity:** M (3h)
**Dependencies:** 3.2
**Refs:** FR-D3
**Files:** `api/services/embed_service.py` (novo), `api/tests/test_embed_service.py` (novo)

---

### Story 5.2: search_service.py integra hybrid retrieval

**As a** dev, **I want** `search_acordaos()` chamar embedder + Meili hybrid, **so that** queries usam relevância semântica nativamente.

**Acceptance Criteria:**
- [ ] `search_acordaos()` aceita kwarg `hybrid_ratio: float = 0.5`
- [ ] Antes da Meili call: `vector = await embed_query(q)`
- [ ] Meili `search_params` adiciona `"hybrid": {"embedder": "serafim", "semanticRatio": hybrid_ratio}` + `"vector": vector`
- [ ] Limit do hybrid: 100 (em vez de per_page actual)
- [ ] Resposta inclui flag `hybrid_ratio` echoado
- [ ] Cache key Redis inclui `hybrid_ratio`
- [ ] Backward compat: se `HYBRID_SEARCH_ENABLED=0` env, fallback path sem embedder

**Complexity:** L (5h dev + 2h test)
**Dependencies:** 5.1, 4.3
**Refs:** FR-D2, FR-D3, FR-D4, FR-D5
**Files:** `api/services/search_service.py`, `api/tests/test_search_service.py` (extend)

---

### Story 5.3: Router search.py expõe hybrid_ratio param

**As a** dev, **I want** `/api/search?hybrid_ratio=` aceito para debug, **so that** posso A/B test sem deploy.

**Acceptance Criteria:**
- [ ] `routers/search.py` aceita `hybrid_ratio: float | None = None`, default lido do env `DEFAULT_HYBRID_RATIO`
- [ ] Validation: 0.0 ≤ x ≤ 1.0
- [ ] Echo no response

**Complexity:** L (2h dev + 1h test, mas L por touch em router + models)
**Dependencies:** 5.2
**Refs:** FR-D2 (UI side optional in 7.x)
**Files:** `api/routers/search.py`, `api/models/search.py`, `api/tests/test_routers_search.py`

---

### Story 5.4: Evaluation gate — re-run golden set, comparar contra baseline

**As a** PM, **I want** confirmar empiricamente que hybrid melhora vs lexical-only, **so that** avanço para Epic 6 (rerank) ou bloqueio.

**Acceptance Criteria:**
- [ ] Eval harness corre com `hybrid_ratio=0.5` contra prod pós-Phase 3
- [ ] Report compara contra `baseline-2026-XX-XX.json` (lexical) e `phase2-2026-XX-XX.json` (1.12 upgrade lexical)
- [ ] Targets para gate: recall@10 categoria "conceitos clássicos" ≥ +20pp, "spelling antigo" ≥ +35pp
- [ ] Output em `_phoenix-output/studies/search-eval-phase3-2026-XX-XX.md`
- [ ] Go/no-go decision documentada

**Complexity:** L (2h dev + 1h analyse + decision)
**Dependencies:** 5.3
**Refs:** FR-A5, Success Criteria PRD §7
**Files:** `crawler/scripts/search_eval/results/phase3-...json/.md`, `_phoenix-output/studies/...`

---

## Epic 6 — Cohere Rerank integration

> **Phase 4 do PRD.** Add reranker em cima do hybrid retrieval.

### Story 6.1: rerank_service.py wrapper Cohere

**As a** dev, **I want** wrapper para Cohere Rerank com fallback graceful, **so that** outage não mata search.

**Acceptance Criteria:**
- [ ] `api/services/rerank_service.py` com `async rerank(query: str, docs: list[dict], top_n: int = 20) -> tuple[list[int], bool]`
- [ ] Retorno: `(ordered_indices, success_bool)`
- [ ] Timeout 1500ms (FR-E4)
- [ ] Em erro/timeout, log + retorna `(list(range(top_n)), False)` — preservar ordem hybrid
- [ ] Env: `COHERE_API_KEY` obrigatório; ausente → all calls fallback
- [ ] Budget tracking: counter em Redis `rerank_calls_today` → log warning if > 200

**Complexity:** M (4h dev + 2h test)
**Dependencies:** None code-wise
**Refs:** FR-E1, FR-E4
**Files:** `api/services/rerank_service.py` (novo), `api/tests/test_rerank_service.py` (novo)

---

### Story 6.2: search_service.py orchestrates rerank

**As a** dev, **I want** rerank chamado após Meili hybrid retorna top-100, **so that** top-20 final é semanticamente curado.

**Acceptance Criteria:**
- [ ] Após Meili hybrid response (top-100), construir docs para rerank: `[{"text": h.sumario + " " + h.texto_integral[:500]} for h in hits]`
- [ ] Chamar `rerank_service.rerank(q, docs, top_n=20)`
- [ ] Reordenar hits pelos indices devolvidos
- [ ] Response inclui flag `reranked: bool`
- [ ] Env `RERANK_ENABLED=0` desliga totalmente; resposta `reranked=false`

**Complexity:** S (2h)
**Dependencies:** 6.1, 5.2
**Refs:** FR-E2, FR-E3, FR-E5
**Files:** `api/services/search_service.py`

---

### Story 6.3: Evaluation gate pós-rerank

**As a** PM, **I want** medir delta de rerank vs hybrid-only, **so that** valido success criteria do PRD §7.

**Acceptance Criteria:**
- [ ] Eval harness corre com `RERANK_ENABLED=1` em prod
- [ ] Compara contra `phase3-...json` (hybrid sem rerank)
- [ ] Acceptance: MRR ≥ +0.15 vs baseline; recall@10 sub-targets cumpridos
- [ ] Cost actual Cohere documentado
- [ ] Report em `_phoenix-output/studies/search-eval-phase4-...md`

**Complexity:** L (2h + 1h analyse + decision)
**Dependencies:** 6.2
**Refs:** FR-A5, Success Criteria
**Files:** `crawler/scripts/search_eval/results/phase4-...json/.md`

---

## Epic 7 — UX integration

> **Phase 5 do PRD.** Snippets + indicador modo. Pode correr em paralelo com Epic 6.

### Story 7.1: Render snippets com highlight

**As a** advogado, **I want** ver o pedaço do sumário onde o termo apareceu, **so that** percebo porque o doc foi escolhido sem clicar.

**Acceptance Criteria:**
- [ ] `app/search/page.tsx` render: por cada result, mostrar `highlights.sumario` (até 200 chars) com `<mark>` styled
- [ ] Fallback se highlights vazio: mostrar primeiros 200 chars de `sumario`
- [ ] Estilo: `<mark>` com background amarelo subtil
- [ ] CSS isolado para evitar conflito com outros marks na app

**Complexity:** S (2-3h)
**Dependencies:** Nenhuma (highlights já existem em response)
**Refs:** FR-F1
**Files:** `frontend/app/search/page.tsx`

---

### Story 7.2: Indicador de modo no header

**As a** advogado, **I want** saber se vejo "ordenados por relevância semântica" ou só lexical, **so that** entendo o que estou a ver.

**Acceptance Criteria:**
- [ ] Em vez de `(ordenados por relevância)` actual, mostrar `(ordenados por relevância semântica)` quando `sort=relevance && hybrid live`
- [ ] Lê flag `hybrid_ratio > 0` ou similar do response
- [ ] Quando rerank fails, mostrar discreto `(modo simplificado)` por baixo

**Complexity:** S (1h)
**Dependencies:** 6.2 (response inclui flag `reranked`)
**Refs:** FR-F2
**Files:** `frontend/app/search/page.tsx`

---

### Story 7.3: Snippet styling polish

**As a** UX designer, **I want** snippet visualmente integrado com a card do resultado, **so that** parece nativo e não bolted-on.

**Acceptance Criteria:**
- [ ] Snippet com line-height conforto, max 3 linhas, ellipsis no final
- [ ] Tema dark/light coherente
- [ ] Mobile responsive (snippet trunca para 100 chars em mobile)
- [ ] Validate visual em pelo menos 3 queries reais

**Complexity:** M (2-3h)
**Dependencies:** 7.1
**Refs:** FR-F1
**Files:** `frontend/app/search/page.tsx`, eventually CSS

---

### Story 7.4: A/B feature flag opcional

**As a** PM, **I want** comparar UX antiga vs nova com 50/50 split, **so that** valido empiricamente.

**Acceptance Criteria:**
- [ ] Env var `HYBRID_SEARCH_ENABLED` no frontend pode forçar legacy mode
- [ ] (Defer:) cookie A/B random em build se quisermos
- [ ] Pode ser feature flag local in-memory para start

**Complexity:** M (2-3h)
**Dependencies:** Resto Epic 7
**Refs:** FR-F4 (opcional), PRD §10 OQ-5
**Files:** `frontend/app/search/page.tsx`

---

## Epic 8 — Observabilidade

> **Phase 5 do PRD.** Estruturar logs + endpoint admin.

### Story 8.1: Structured logs em /var/log/togga-search.log

**As a** ops, **I want** 1 JSON line por query no log, **so that** posso agregar métricas via jq/awk.

**Acceptance Criteria:**
- [ ] `search_service.py` emite log dict com schema documentado (ver arch §10)
- [ ] Linha JSON única por query
- [ ] Log path configurável via env `SEARCH_LOG_PATH`
- [ ] Não logar full query body em prod sem opt-in privacy (PII? sim, terms podem ser sensíveis)

**Complexity:** S (1.5h)
**Dependencies:** 6.2
**Refs:** FR-G1
**Files:** `api/services/search_service.py`

---

### Story 8.2: /admin/search-metrics endpoint

**As a** ops, **I want** dashboard admin com latency p50/p95/p99 + Cohere cost + fallback rate, **so that** monitorize sem entrar no servidor.

**Acceptance Criteria:**
- [ ] Novo endpoint GET `/admin/search-metrics` protegido por `require_admin`
- [ ] Lê e agrega `/var/log/togga-search.log` last 1h/24h/30d
- [ ] Response schema documentado (ver arch §7)
- [ ] Cache 60s para evitar re-leitura

**Complexity:** M (3h)
**Dependencies:** 8.1
**Refs:** FR-G2
**Files:** `api/routers/admin.py`

---

### Story 8.3: Healthcheck extension — rerank fallback rate

**As a** ops, **I want** alertas quando rerank cai > 10%, **so that** detecto Cohere outages rapidamente.

**Acceptance Criteria:**
- [ ] `scripts/coverage-health-check.sh` (PR #184) adiciona check E (search health)
- [ ] Calcula rerank_fallback_rate sobre log da última hora
- [ ] Alerta via healthchecks.io se rate > 10% AND queries > 10

**Complexity:** M (1.5h dev + 30 min smoke)
**Dependencies:** 8.1
**Refs:** FR-G3
**Files:** `scripts/coverage-health-check.sh`

---

## Epic 9 — Soak & acceptance

> **Phase 6 do PRD.** Final gate. 7 dias soak + decisão go/no-go.

### Story 9.1: 7-day soak monitoring

**As a** PM, **I want** ver métricas durante 7 dias pós-deploy completo, **so that** detecto regressões lentas (drift, cache pollution, embedding stale).

**Acceptance Criteria:**
- [ ] Eval harness corre daily (ou per-PR)
- [ ] Admin metrics revistos diariamente
- [ ] Quaisquer anomalias (latency spike, fallback spike, métrica drop) investigadas
- [ ] Daily summary em `_phoenix-output/studies/search-soak-2026-XX-XX.md`

**Complexity:** S (passive monitor; ~30 min/dia humano × 7 dias)
**Dependencies:** Epic 6 + Epic 7 + Epic 8 deployed
**Refs:** PRD §7 Success Criteria, §8 Phase 6
**Files:** `_phoenix-output/studies/search-soak-...md`

---

### Story 9.2: Acceptance gate documentado

**As a** PM, **I want** decisão formal go/no-go documentada, **so that** o que ficou em backlog é claro.

**Acceptance Criteria:**
- [ ] Documento `_phoenix-output/incidents/search-redesign-acceptance-2026-XX-XX.md`
- [ ] Lista todos os success criteria do PRD §7 com status (✅/❌) e métricas reais
- [ ] Lista decisões: rollback / keep / iterate
- [ ] Atualiza memory file projects/ se decisão muda strategy

**Complexity:** M (2-3h)
**Dependencies:** 9.1
**Refs:** PRD §7
**Files:** `_phoenix-output/incidents/search-redesign-acceptance-...md`

---

## Sequence overview

```
Wk 1:  Epic 1 (golden set + harness + baseline)
Wk 2:  Epic 2 (Meili upgrade) || Epic 3 (embedder)
Wk 3:  Epic 4 (embedding pipeline + reindex)
Wk 4:  Epic 5 (hybrid retrieval) → Epic 6 (rerank)
       (Epic 7 + 8 parallel during 6)
Wk 5:  Epic 9 (soak + acceptance)
```

Wall time: ~5 semanas calendar com Pedro a meio tempo.

---

## Anexo — files-to-touch master list (estimativa)

### Backend (api/)
- `api/services/search_service.py` (modificado)
- `api/services/embed_service.py` (novo)
- `api/services/rerank_service.py` (novo)
- `api/routers/search.py` (modificado)
- `api/routers/admin.py` (modificado, search-metrics endpoint)
- `api/models/search.py` (modificado, hybrid_ratio field)
- `api/requirements.txt` (modificado, meilisearch>=X, cohere)
- `api/tests/test_search_service.py` (modificado)
- `api/tests/test_embed_service.py` (novo)
- `api/tests/test_rerank_service.py` (novo)

### Crawler (crawler/)
- `crawler/scripts/index_meilisearch.py` (modificado)
- `crawler/scripts/meili_bluegreen.py` (modificado)
- `crawler/scripts/search_eval/__init__.py` (novo)
- `crawler/scripts/search_eval/golden_set.json` (novo)
- `crawler/scripts/search_eval/golden_set.schema.json` (novo)
- `crawler/scripts/search_eval/eval_harness.py` (novo)
- `crawler/scripts/search_eval/results/baseline-*.json/.md` (novo)
- `crawler/requirements.txt` (modificado)
- `crawler/tests/test_eval_harness.py` (novo)
- `crawler/tests/test_index_meilisearch_embeddings.py` (novo)
- `crawler/tests/test_meili_bluegreen_sql.py` (modificado para incluir embedding columns)

### Frontend (frontend/)
- `frontend/app/search/page.tsx` (modificado)
- `frontend/app/components/result-card.tsx` (potentially novo)
- `frontend/app/lib/api.ts` (modificado para tipos novos)

### Embedder (novo subdir)
- `embedder/Dockerfile` (novo)
- `embedder/app.py` (novo)
- `embedder/requirements.txt` (novo)
- `embedder/benchmark.py` (novo)
- `embedder/.dockerignore` (novo)

### Infra
- `docker-compose.prod.yml` (modificado)
- `scripts/cron.d/togga-search-eval` (novo, Story 1.4)
- `scripts/search-eval-weekly.sh` (novo, Story 1.4)
- `scripts/coverage-health-check.sh` (modificado, Story 8.3)
- `/opt/togga/.env` (manualmente, COHERE_API_KEY e outros)

### Docs
- `_phoenix-output/planning-artifacts/prd-togga-search-redesign.md` (este conjunto)
- `_phoenix-output/planning-artifacts/architecture-togga-search-redesign.md`
- `_phoenix-output/planning-artifacts/epics-and-stories-search-redesign.md`
- `_phoenix-output/studies/meili-upgrade-1.6-to-1.12.md` (Story 2.1)
- `_phoenix-output/studies/embedder-benchmark-...md` (Story 3.3)
- `_phoenix-output/studies/search-eval-baseline-...md` (Story 1.3)
- `_phoenix-output/studies/search-eval-phase3-...md` (Story 5.4)
- `_phoenix-output/studies/search-eval-phase4-...md` (Story 6.3)
- `_phoenix-output/studies/search-soak-...md` (Story 9.1)
- `_phoenix-output/incidents/search-redesign-acceptance-...md` (Story 9.2)
