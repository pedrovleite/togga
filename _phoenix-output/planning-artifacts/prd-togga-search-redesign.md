# PRD — Search Redesign (Hybrid Lexical + Semantic + Rerank)

> Substituir o motor de pesquisa actual (Meilisearch v1.6 lexical) por
> uma arquitectura híbrida lexical + vector + rerank que entenda
> conceitos jurídicos compostos, normalize spelling pré/pós Acordo
> Ortográfico, e ordene por relevância semântica em vez de data.

**Versão:** 1.0
**Data:** 2026-05-29
**Autor:** Pedro (Product Owner) + Claude
**Estado:** Draft
**Origem:** feedback real de utilizador 2026-05-29 ("pesquisei *excecção por não cumprimento* e não encontrou coisas do género") + análise multi-agente (phoenix-party-mode round 2 com PM/Architect/Dev/QA/UX). Antecedido por hotfix UI default sort=relevance (PR #186) que tapou o sintoma mais visível mas não as causas estruturais.
**Substitui (parcialmente):** behaviour do Meili definido no `architecture.md §7 — Motor de Pesquisa`. Esta PRD não substitui a arquitectura geral, só o subsistema de search.

---

## 1. Problema

A pesquisa actual da Togga é lexical (BM25-style) sem normalização semântica nem compreensão de conceitos jurídicos compostos. 4 gaps mensuráveis:

| Gap | Sintoma observado | Causa estrutural |
|---|---|---|
| **G1 — Spelling reform 2008** | Phrase `"excecção de não cumprimento"` (pré-2008) devolve **1 hit**; phrase `"exceção de não cumprimento"` (pós-2008) devolve **327 hits**. Acordaos antigos invisíveis para utilizadores que escrevem moderno e vice-versa. | Sem mapeamento AO45↔AO90 no index/query. |
| **G2 — Conceitos jurídicos compostos** | `exceção de não cumprimento` (livre, sem aspas) devolve **49 896 hits**, dominados por documentos onde só `exceção` ou só `não` aparecem isoladamente. Top-5 inclui acordaos sem relação com o conceito. | Tokenização bag-of-words sem reconhecimento de unidades semânticas multi-palavra. |
| **G3 — Sem compreensão semântica** | Query `incumprimento contratual` (sinónimo conceptual) não traz acordaos que falem de `exceção de não cumprimento` apesar de serem o mesmo conceito jurídico (art. 428 CC). | BM25 puro não captura sinonímia semântica. |
| **G4 — Ranking por data dominava** | (Já fixado parcialmente pelo PR #186, mas BM25 sozinho ainda devolve ordenação fraca em queries jurídicas curtas.) | Meili lexical sem rerank semântico, mesmo com `sort=relevance`. |

**Impacto no produto:** advogados que pesquisem conceitos clássicos (responsabilidade civil médica, abuso de direito, enriquecimento sem causa) vêem listas com milhares de hits sem relevância aparente. A Togga compete contra vLex e Westlaw onde o ranking semântico é norma desde 2023. Em fase de PMF validation, search quality fraca mata a primeira impressão dos Pro users.

**Validação independente:** smoke test 2026-05-29 contra prod confirmou:
- phrase search funciona (top-3 perfeitos)
- ranking lexical do Meili **isolado** não consegue trazer hits relevantes ao topo
- gap não é UI nem indexação básica — é falta de modelo semântico

---

## 2. Objectivos

- **OBJ-1**: search devolve top-10 dominado por acordaos sobre o conceito pesquisado, não por sobreposição lexical acidental
- **OBJ-2**: query em spelling AO45 ou AO90 indistintamente devolve o mesmo conjunto de hits (±5% overlap)
- **OBJ-3**: query com sinónimo conceptual (`incumprimento contratual`) traz acordaos com termo canónico (`exceção de não cumprimento`) no top-10
- **OBJ-4**: latência p95 search end-to-end ≤ 800ms (vs ~150ms hoje; budget extra para vector + rerank)
- **OBJ-5**: golden set de queries reais com métricas baseline + post-deploy mensuráveis
- **OBJ-6**: stack continuável (sem vendor lock-in que impeça migração futura para Postgres-collapse se PMF justificar)
- **OBJ-7**: arquitectura cabe no VPS actual (4 vCPU, 7.6GB RAM) sem upgrade de plano

---

## 3. Personas e use cases

**P1: Advogado em revisão de tese (Carlos, 32)** está a pesquisar jurisprudência sobre *responsabilidade pré-contratual*. Digita o termo na barra. Espera ver no top-5 acordaos do STJ landmark sobre o tema, independente de data. Não usa aspas, não pensa em sintaxe. Hoje vê 30k hits ordenados por data.

**P2: Juíza recém-nomeada (Sofia, 38)** procura *exceção de não cumprimento* para preparar despacho. Espera resultados que mencionem o conceito no sumário, com casos do STJ antes de 2010 incluindo spelling antigo. Hoje a phrase com aspas dá-lhe 327 hits relevantes mas só se souber usar aspas — o que não sabe.

**P3: Académico (Helena, 58)** investiga *abuso de direito* para artigo doutrinário. Quer ver acordaos com a frase exacta no sumário (ranking estrito) e variantes semânticas próximas (ranking expandido). Hoje vê milhares de hits onde "direito" ou "abuso" aparecem isoladamente.

**P4: Estudante de Direito (Tiago, 22)** pesquisa *incumprimento contratual* — termo que aprendeu no manual. Espera ser educado sobre o conceito canónico jurisprudencial (*exceção de não cumprimento*) através dos resultados. Hoje vê acordaos sobre incumprimento qualquer, sem ligação ao conceito específico do art. 428 CC.

---

## 4. Requisitos Funcionais

### 4.1 Golden set e métricas (FR-A) — bloqueante de tudo o resto

- **FR-A1**: novo módulo `crawler/scripts/search_eval/`:
  - `golden_set.json` — 50 queries reais com 3 níveis de relevância (`relevant`, `partial`, `not_relevant`) por acórdão, ≥10 julgados por query
  - `eval_harness.py` — corre queries contra Meili prod (read-only), calcula `recall@10`, `MRR`, `nDCG@10`
  - `baseline-2026-05-29.json` — snapshot inicial das métricas antes de qualquer mudança
- **FR-A2**: queries do golden set cobrem 5 categorias balanceadas (10 cada):
  - Conceitos clássicos (`responsabilidade pré-contratual`, `enriquecimento sem causa`, `abuso de direito`, ...)
  - Spelling antigo (`excecção…`, `acção penal`, `protecção de dados`, ...)
  - Sinónimos conceptuais (`incumprimento contratual` esperando `exceção de não cumprimento`)
  - Artigos legais (`art. 428 CC`, `art. 762 CC`, ...)
  - Procurar por descritores (`responsabilidade objectiva`, ...)
- **FR-A3**: relevance labels feitos por humano com background jurídico — Pedro contribui ou trainee jurista. Cada query 15-25 min. Total 12-20h de esforço humano. Pode ser feito em paralelo ao dev infra (Epic 2).
- **FR-A4**: harness corre via `python -m crawler.scripts.search_eval.eval_harness --golden=...`, output JSON + markdown report
- **FR-A5**: nenhum PR de Epic 2-6 sai sem reportar delta de métricas vs baseline

### 4.2 Infrastructure upgrade (FR-B)

- **FR-B1**: Meilisearch upgrade `v1.6` → `v1.12+` (latest stable na altura de implementação). Major version jump; requer reindex completo. Blue-green deploy a manter prod sem downtime.
- **FR-B2**: novo container `embedder` no `docker-compose.prod.yml`, expondo HTTP API local para gerar embeddings on-demand (search-time) e em batch (index-time). Imagem custom Python ASGI servindo Serafim PT-PT 335m sentence encoder via `sentence-transformers`.
- **FR-B3**: persistência dos embeddings indexed dentro do próprio Meili (Meili 1.12 suporta `embeddings` field nativo — não precisa de vector DB externo).
- **FR-B4**: integração Cohere Rerank API (`rerank-multilingual-v3.5`) no API backend para rerank top-100 → top-10. API key como env var. Fallback graceful se Cohere down: skip rerank, devolve hybrid scores raw.

### 4.3 Indexação de embeddings (FR-C)

- **FR-C1**: novo campo `embedding_sumario` (vector 1024-dim Serafim) por acórdão. Gerado a partir de `sumario` (com fallback para primeiros 2000 chars de `texto_integral` se `sumario IS NULL`).
- **FR-C2**: `index_meilisearch.py` (e `meili_bluegreen.py` por extensão) chama embedder API em batch (50 docs/req) para popular `embedding_sumario`.
- **FR-C3**: tempo de reindex completo (411k docs): ≤ 6h em VPS actual com Serafim CPU. Throughput target ≥ 20 docs/segundo no embedder.
- **FR-C4**: incremental reindex (daily-update) gera embeddings só para acordaos novos/modificados (`atualizado_em > watermark`).
- **FR-C5**: idempotência — re-correr full reindex sobre o mesmo dataset produz embeddings determinísticos (modelo Serafim em CPU sem GPU randomness).

### 4.4 Hybrid retrieval (FR-D)

- **FR-D1**: configurar Meili index com `embedders` setting apontando para o embedder local + dimensão 1024.
- **FR-D2**: `search_service.py` adiciona parâmetro `hybrid_ratio` (0.0=puro lexical, 1.0=puro semântico, default 0.5) passado a Meili via `hybrid: {embedder: "serafim", semanticRatio: X}`.
- **FR-D3**: query do user é embedded server-side via embedder API antes de chamar Meili (não enviar texto crú, evita re-tokenização inconsistente).
- **FR-D4**: limit antes do rerank: 100 hits. Limit final: 20 (1 página). Pagination subsequente re-corre lexical+semantic+rerank.
- **FR-D5**: caching do hybrid result em Redis com TTL 5min — mesma chave que actual + `hybrid_ratio` no hash.

### 4.5 Reranking (FR-E)

- **FR-E1**: top-100 do hybrid → Cohere Rerank API (`model: "rerank-multilingual-v3.5"`, `documents: [sumario+texto_integral_excerpt]`, `top_n: 20`).
- **FR-E2**: budget Cohere — at 100 queries/dia esperado, ~$6/mês. Alert se exceder $30/mês.
- **FR-E3**: rerank é optional (`?rerank=false` URL param para debug). Default ON.
- **FR-E4**: timeout Cohere: 1.5s. Fallback: devolver top-20 do hybrid sem rerank + flag `reranked=false` na resposta.
- **FR-E5**: scores expostos no debug mode (`?debug=true`): lexical_score, semantic_score, hybrid_score, rerank_score.

### 4.6 UX integration (FR-F)

- **FR-F1**: snippets — `attributesToHighlight` já configurado backend; adicionar render no frontend `app/search/page.tsx` para mostrar 200 chars de sumário com `<mark>` highlight do termo. Já há infra parcial pelo `_formatted` no `search_service.py:111`.
- **FR-F2**: indicador "ordenados por relevância semântica" no header dos resultados (substituir o `(ordenados por relevância)` actual do PR #186).
- **FR-F3**: facets de conceitos jurídicos — quando hybrid identifica conceito canónico, agrupar resultados (deferred para Epic 6, pode ficar fora deste PRD).
- **FR-F4**: opcional `?hybrid_ratio=` slider para debug — não exposto no UI normal.

### 4.7 Observabilidade (FR-G)

- **FR-G1**: logs em `/var/log/togga-search.log` com: timestamp, query, hybrid_ratio, hits_count, rerank_latency_ms, end_to_end_ms.
- **FR-G2**: novo endpoint admin `/admin/search-metrics` mostrando p50/p95/p99 latency + Cohere call count + rerank fallback rate.
- **FR-G3**: extender o `coverage-health-check.sh` (PR #184) com alerta se `rerank_fallback_rate > 10%` em 1h (sinal de Cohere down ou rate limit).

---

## 5. Requisitos não-funcionais

- **NFR-1**: p95 latency end-to-end ≤ 800ms (target). p99 ≤ 1500ms.
- **NFR-2**: cabe no VPS actual sem upgrade de plano (4 vCPU, 7.6GB RAM). Estimativa: Serafim CPU usa ~1GB RAM + 1 vCPU sustained; Meili 1.12 + embeddings ~+30% memory vs hoje; total target ≤ 6GB used.
- **NFR-3**: custo recorrente externo ≤ $20/mês (Cohere). Budget hardcap via env var.
- **NFR-4**: zero downtime do search durante o upgrade (blue-green via `meili_bluegreen.py` já existente).
- **NFR-5**: rollback simples — se métricas pioram pós-deploy, switch para Meili 1.6 read-only via DNS/load balancer; restore index v1 (mantido durante 7 dias pós-swap).
- **NFR-6**: PT-PT específico no embedder — não usar modelo PT-BR mainstream (LegalBench.PT confirma significância da diferença).

---

## 6. Não-objectivos

- **NObj-1**: substituir Meili por Postgres+pgvector+VectorChord (Opção 1B do research). Out-of-scope, considerado para v2 se PMF justificar.
- **NObj-2**: chat-bot LLM por cima da pesquisa. Out-of-scope, há study separado em `_phoenix-output/studies/chat-ai-acordao.md`.
- **NObj-3**: re-ranking via cross-encoder self-host. Cohere é trade-off intencional para evitar GPU.
- **NObj-4**: synonyms manualmente curados para conceitos jurídicos. Embeddings semânticos cobrem o mesmo caso sem ceiling fixo.
- **NObj-5**: AO45↔AO90 normaliser deterministic (porting PHP→Python). Embeddings cobrem-no via contexto; testar em FR-A2 spelling-old queries antes de adicionar esforço.
- **NObj-6**: re-arquitectura de outras features (alertas, descritores, admin). Independentes.

---

## 7. Success criteria (acceptance gate de produção)

| Métrica | Baseline (Meili 1.6 lexical) | Target pós-deploy | Bloqueante? |
|---|---:|---:|---|
| `recall@10` (golden set, queries categoria "conceitos clássicos") | medir em FR-A | ≥ +30 pp absoluto | sim |
| `recall@10` (categoria "spelling antigo") | medir em FR-A | ≥ +50 pp absoluto | sim |
| `recall@10` (categoria "sinónimos conceptuais") | medir em FR-A | ≥ +40 pp absoluto | sim |
| `MRR` (overall) | medir em FR-A | ≥ +0.15 absoluto | sim |
| `nDCG@10` (overall) | medir em FR-A | ≥ +0.10 absoluto | não bloqueante (informativo) |
| p95 latency end-to-end | ~150ms | ≤ 800ms | sim (hard cap) |
| Cohere monthly cost | $0 | ≤ $20 | sim |
| `rerank_fallback_rate` | n/a | ≤ 5% em prod (7d soak) | sim |
| Disk usage (Meili index) | medir | ≤ 2× actual | não bloqueante |

Se alguma métrica bloqueante falha, hold deploy + iterar (epics 4/5 são onde provavelmente ajustar parâmetros).

---

## 8. Phases / cronograma

| Phase | Duração | Conteúdo | Saída |
|---|---|---|---|
| **Phase 0 — Golden set & baseline** | 4-5 dias | FR-A1 a FR-A4. Curar 50 queries + 10 labels cada = ~15h humano + 8h dev. | Baseline JSON. Aprovação do PO para avançar Phase 1. |
| **Phase 1 — Infrastructure** | 5-7 dias | FR-B1 (Meili upgrade) + FR-B2 (embedder container) + FR-B3 (vector field in index). Reindex completo. | Meili 1.12 em prod com índice vazio do embedding field. |
| **Phase 2 — Embedding population** | 2-3 dias | FR-C1 a FR-C5. Backfill embeddings 411k docs via batch embedder calls. | Índice Meili com `embedding_sumario` populado. |
| **Phase 3 — Hybrid retrieval** | 3-4 dias | FR-D1 a FR-D5. Query path integrado. UI ainda recebe top-20 sem rerank. | Hybrid search live, métricas FR-A re-medidas. |
| **Phase 4 — Reranking** | 2-3 dias | FR-E1 a FR-E5. Integração Cohere + fallback. | Reranking live atrás de feature flag (`RERANK_ENABLED=1`). |
| **Phase 5 — UX integration & observability** | 3-4 dias | FR-F + FR-G. Snippets, indicador de modo, métricas admin. | Deploy completo. Pedro valida UX em prod. |
| **Phase 6 — Soak & acceptance** | 7 dias | Monitorizar métricas, ajustar `hybrid_ratio` se necessário, validar success criteria. | Go/no-go decision documentada. |

**Total wall time:** ~4-5 semanas calendar, com Pedro como único dev a meio tempo.

---

## 9. Riscos

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| Serafim CPU latency > 200ms/query mata NFR-1 | Média | Alto | Benchmark cedo em Phase 0; se falha, fallback para Cohere/Voyage hosted embedding (~$15/mês). |
| Embeddings indexed crescem disco em factor 3-5x | Alta | Médio | Quantização int8 no Meili 1.12 reduz 4x; medir em Phase 2. |
| Meili 1.12 upgrade tem bug regressivo não documentado | Baixa | Alto | Phase 1 testa em índice paralelo antes de swap. Rollback documentado em NFR-5. |
| Golden set é viesado (queries de Pedro só) | Média | Médio | Diversificar: 10 queries de Pedro + 10 sugeridas por trainee + 10 do log de queries reais (após anonimização) + 20 das categorias canónicas. |
| Cohere muda pricing / rate limit | Baixa | Médio | Fallback graceful (FR-E4); cost alert NFR-3. Path alternativo: bge-reranker-v2-m3 self-host (~+300ms latência mas $0). |
| PT-PT vs PT-BR — Serafim 335m fine-tune é BR-influenced | Média | Médio | Validar com queries categoria "spelling antigo" — Serafim recente claim PT-PT mas validar empiricamente. Fallback: BGE-M3 multilingual. |
| Custo total VPS sobe (CPU sustained pelo embedder) | Baixa | Baixo | Monitorar em Phase 3; upgrade Hetzner CPX31 → CPX41 (+€10/mês) se necessário. |

---

## 10. Open questions

- **OQ-1**: golden set labels feitos por Pedro sozinho ou envolvemos um trainee jurista? Impacta wall time da Phase 0.
- **OQ-2**: Cohere account já existe ou criar? Onboarding ~1h.
- **OQ-3**: `embedder` container expõe HTTP API ou comunica via Unix socket / shared volume com API? HTTP é mais simples mas adiciona ~5-10ms latency.
- **OQ-4**: incluir Phase 5 (UX snippets) no scope deste PRD ou diferir para PRD UX próprio? Decisão UX: tatiana sugeriu acoplar mas pode ser fora.
- **OQ-5**: feature flag global `HYBRID_SEARCH_ENABLED` no início + dual-path durante 1-2 semanas para A/B com utilizadores reais? Custo: complexidade extra no `search_service.py`. Vantagem: rollback sem reindex.
- **OQ-6**: aceitar PT-BR fallback (BGE-M3) se Serafim PT-PT não cumprir métricas, ou ficar com lexical + synonyms hand-curated?

---

## 11. Apêndice — Referências

- Research report (Agent, 2026-05-29) consolidado neste PRD
- [Meilisearch hybrid search](https://www.meilisearch.com/products/hybrid-search)
- [Serafim PT-PT 335m sentence encoder (HF PORTULAN)](https://huggingface.co/PORTULAN/serafim-335m-portuguese-pt-sentence-encoder)
- [LegalBench.PT (arXiv 2502.16357)](https://arxiv.org/abs/2502.16357)
- [Cohere Rerank docs](https://docs.cohere.com/docs/rerank-2)
- PRs antecedentes nesta sessão: #182, #183, #184, #185, #186
