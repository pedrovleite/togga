# Arquitectura — Togga Search Redesign

> Decisões técnicas para a implementação do PRD `prd-togga-search-redesign.md` v1.0.
> Hybrid Meili 1.12 + Serafim PT-PT embeddings + Cohere Rerank.

**Versão:** 1.0
**Data:** 2026-05-29
**Autor:** Pedro (Architect) + Claude (Alan persona)
**Estado:** Draft
**Baseado em:** PRD `prd-togga-search-redesign.md` v1.0
**Substitui (parcialmente):** `architecture.md §7 — Motor de Pesquisa` (Meili lexical isolado)

---

## Índice

1. [Visão geral do subsistema](#1-visão-geral-do-subsistema)
2. [Stack escolhida e trade-offs vs alternativas](#2-stack-escolhida-e-trade-offs-vs-alternativas)
3. [Componentes](#3-componentes)
4. [Pipeline de indexação](#4-pipeline-de-indexação)
5. [Pipeline de query](#5-pipeline-de-query)
6. [Modelo de dados (índice Meili)](#6-modelo-de-dados-índice-meili)
7. [Contratos / API changes](#7-contratos--api-changes)
8. [Deployment topology](#8-deployment-topology)
9. [Performance budget](#9-performance-budget)
10. [Observabilidade](#10-observabilidade)
11. [Rollback strategy](#11-rollback-strategy)
12. [Architecture Decision Records (ADRs)](#12-architecture-decision-records-adrs)

---

## 1. Visão geral do subsistema

```
                              ┌──────────────────────────┐
   USER (browser) ─── HTTPS ──▶│  Frontend (Next.js 16)   │
                              │  /search?q=...           │
                              └────────────┬─────────────┘
                                           │ /api/search
                                           ▼
                              ┌──────────────────────────┐
                              │   API (FastAPI)          │
                              │   search_service.py      │◀─── Redis (cache 5min)
                              │                          │
                              └──────┬───────────┬───────┘
                          embed query │           │ rerank top-100
                                      ▼           ▼
                          ┌────────────────┐  ┌─────────────────┐
                          │  EMBEDDER      │  │  Cohere API     │
                          │  Serafim PT-PT │  │  rerank-multi-  │
                          │  ASGI :8001    │  │  lingual-v3.5   │
                          │  (Docker)      │  │  (HTTPS)        │
                          └────────────────┘  └─────────────────┘
                                      │
                                      ▼ hybrid search
                              ┌──────────────────────────┐
                              │  Meilisearch v1.12+      │
                              │  index "acordaos"        │
                              │  - lexical fields        │
                              │  - embedding_sumario     │
                              │    (vector 1024)         │
                              └──────────────────────────┘
                                      ▲
                                      │ index batch
                              ┌──────────────────────────┐
                              │  index_meilisearch.py    │◀── PostgreSQL
                              │  (chama embedder em      │     (acordaos)
                              │   batch para gerar       │
                              │   embeddings + payload)  │
                              └──────────────────────────┘
```

### Fluxos críticos

**Indexação (offline, batch):**

```
PostgreSQL → fetch_acordaos() → transform_row()
   ↓
   sumario / texto_integral excerpt
   ↓
   POST /embed (batch 50) → Embedder (Serafim)
   ↓
   embedding 1024-dim float32
   ↓
   meili.add_documents([{...payload, embedding_sumario: [...]}])
```

**Query (online, < 800ms p95):**

```
GET /api/search?q=excecção+de+não+cumprimento
   ↓ (1) check Redis cache by (q, filters, hybrid_ratio)
   ↓ (2) cache miss → POST /embed (single) → Embedder
   ↓ (3) Meili hybrid search (lexical + semantic, semanticRatio=0.5)
   ↓ (4) Meili devolve top-100 hits com hybrid score
   ↓ (5) Cohere Rerank top-100 → top-20 (timeout 1.5s, fallback graceful)
   ↓ (6) wrap em SearchResponse + highlights
   ↓ (7) write Redis cache (TTL 5min)
   ↓ (8) return to UI
```

---

## 2. Stack escolhida e trade-offs vs alternativas

### Comparação multi-eixo das 3 opções viáveis

| Eixo | A — Meili 1.12 hybrid + Serafim + Cohere (ESCOLHIDA) | B — Postgres + VectorChord + pgvector + bge-reranker | C — Qdrant + Meili lexical + RRF |
|---|---|---|---|
| Esforço inicial | 2-3 semanas | 6-8 semanas | 4-6 semanas |
| Maturity | Meili hybrid GA desde v1.6, indexer rework v1.12 (Apr 2026) | VectorChord 0.x (immature) | Qdrant 1.x mature; integração custom |
| Vendor lock | Médio (Cohere swappable; Meili aderente) | Zero | Médio (Qdrant) |
| Custo recorrente | ~$6/mês (Cohere) | $0 | $0 |
| Operational skill needed | Já temos Meili expertise | Postgres + 2 extensões novas | 2 search engines em paralelo |
| Disk footprint | Meili index ~3-5x current (embeddings) | Postgres só | Meili + Qdrant (mais total) |
| RAM no VPS actual | OK (Serafim ~1GB, Meili 1.12 ~2GB) | OK | Não fit (Meili + Qdrant + Postgres juntos espremem RAM) |
| Path para escalar 5M+ docs | Meili escala vertical OK; horizontal limit conhecido | Postgres horizontal via sharding | Qdrant nativo distributed |
| Resolve gap G1 (spelling) | ✅ embeddings + opcional synonyms | ✅ idem | ✅ idem |
| Resolve gap G2 (conceitos compostos) | ✅ semantic ranking | ✅ idem | ✅ idem |
| Resolve gap G3 (sinonímia conceptual) | ✅ semantic + rerank | ✅ semantic + bge-reranker | ✅ semantic + rerank |
| Acceptance criteria fit (NFR-1 ≤ 800ms p95) | OK budget (200ms embed + 100ms hybrid + 300ms rerank = 600ms) | Risk (bge-reranker CPU latency unpredictable) | OK mas dupla stack adiciona ~100ms |

### Decisão: Opção A

**Razões prevalentes (alinhamento do painel phoenix-party-mode):**
- **Maturity** — Meili 1.12 hybrid é GA e battle-tested; VectorChord é 0.x demasiado prematuro para "wins solidas" pedidas pelo PO.
- **Operational continuity** — equipa (Pedro sozinho) já opera Meili (reindex, blue-green, troubleshooting). Aprender VectorChord adiciona 1-2 semanas de slope.
- **Time to feedback** — em fase de PMF, 2-3 semanas vs 6-8 = 3x mais rápido a validar a hipótese "semantic search converte". Se hipótese falha, evitámos 5 semanas de over-investment.
- **Path migração futura aberto** — daqui a 12-18 meses, se PMF justificar Opção B, o golden set + interface API permanecem reutilizáveis. Só o backend muda.

**Razões descartadas (Opção B):**
- Postgres-collapse é estratégico longo-prazo, mas o stage da Togga (5 Pro users em testing) não justifica o investment hoje.
- BM25 em Postgres é "boa para pequena escala" — VectorChord claim 3x ES mas sem validation em PT legal corpus desta dimensão.

**Razões descartadas (Opção C):**
- 2 search engines em paralelo (Meili + Qdrant) multiplicam superficie operacional. Reindex, monitoring, blue-green — tudo dobrado. Painel rejeitou unanimemente.
- RAM no VPS actual fica em 90%+ — sem folga para crawler bursts.

---

## 3. Componentes

### 3.1 Frontend (Next.js 16)

- `app/search/page.tsx` — recebe `searchParams.q + sort + hybrid_ratio (opcional)`. Hoje chama `/api/search`. Sem mudanças estruturais; adiciona render de snippets do `highlights.sumario` (já no payload mas não exibido).
- Indicador "ordenados por relevância semântica" quando `sort=relevance` AND hybrid live.

### 3.2 API Backend (FastAPI)

- `api/services/search_service.py` — refactor para incluir:
  - Embed query via HTTPX a `http://embedder:8001/embed` (single-text)
  - Construir Meili search request com `hybrid: {embedder: "serafim", semanticRatio: 0.5}`
  - Chamar Cohere Rerank após Meili (HTTPX, timeout 1.5s)
  - Fallback graceful + flag `reranked` na resposta
- `api/services/embed_service.py` (novo) — thin wrapper httpx client com retry + timeout
- `api/services/rerank_service.py` (novo) — wrapper Cohere com error handling + budget tracking
- `api/routers/search.py` — adiciona query param opcional `hybrid_ratio` (debug); default lido do env `DEFAULT_HYBRID_RATIO=0.5`

### 3.3 Embedder (novo container)

- Imagem custom Python 3.13 + `sentence-transformers` + `serafim-335m-portuguese-pt-sentence-encoder` HF model cached no build
- ASGI server (`uvicorn` + `fastapi` minimal app)
- Endpoint:
  - `POST /embed` — body `{"texts": ["query"]}` → response `{"embeddings": [[1024 floats]]}`
  - `POST /embed_batch` — body `{"texts": [...50]}` → batched inference (~10ms overhead/batch vs single)
  - `GET /health` — model loaded check
- Model lazy-loaded at startup (~3s); kept warm in memory
- CPU inference: ~80-120ms/single, ~200ms/batch-50 (target throughput 20 docs/s)
- Sem GPU (intencional, VPS limit)

### 3.4 Meilisearch v1.12+

- Settings extension:
  ```json
  {
    "embedders": {
      "serafim": {
        "source": "rest",
        "url": "http://embedder:8001/embed",
        "dimensions": 1024,
        "documentTemplate": "{{doc.sumario|truncate:2000}}",
        "request": {"texts": ["{{text}}"]},
        "response": {"embeddings": "{{embedding}}"}
      }
    }
  }
  ```
- Document payload acrescenta `_vectors.serafim` ou usa indexer-side embedding (decidir em Phase 2 — opção embedder-managed é mais limpa, opção indexer-managed dá controlo)
- Indexed via blue-green (script existente serve com small change para passar embeddings)

### 3.5 Cohere Rerank

- Modelo: `rerank-multilingual-v3.5`
- Limite documents por request: 100
- Token budget: ~2k tokens/doc (sumario + texto_integral_excerpt 500 chars)
- ~$2 per 1k searches → $6/mês a 100 q/dia
- API key armazenado em `/opt/togga/.env` como `COHERE_API_KEY`

### 3.6 PostgreSQL (sem mudanças)

- Não precisa de migração — embeddings ficam no Meili, não no Postgres (Opção A do PRD)
- Mas: nova vista materializada opcional `mv_search_eval_baseline` para o eval harness comparar contra dados estáveis sem race conditions (dado que prod muda continuamente)

### 3.7 Redis

- Cache invalidation considerada: ao reindex de embeddings, flush keys `search:*` (já é manual via admin endpoint, OK)

---

## 4. Pipeline de indexação

```
[1] daily-update / weekly full-reindex
  ↓
[2] crawler/scripts/index_meilisearch.py (modificado)
  ↓ for batch in fetch_acordaos():
[3]   prepare embedding text:
        - if sumario IS NOT NULL → sumario
        - else → texto_integral[:2000]
  ↓
[4]   POST /embed_batch (50 texts) → embedder
  ↓     embedder returns 50 vectors
[5]   for each doc, attach _vectors.serafim = vector
  ↓
[6]   meili.add_documents(batch_with_vectors)
  ↓
[7] Meili indexer (1.12 rewrite) processes batch
   - lexical fields → BM25 inverted index
   - vector field → HNSW index (binary quantized)
```

**Reindex completo (411k docs):**
- Sem embeddings: ~5 min (já existe)
- Com embeddings: 411k / 50 batch / 20 docs/s = ~410 batches × 2.5s = ~17 min embed + 5 min Meili ingest = **~22 min total**
- Target ≤ 30 min para reindex blue-green completo + delta sync

**Incremental (daily-update, ~100-500 docs/dia):**
- ~5s embed + ~5s ingest = invisível

---

## 5. Pipeline de query

```
[1] User digita "excecção por não cumprimento" na UI
[2] Frontend GET /api/search?q=excecção+por+não+cumprimento&sort=relevance
[3] FastAPI search_service.search_acordaos():
   [3.1] cache_key = hash(q, filters, hybrid_ratio=0.5)
   [3.2] Redis GET search:{cache_key} → MISS
   [3.3] POST embedder:8001/embed {"texts": ["excecção por não cumprimento"]}
         → embedding 1024-dim (latency ~100ms)
   [3.4] Meili search:
            index.search(q, {
              "hybrid": {"embedder": "serafim", "semanticRatio": 0.5},
              "vector": embedding,
              "limit": 100,
              "attributesToHighlight": ["sumario", "texto_integral"],
              ...
            })
         → 100 hits com hybrid score (latency ~80ms)
   [3.5] If RERANK_ENABLED:
            POST cohere/v1/rerank {
              "model": "rerank-multilingual-v3.5",
              "query": q,
              "documents": [hit.sumario + " " + hit.texto_integral[:500] for hit in hits],
              "top_n": 20
            }
         (latency target 300ms, timeout 1500ms)
         If timeout: log + return top-20 by hybrid score, flag reranked=false
   [3.6] Map hits → AcordaoSummary[] with highlights
   [3.7] Redis SET search:{cache_key} TTL 300
[4] Response with results, facets, total, flag reranked
[5] Frontend render results + highlight + indicador "relevância semântica"
```

**Latency budget (p95 target ≤ 800ms):**

| Step | p50 | p95 |
|---|---:|---:|
| Redis cache lookup | 2ms | 5ms |
| Embedder /embed | 80ms | 150ms |
| Meili hybrid search | 60ms | 120ms |
| Cohere rerank | 200ms | 400ms |
| Cohere fallback (~5% queries) | 0ms | 1500ms (timeout) |
| Response assembly | 5ms | 10ms |
| **TOTAL** | **~350ms** | **~700ms** |

Margem ~100ms para network jitter e Redis writes.

---

## 6. Modelo de dados (índice Meili)

### Document shape (após Phase 2)

```json
{
  "id": 933523,
  "tribunal": "STA",
  "processo": "01218/06.8BESNT",
  "data_sessao": 1779984000,
  "data_sessao_str": "2026-05-27",
  "data_sessao_precisao": "exact",
  "criado_em": 1779943037,
  "relator": "...",
  "votacao": "Unanimidade",
  "meio_processual": "...",
  "decisao_resumo": "...",
  "area_tematica": "Direito Civil",
  "sumario": "...",
  "texto_integral": "..." (truncated 5000 chars),
  "url_original": "https://dgsi.pt/...",
  "descritores": ["responsabilidade civil", "exceção de não cumprimento"],
  "_vectors": {
    "serafim": [0.043, -0.102, ..., 0.018]  // 1024 floats
  }
}
```

### Index settings (delta vs current)

```json
{
  "searchableAttributes": ["processo", "descritores", "sumario", "relator", "texto_integral"],
  "filterableAttributes": ["tribunal", "data_sessao", "criado_em", "relator", "area_tematica", "descritores", "meio_processual", "decisao_resumo"],
  "sortableAttributes": ["data_sessao", "criado_em"],
  "rankingRules": ["words", "typo", "proximity", "attribute", "sort", "exactness"],
  "pagination": {"maxTotalHits": 100000},
  "embedders": {
    "serafim": {
      "source": "rest",
      "url": "http://embedder:8001/embed",
      "dimensions": 1024,
      "documentTemplate": "{{doc.sumario|truncate:2000}}"
    }
  },
  "embedderSettings": {
    "serafim": {"binaryQuantization": true}
  }
}
```

**Nota:** `sort` movido de posição 1 para posição 5 nas `rankingRules` (PR #186 já validou que `sort=relevance` deixa Meili usar ordering natural; quando user pede sort=date, vai para tiebreaker mas relevance domina). Isto é mudança subtil mas importante.

---

## 7. Contratos / API changes

### `/api/search` (modificado)

**Query params:**
- `q` (str, required)
- `tribunal` (str, comma-sep)
- `area_tematica`, `relator`, `meio_processual` (str)
- `data_de`, `data_ate` (date ISO)
- `page` (int, default 1)
- `per_page` (int, default 20, max 50)
- `sort` (enum: `relevance|date|date_asc`, default `relevance`)
- `match` (enum: `any|all`, default `any`)
- **NOVO** `hybrid_ratio` (float 0.0-1.0, default 0.5) — apenas exposed em debug; UI normal usa default
- **NOVO** `rerank` (bool, default `true`) — debug toggle

**Response (extended):**

```json
{
  "total": 49896,
  "page": 1,
  "per_page": 20,
  "query": "excecção por não cumprimento",
  "facets": {...},
  "results": [
    {
      "id": "5215",
      "processo": "6751/22.1T8PRT.P1",
      "tribunal": "TRP",
      "data_sessao": "2025-12-12",
      "sumario": "...",
      "highlights": {
        "sumario": "...<mark>exceção de não cumprimento</mark>...",
        "texto_integral": "...<mark>art. 428</mark>..."
      },
      ...
    }
  ],
  "reranked": true,  // NOVO
  "hybrid_ratio": 0.5  // NOVO (echo do request)
}
```

### Novo `/admin/search-metrics` (FR-G2)

GET endpoint protegido. Retorna:
```json
{
  "last_1h": {
    "queries": 47,
    "p50_ms": 380,
    "p95_ms": 720,
    "p99_ms": 1400,
    "rerank_fallback_count": 2,
    "rerank_fallback_rate": 0.042,
    "cohere_cost_estimate_usd": 0.08
  },
  "last_24h": {...},
  "last_30d": {
    "queries": 32100,
    "cohere_cost_estimate_usd": 5.83
  }
}
```

---

## 8. Deployment topology

```
/opt/togga (Hetzner VPS, 4 vCPU, 7.6GB RAM, 80GB disk)

docker-compose.prod.yml services:
  - nginx        (reverse proxy)
  - frontend     (Next.js)         ~400MB RAM
  - api          (FastAPI)         ~250MB RAM
  - db           (Postgres 16)     ~800MB RAM
  - redis        (Redis 7)         ~150MB RAM
  - meilisearch  (1.12+)           ~1500MB RAM (was ~1100MB)
  - crawler     (Scrapy, on-demand)
  - embedder     (NEW, Serafim PT-PT)  ~1100MB RAM
                                   ~~~~~~~~~~~~~
                                   ~4200MB sustained
                                   ~3400MB headroom
```

**RAM budget OK** — atualmente ~3GB sustained, novo total ~4.2GB. Headroom 3.4GB para crawler bursts e file cache.

**Disk:**
- Meili index actual: ~3.5GB
- Pós-embeddings (binary quantized): ~5-6GB (estimate)
- Total disk usage: ~25GB / 80GB. OK.

**CPU:**
- Embedder: 1 vCPU sustained durante reindex (20%/dia idle), <5% sustained em query path (~100ms × 100 q/dia = 10s CPU-time/dia)
- Total CPU steady-state: ~30% média, picos a 80% durante reindex. OK.

---

## 9. Performance budget

| Cenário | Target p95 | Owner verifica em |
|---|---:|---|
| Search livre cold cache | ≤ 800ms | Phase 6 soak |
| Search livre warm cache | ≤ 50ms | Phase 6 soak |
| Reindex full 411k docs (blue-green) | ≤ 30 min | Phase 2 |
| Daily-update incremental embedding | ≤ +30s vs hoje | Phase 4 |
| Embedder /embed single | ≤ 150ms | Phase 1 |
| Embedder /embed_batch 50 | ≤ 2500ms | Phase 1 |
| Cohere rerank call | ≤ 400ms | Phase 4 |
| Cohere fallback rate | ≤ 5% | Phase 5 |

---

## 10. Observabilidade

### Logs estruturados

Cada query gera 1 linha JSON em `/var/log/togga-search.log`:

```json
{
  "ts": "2026-05-29T15:42:11.392Z",
  "user_id": 2,
  "query": "exceção de não cumprimento",
  "hybrid_ratio": 0.5,
  "filters": {"tribunal": ["STJ", "TRP"]},
  "embed_ms": 92,
  "meili_ms": 78,
  "rerank_ms": 245,
  "reranked": true,
  "total_ms": 423,
  "hits_returned": 20,
  "cache_hit": false
}
```

### Cron health check extension (FR-G3)

`coverage-health-check.sh` (PR #184) ganha uma nova verificação:
```bash
# E. Search health
rerank_failures=$(grep -c '"reranked":false' /var/log/togga-search.log)
queries_total=$(grep -c '"ts":' /var/log/togga-search.log)
rate=$(awk "BEGIN { print $rerank_failures / $queries_total }")
if rate > 0.10:
    violations+=("rerank fallback rate em última hora: ${rate}")
```

### Métrica agregada no admin

`/admin/search-metrics` (FR-G2) é alimentado por agregação over `/var/log/togga-search.log` last 1h/24h/30d.

---

## 11. Rollback strategy

### Por fase

| Phase | Fail mode | Rollback |
|---|---|---|
| Phase 1 (infra) | Meili 1.12 não arranca / index corrupto | `docker compose down meilisearch; restore /var/lib/meilisearch.bak; restart com imagem 1.6` |
| Phase 2 (embeddings) | Embedder lento / OOM / wrong dims | Disable `embedders` setting via Meili API; índice continua a servir lexical; deploy fix; re-embed |
| Phase 3 (hybrid retrieval) | Hybrid devolve pior que lexical | Env var `HYBRID_SEARCH_ENABLED=0` força `search_service.py` para path antigo; deploy reverte env |
| Phase 4 (rerank) | Cohere down / latency mata SLA | Env var `RERANK_ENABLED=0`; já há fallback graceful no código |
| Phase 5 (UX) | UI regression | Standard frontend rollback (PR revert) |

### Backup obrigatório antes de cada Phase

```bash
# Pré-Phase 1
tar -czf /var/lib/meilisearch.pre-phase1.tar.gz /var/lib/meilisearch
# Pré-Phase 2 (após Meili 1.12 + estável)
tar -czf /var/lib/meilisearch.pre-embeddings.tar.gz /var/lib/meilisearch
```

Manter 7 dias.

---

## 12. Architecture Decision Records (ADRs)

### ADR-S1: Hybrid Meili 1.12 vs Postgres Collapse

**Context:** Search redesign requer compreensão semântica. 3 caminhos viáveis.

**Decision:** Opção A (Meili 1.12 hybrid + Serafim + Cohere Rerank).

**Consequences:**
- (+) Time-to-feedback 2-3 semanas vs 6-8 (Postgres) ou 4-6 (Qdrant)
- (+) Mantém operational skill set actual (Meili reindex/blue-green)
- (+) Cabe no VPS sem upgrade
- (−) Vendor lock médio em Cohere (mitigado por fallback graceful + alternative bge-reranker self-host como backup)
- (−) Stack diverge da hipotética unificação Postgres futura — re-arquitectura possível mas com migration path planeado

### ADR-S2: Serafim PT-PT 335m como embedding model

**Context:** Precisamos de modelo PT-PT para evitar perda de qualidade contra modelos PT-BR ou multilingual genéricos.

**Decision:** Serafim PT-PT 335m (PORTULAN) como primary; BGE-M3 multilingual como fallback documented mas não deployed.

**Consequences:**
- (+) SOTA PT-PT per arXiv 2407.19527; cabe em CPU (1GB RAM, ~100ms latency)
- (+) Zero custo recorrente (self-host)
- (−) Não testado em corpus jurídico específico — validation em Phase 3 contra golden set é mandatória
- (−) Se Serafim PT-PT falha em queries categoria "spelling antigo" do golden set, precisamos switch para BGE-M3 + 2-3 dias dev extra

### ADR-S3: Cohere Rerank vs self-host

**Context:** Reranking top-100 → top-20 melhora recall@10 significativamente em legal retrieval.

**Decision:** Cohere Rerank 3.5 multilingual.

**Consequences:**
- (+) Zero ops, ~$6/mês a 100 q/dia, fallback graceful integrado
- (+) Multilingual cobre PT-PT sem fine-tuning
- (−) Cost scales linearly with queries — alert at $30/mês obrigatório
- (−) Cohere API outage = degraded search (top-100 lexical-hybrid sem rerank)
- (Fallback plan documentado:) bge-reranker-v2-m3 self-host em VPS adiciona ~300ms latency mas $0 — switch sem re-arquitectura

### ADR-S4: Embeddings dentro do Meili vs vector DB separado

**Context:** Meili 1.12 suporta vector field nativo; alternativa seria Qdrant standalone.

**Decision:** Vector field dentro do Meili.

**Consequences:**
- (+) Single source of truth, single reindex job, single backup
- (+) Hybrid scoring nativo (semanticRatio) sem aplicação fazer RRF manual
- (−) Meili HNSW menos optimizado que Qdrant para escala extrema (>10M vectors) — não relevante para 411k
- (−) Lock-in em Meili vector capabilities — migração futura para Qdrant requer re-arquitectura

### ADR-S5: Golden set como gate obrigatório

**Context:** Search quality é subjective; sem métricas, debates são opinião.

**Decision:** Phase 0 (golden set + baseline) bloqueia Phase 1+. Cada PR de Phase 2-5 reporta delta de métricas.

**Consequences:**
- (+) Decisões data-driven em vez de "parece melhor"
- (+) Regression test natural — qualquer mudança futura corre o harness
- (−) 12-20h de esforço humano de labelling antes de qualquer dev de infra
- (−) Risk: golden set biased se labeller único — mitigado em FR-A2 (diversificação obrigatória)

### ADR-S6: PT-PT specific vs multilingual fallback

**Context:** PT-PT vs PT-BR vs multilingual em modelos de embedding.

**Decision:** PT-PT default (Serafim); BGE-M3 multilingual fallback documented; OpenAI/Voyage hosted explicitamente fora.

**Consequences:**
- (+) Compromisso com PT-PT alinha com mercado-alvo (juristas portugueses)
- (+) Sem dependência de API externa para embeddings (zero recurring cost)
- (−) Se Serafim quality < BGE-M3 no golden set, ADR revisitado
- (−) PT-BR community models (Legal-BERTimbau) descartados — pode haver oversight; revisitar se PT-PT underperform

---

## Apêndice — Configuração actual vs nova

### `docker-compose.prod.yml` deltas

```yaml
services:
  meilisearch:
    image: getmeili/meilisearch:v1.12  # was v1.6
    # ... resto igual

  embedder:  # NEW
    build:
      context: ./embedder
      dockerfile: Dockerfile
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8001/health').read()"]
      interval: 30s
    deploy:
      resources:
        limits:
          memory: 1500M
        reservations:
          memory: 1000M
```

### `embedder/Dockerfile` (novo)

```dockerfile
FROM python:3.13-slim
RUN pip install --no-cache-dir sentence-transformers fastapi uvicorn
# Pre-pull model into image to avoid first-request delay
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('PORTULAN/serafim-335m-portuguese-pt-sentence-encoder')"
COPY app.py /app/app.py
WORKDIR /app
EXPOSE 8001
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8001"]
```

### env vars novos

```
COHERE_API_KEY=...
DEFAULT_HYBRID_RATIO=0.5
RERANK_ENABLED=1
HYBRID_SEARCH_ENABLED=1
COHERE_MONTHLY_BUDGET_USD=20
```

---

## Referências

- PRD `prd-togga-search-redesign.md` v1.0
- Research Agent report (2026-05-29) — Search Architecture for PT Legal Corpus
- `architecture.md` v1.0 (substituído parcialmente em §7)
- [Meilisearch v1.12 release notes](https://github.com/meilisearch/meilisearch/releases/tag/v1.12.0)
- [Serafim PT-PT 335m HF page](https://huggingface.co/PORTULAN/serafim-335m-portuguese-pt-sentence-encoder)
- [Cohere Rerank API](https://docs.cohere.com/docs/rerank-2)
