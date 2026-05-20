# PRD — Togga Multi-Acórdão por Processo

> Corrigir bug arquitectural na schema `acordaos`: a UNIQUE constraint
> actual `(tribunal, processo)` colapsa múltiplos acórdãos legítimos do
> mesmo processo num único row, perdendo dados silenciosamente.
> Evidência empírica (TC tc_official, 2026-05-20): 5 de 6 amostras
> mostram acórdãos genuinamente DISTINTOS (diferente n_documento, OU
> diferente data_sessao, OU texto com 30× diferença de tamanho) a
> partilhar o mesmo `processo`. Ratio `rows / unique_proc = 1.000` em
> todos os 12 (tribunal, source) → confirmação dura. Esta PRD entrega
> nova unique key, migration safe, frontend list view, re-crawl e
> data-loss audit cross-tribunal.

**Versão:** 1.1 (post-validation)
**Data:** 2026-05-20
**Autor:** Pedro (Product Owner) — Phoenix workflow
**Estado:** Validated, ready for epics-and-stories

**Changelog:**
- v1.0 (2026-05-20): Initial draft post party-mode
- v1.1 (2026-05-20): Edits após `phoenix-validate-prd` — resolvidos
  BL-1 (dirty data remediation), BL-2 (n_doc NULL rates validated),
  MA-1..6 (rollback SQL, feature flag, Meili guard, sample size,
  SEO, QA), MI-1..5 e NI-1..3
**Origem:** investigação 2026-05-20 disparada por audit residual TC
tc_official (recovery v3 ainda mostrava 4,366 "missing" hex IDs após
+1,533 inserts new). Pergunta crítica do PO: *"esses são dois URLs com
exactamente o mesmo acordão?"*. Sample 6 amostras → 5 distinct →
revelação de bug arquitectural. Esta PRD NÃO sobrepõe
`prd-togga-coverage-gap.md`, `prd-togga-backfill-efficiency.md` ou
`prd-togga-backfill-acceleration.md` — é separado, ataca uma camada
diferente (data model, não cobertura).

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
12. [Apêndice A — Decisão de Unique Key](#apêndice-a--decisão-de-unique-key)
13. [Apêndice B — Amostra empírica](#apêndice-b--amostra-empírica)

---

## 1. Visão e Objectivos

### Visão

Os PRDs anteriores trataram **capacidade** (Phase 1: 45k/dia),
**eficiência** (Phase 2: noop < 20%) e **cobertura** (Phase 3:
diagnóstico cursor jump + recovery). Este PRD ataca uma camada
distinta: a **integridade dos dados que efectivamente chegam ao DB**.

Mesmo com 100% de cobertura por `processo`, estamos a perder acórdãos
porque um processo no TC pode ter:
- Decisão sumária + plenário (n_documentos diferentes)
- Decisão original + esclarecimento (data_sessao diferente)
- Versão curta + versão completa (text length 30× diferente)

O nosso UPSERT `ON CONFLICT (tribunal, processo)` colapsa-os todos no
último row escrito. O frontend mostra 1, o utilizador nunca vê os
outros. Não há sinal de erro — silent data loss.

Esta phase entrega:

- **Quantificação cross-tribunal** do data loss histórico
  (`data_loss_audit.py` — **200 amostras** × 12 tribunal+source, Wilson 95% CI).
- **Migration safe** do schema: trocar UNIQUE `(tribunal, processo)`
  por `(tribunal, source, url_original)` sob load, 0 downtime.
- **Pipeline updated**: `ON CONFLICT (tribunal, source, url_original)`,
  preserva comportamento de hash-diff content-preserving (PR #133/#134).
- **Frontend `/processo/{X}` retorna lista**: UI renderiza N acórdãos
  com discriminator visual (decisão sumária vs plenário, datas).
- **Re-crawl alvo**: TC tc_official obrigatório (gap confirmado ~3.6k);
  DGSI condicional ao data_loss_audit (se < 5% distinct, skip).
- **Meilisearch re-index**: reflectir nova estrutura sem downtime de
  search (swap index).

### Objectivos

- **OBJ-1:** Schema permite múltiplas rows por `(tribunal, processo)`.
  Criterio: post-migration, `acordaos_tribunal_processo_key` não existe;
  nova `acordaos_url_unique` UNIQUE `(tribunal, source, url_original)`
  existe; pipeline insere sem error em pelo menos 2 distinct acórdãos
  com mesmo processo (test caso real do TC tc_official).
- **OBJ-2:** Data-loss audit quantifica distinct rate por
  (tribunal, source). Critério: `data_loss_audit.py` corre cross-tribunal,
  gera relatório com %distinct, decisão de re-crawl scope é
  data-driven (não palpite).
- **OBJ-3:** TC tc_official cresce em rows ≥ +3,000 após migration +
  re-crawl (esperado por extrapolação 83% × 3,624 missing distinct).
  Critério: `SELECT COUNT(*) WHERE tribunal='TC' AND source='tc_official'`
  pre vs post-re-crawl mostra delta ≥ 3,000.
- **OBJ-4:** Frontend `/processo/{X}` renderiza ≥ 1 row sempre (caso 1
  acórdão) e ≥ 2 rows para os casos confirmados de multi-acórdão.
  Critério: e2e test com proc=1059/04 mostra 2 cards distinct.
- **OBJ-5:** Search Meilisearch continua a funcionar durante e após
  migration. Critério: 0 downtime de pesquisa (swap index pattern);
  query "novo acórdão hoje" retorna results ≤ 1s pre, durante e post.
- **OBJ-6:** Pipeline non-regression no comportamento content-preserving
  do PR #133. Critério: hash diff continua a ditar UPDATE; rows com
  hash unchanged ficam noop; rows com new url_original criam nova row.
- **OBJ-7:** 0 disrupção SLA daily-update durante migration e re-crawl.
  Critério: novos publicados em DGSI durante o período entram em DB ≤ 24h, p95.

### Não-objectivos desta versão

- Reescrever frontend search results page.
- Mudar Meilisearch para outro engine.
- Implementar versioning histórico (mantém só latest row por
  url_original — não rastrear updates de conteúdo ao longo do tempo).
- Detectar relação entre acórdãos (e.g. "este é esclarecimento daquele")
  — apenas mostrá-los lado a lado.
- Migrar a chave UNIQUE para outras tabelas além de `acordaos` (e.g.
  `acordao_descritores` mantém FK por id, sem alteração).

---

## 2. Diagnóstico — evidência

### 2.1 Schema actual

```sql
\d acordaos
Indexes:
    "acordaos_pkey" PRIMARY KEY, btree (id)
    "acordaos_tribunal_processo_key" UNIQUE CONSTRAINT, btree (tribunal, processo)
    "acordaos_url_original_key" UNIQUE CONSTRAINT, btree (url_original)
```

A constraint `(tribunal, processo)` força 1:1. O `url_original` UNIQUE
global já existe mas é redundante (tribunal está implícito no URL e
nunca dois tribunais partilham URLs).

### 2.2 Ratio rows/unique_proc

Query realizada 2026-05-20 15:30 UTC:

```
 tribunal |   source    | rows  | unique_proc | ratio
----------+-------------+-------+-------------+-------
 STA      | dgsi        | 65379 |       65379 | 1.000
 STJ      | dgsi        | 68654 |       68654 | 1.000
 TC       | dgsi        |  5582 |        5582 | 1.000
 TC       | tc_official | 24865 |       24865 | 1.000
 TCAN     | dgsi        | 14172 |       14172 | 1.000
 TCAS     | dgsi        | 24543 |       24543 | 1.000
 TCON     | dgsi        |  1209 |        1209 | 1.000
 TRC      | dgsi        | 16318 |       16318 | 1.000
 TRE      | dgsi        | 17759 |       17759 | 1.000
 TRG      | dgsi        | 15246 |       15246 | 1.000
 TRL      | dgsi        | 56773 |       56773 | 1.000
 TRP      | dgsi        | 62557 |       62557 | 1.000
```

**Ratio = 1.000 em todos os 12.** Mecanicamente impossível ter
multi-acórdão; significa silent collapse via UPSERT.

### 2.3 Amostra empírica TC tc_official

Script `compare_republications.py` corrido em 6 URLs aleatórias do
`tc_missing_v3.txt` cujo `processo` já está em DB. Output:

```
 # Verdict   processo     DB(ndoc, len, data)                MISSING(ndoc, len, data)
 1 SAME      201/96       (201/96, 1042c, 1996-02-28)        (201/96, 1042c, 1996-02-28)
 2 DISTINCT  252/10       (252/10, 10229c, 2010-01-01)       (252/10, 10229c, 2010-06-18)
 3 DISTINCT  568/07       (568/07, 21249c, 2007-06-20)       (568/07, 21249c, 2007-11-14)
 4 DISTINCT  1059/04      (199/06, 6031c, 2006-03-16)        (91/06, 1009c, 2006-02-02)
 5 DISTINCT  318/93       (318/93, 38070c, 1993-05-05)       ('', 1350c, 1993-11-04)
 6 DISTINCT  338/92       (338/92, 15620c, 1992-12-10)       (338/92, 15620c, 1992-10-27)
```

Análise:
- **#4 (1059/04)**: dois acórdãos com **n_documentos diferentes**
  (199/06 vs 91/06) e tamanhos muito diferentes (6,031c vs 1,009c).
  Genuinamente dois acórdãos legítimos. Estamos a manter só um.
- **#5 (318/93)**: DB tem texto completo (38k chars), missing tem
  versão curta (1.4k chars). Pode ser sumário vs corpo completo, pode
  ser decisão sumária. **Em ambos os casos, perdemos dados.**
- **#2, #3, #6**: same n_documento mas diferente `data_sessao`. Casos
  ambíguos: pode ser revisão da mesma decisão (mantém n_doc), pode ser
  erro de parsing de data. **Precisa investigação adicional.**

### 2.4 Hipótese sobre DGSI

Sample anterior em TRL (PR #135 work, 2026-05-19): 20/20 URLs missing
eram republicações true (`processo` + `n_documento` + `data_sessao` +
`texto_integral` idênticos, só hex doc_id diferente no URL).

**Hipótese**: DGSI Lotus Notes publica o MESMO acórdão sob múltiplos
hex doc_ids (causa: re-publish após edit, version control interno do
DGSI). TC tc_official tem semântica diferente: cada `YYYYNNNN.html` é
um documento distinto, e múltiplos podem referenciar o mesmo
`Processo n.º X/YY`.

**Por confirmar**: sample 200 amostras × cada DGSI tribunal antes de
decidir scope da migration. Possíveis cenários:
1. **DGSI 0% distinct** (hipótese forte): migration ataca só TC
   tc_official. Re-crawl alvo (6-12h). Outros tribunais ficam como
   estão.
2. **DGSI 1-5% distinct** (cenário misto): migration cross-tribunal
   por segurança, re-crawl alvo a TRC/TCAN/etc (lower priority).
3. **DGSI > 5% distinct** (cenário pessimista): migration urgent,
   re-crawl massivo dias.

A decisão entre 1/2/3 é gating step que NÃO pode ser saltado.

### 2.5 `n_documento` NULL rate por tribunal (validation BL-2)

Query realizada 2026-05-20 16:55 UTC para validar que opção (b)
`(tribunal, source, processo, n_documento)` é viável:

```
 tribunal |   source    | total | null_or_empty | pct_null
----------+-------------+-------+---------------+----------
 STA      | dgsi        | 65379 |             0 |     0.00
 STJ      | dgsi        | 68654 |         18225 |    26.55
 TC       | dgsi        |  5582 |             0 |     0.00
 TC       | tc_official | 24865 |          4979 |    20.02
 TCAN     | dgsi        | 14172 |         14172 |   100.00  ⚠️
 TCAS     | dgsi        | 24543 |         24543 |   100.00  ⚠️
 TCON     | dgsi        |  1209 |             0 |     0.00
 TRC      | dgsi        | 16318 |         16254 |    99.61  ⚠️
 TRE      | dgsi        | 17759 |         17759 |   100.00  ⚠️
 TRG      | dgsi        | 15246 |             5 |     0.03
 TRL      | dgsi        | 56773 |            20 |     0.04
 TRP      | dgsi        | 62557 |             0 |     0.00
```

**Conclusão**: 4 tribunais com `n_documento` 100% NULL (TCAN, TCAS,
TRE) ou ~100% (TRC). Opção (b) usando `n_documento` como discriminator
é **inviável** — chave seria sempre NULL nesses tribunais.
**Opção (a) `(tribunal, source, url_original)` confirmada como única
viável.**

### 2.6 Impact estimado se ratio TC se estende a DGSI

Hipotético (worst case 80% distinct cross-tribunal):

| Tribunal | Rows actuais | Perdidos estimados (80%) | Pós-migration |
|---|---|---|---|
| STJ | 68,654 | ~55,000 | ~123,000 |
| TRP | 62,557 | ~50,000 | ~112,000 |
| TRL | 56,773 | ~45,000 | ~101,000 |
| ... | | | |
| **Total** | **415,000** | **~330,000** | **~745,000** |

Isto é o cenário paranoico. Realidade provavelmente bem menor para
DGSI. **Mas exactamente porque há tanta incerteza, OBJ-2 é mandatory
gating.**

---

## 3. Personas

### 3.1 Linus (Dev/Architect)

Responsável pela migration. Preocupado com:
- Lock duration na ALTER TABLE em prod (415k rows).
- Pipeline ON CONFLICT mudança sem regressão.
- Re-crawl não corromper data existente.

Quer: migration script atómico, rollback plan, testes.

### 3.2 Grace (PM)

Responsável por priorização. Preocupada com:
- Frontend mostrar lista é breaking change UX.
- Re-crawl pode demorar dias se DGSI > 5%.
- Cost benefit: vale a pena migrar DGSI se < 5%?

Quer: data_loss_audit numbers ANTES de decidir scope.

### 3.3 Margaret (QA)

Responsável por validar. Preocupada com:
- Meilisearch re-index possivelmente downtime.
- Frontend assumptions de `.findOne()` espalhadas.
- E2e tests de search após migration.

Quer: test plan documentado, smoke tests, monitoring de error rate.

### 3.4 Patricia (utilizadora de jurisprudência)

Persona externa. Quer:
- Pesquisar `/processo/1059/04` e ver TODOS os acórdãos relacionados.
- Distinguir decisão sumária de plenário visualmente.
- Não perder a versão completa em favor da sumária.

---

## 4. Requisitos Funcionais (FR)

### FR-A — Data-Loss Audit (Gating) [P0]

- **FR-A1** Script `crawler/scripts/data_loss_audit.py` para cada (tribunal,
  source) que ainda tem URLs missing após recovery: amostra **N=200** URLs
  aleatórias (sample seed=42 fixed para reproducibilidade), fetcha, parseia,
  compara com DB row do mesmo processo. Classificação por amostra: `SAME`
  (n_doc igual, data igual, len ratio > 0.9) / `DISTINCT` (qualquer um
  diferente) / `SKIPPED` (fetch/parse fail). Justificação N=200: para
  populações 1k–65k rows com confidence 95%, Wilson interval dá ±6%
  margin — suficiente para distinguir thresholds 5% vs 20%. Custo total
  ~20min wall (200 × 12 × ~0.5s incl. delay 1.5s para TC, 1s para DGSI).
- **FR-A2** Output relatório `_phoenix-output/studies/data-loss-audit-{date}.md`
  com tabela `tribunal | source | n_samples | %distinct | %same | %skipped
  | wilson_lower | wilson_upper`. Inclui sample seed usado.
- **FR-A3** Decisão scope-migration:
  - %distinct (Wilson upper bound) < 5% → migration NOT prioritised para
    esse tribunal (defer a um cron mensal "drift check")
  - 5% ≤ %distinct < 20% → migration cross-tribunal, re-crawl
    prioridade baixa
  - %distinct ≥ 20% → migration urgent, re-crawl alvo
- **FR-A4** Caso `%skipped > 30%` num (tribunal, source), abort decisão
  e re-correr audit (rate limit ou outro problema). Não decidir com
  amostra incompleta.

### FR-B — Migration Schema [P0]

- **FR-B1** Migration `db/migrations/023_unique_url_original.sql`
  usando pattern `CREATE INDEX CONCURRENTLY` + `ATTACH` para minimizar
  lock (reduz de minutos para milisegundos):
  ```sql
  SET lock_timeout = '120s';

  -- step 1: drop old constraint (fast)
  ALTER TABLE acordaos DROP CONSTRAINT IF EXISTS acordaos_tribunal_processo_key;

  -- step 2: build UNIQUE index concurrently (no lock, ~1-2min wall)
  -- NB: este step NÃO pode ser dentro de transaction — runner externo aplica.
  CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS
    acordaos_tribunal_source_url_uniq_idx
    ON acordaos (tribunal, source, url_original);

  -- step 3: attach as constraint (instant, picks up existing index)
  ALTER TABLE acordaos
    ADD CONSTRAINT acordaos_tribunal_source_url_key
    UNIQUE USING INDEX acordaos_tribunal_source_url_uniq_idx;
  ```
  Caveat: `deploy.sh` aplica migrations dentro de transaction; este
  precisa de modo "no-txn" — sinalizar com filename suffix
  `023_unique_url_original.notxn.sql` (extensão a adicionar ao deploy).
- **FR-B2** Migration idempotente (re-runnable safely) — `IF NOT EXISTS`
  + `IF EXISTS` defensivos em todos os steps.
- **FR-B3** **Rollback SQL** (`db/migrations/023_rollback.sql`):
  ```sql
  SET lock_timeout = '120s';
  -- WARNING: este rollback FALHA se já existem rows multi-acórdão
  -- com mesmo (tribunal, processo). Se isso aconteceu, rollback é
  -- impossível sem data loss. Operador decide: drop excess rows ou
  -- aceitar permanent forward-only migration.
  ALTER TABLE acordaos DROP CONSTRAINT IF EXISTS acordaos_tribunal_source_url_key;
  ALTER TABLE acordaos ADD CONSTRAINT acordaos_tribunal_processo_key
    UNIQUE (tribunal, processo);
  ```
  Testado em snapshot pre-deploy. **Rollback é ONE-WAY após pipeline v2
  começar a inserir** — comunicar isto claramente em runbook.
- **FR-B4** Pré-condição: SELECT defensivo deve mostrar 0 duplicates
  em (tribunal, source, url_original) antes da migration aplicar:
  ```sql
  SELECT tribunal, source, url_original, COUNT(*)
  FROM acordaos GROUP BY 1,2,3 HAVING COUNT(*) > 1;
  ```
  Esperado: 0 rows (porque `url_original` global UNIQUE já garante).
- **FR-B5** **Remediation plan se FR-B4 falha** (BL-1): script
  `db/scripts/dedup_url_original.sql` que identifica duplicates e
  mantém o row com `id` mais alto (assumindo é o mais recente). Logado
  cada delete. Operador valida visualmente antes de DELETE.
  ```sql
  -- 1. find duplicates
  CREATE TEMP TABLE dup_urls AS
  SELECT tribunal, source, url_original, MAX(id) AS keep_id, COUNT(*) AS n
  FROM acordaos
  GROUP BY 1,2,3 HAVING COUNT(*) > 1;
  -- 2. log them (manual review)
  SELECT * FROM dup_urls ORDER BY n DESC LIMIT 100;
  -- 3. soft-delete the losers
  UPDATE acordaos SET removed_at = NOW()
  WHERE (tribunal, source, url_original) IN (
    SELECT tribunal, source, url_original FROM dup_urls
  ) AND id NOT IN (SELECT keep_id FROM dup_urls);
  ```

### FR-C — Pipeline UPSERT [P0]

- **FR-C1** `crawler/togga_crawler/pipelines.py` ganha **feature flag**
  `PIPELINE_CONFLICT_KEY` (env var, default `v1`):
  - `v1` → `ON CONFLICT (tribunal, processo)` (legacy)
  - `v2` → `ON CONFLICT (tribunal, source, url_original)` (new)
  Permite revert instantâneo sem rebuild caso v2 produza error rate
  inesperado.
- **FR-C2** Preserva todo o comportamento content-preserving do PR #133:
  CASE longest-wins para texto_integral, COALESCE para scalars, em
  ambas v1 e v2.
- **FR-C3** Unit tests em `crawler/tests/test_pipelines.py` (criar se
  não existe) que verificam (com `PIPELINE_CONFLICT_KEY=v2`):
  - Insert de 2 rows com mesmo `(tribunal, processo)` mas diferente
    `url_original` cria 2 rows distintos.
  - Re-insert do mesmo `(tribunal, source, url_original)` faz UPDATE,
    não cria duplicate.
  - Content-preserving: re-insert com texto mais curto não overwrites
    texto longer.
- **FR-C4** **Deploy sequence**:
  1. Aplica FR-B migration (schema tem ambos constraints brevemente)
  2. Build & deploy crawler image com flag default `v1` (pipeline
     comportamento idêntico)
  3. Smoke test: 1 spider run em ambiente test confirma v1 funciona
  4. Flip env var `PIPELINE_CONFLICT_KEY=v2` no docker-compose.prod.yml
  5. Restart workers (`docker compose restart crawler`)
  6. Monitor 15min: error rate na crawl_run_stats, sample queries DB
  7. Caso degradação: env var de volta a `v1`, restart.
- **FR-C5** Após 7 dias estáveis em v2, considerar remover suporte v1
  no código (segundo PR), opcional. Não bloqueia esta phase.

### FR-D — Frontend `/processo/{X}` List View [P1]

- **FR-D1** Endpoint API `/api/processos/{processo}` retorna lista
  `[{id, tribunal, n_documento, data_sessao, ...}]` (em vez de objeto único).
  Ordenação: por `data_sessao DESC, n_documento DESC` (mais recente primeiro).
  Paginação: 20 por página via `?page=N`. Para retro-compat,
  endpoint accepta header `Accept: application/vnd.togga.v1+json` que
  retorna primeiro item (single object) — old clients continuam.
- **FR-D2** Frontend page `/processo/{processo}` renderiza N cards.
  Cada card mostra: `n_documento`, `data_sessao`, snippet do
  `texto_integral` (200 chars), link para `/acordao/{id}` (página de
  detalhe). Card layout:
  ```
  ┌──────────────────────────────────────────┐
  │ Acórdão 199/06          16 Mar 2006     │
  │ ─────────                                │
  │ "Considerando os autos e a presente      │
  │  reclamação para a conferência..."       │
  │                              [Ver mais →]│
  └──────────────────────────────────────────┘
  ```
- **FR-D3** Caso N=1, mostra UI minimal (sem indicador "1 de 1").
  Caso N≥2, mostra header "Este processo tem N acórdãos:" + cards.
- **FR-D4** Smoke test e2e: visitar `/processo/1059/04` (multi-acórdão
  confirmado) e `/processo/123/2025` (single) ambos renderizam OK.
- **FR-D5** **SEO canonical** (MA-5): em listing pages (`N>=2`), o
  `<link rel="canonical" href="/acordao/{primary_id}">` aponta ao
  acórdão "primary" (regra: maior `data_sessao` desempatado por maior
  `LENGTH(texto_integral)`). Garante Google não fragmenta ranking.
  Caso N=1, canonical aponta `/processo/{X}` (página actual).

### FR-E — Meilisearch Re-Index [P1]

- **FR-E1** Script `scripts/meili-reindex.sh` (criar se não existe)
  faz: criar `acordaos_v2` index novo, popular do DB current, swap
  alias atómico `acordaos` → `acordaos_v2`.
- **FR-E2** Re-index pode correr em background; search continua a
  responder via alias antigo durante o populate. Após swap, 0 ms de
  downtime.
- **FR-E3** **Guard contra miss window** (MA-3): durante o re-index
  (~30min com 415k rows), novos acórdãos publicados ficam no v1 mas
  não no v2 → invisíveis post-swap. Mitigação dual:
  1. Pausar crons `daily-update` durante re-index (`docker compose
     stop` dos cron containers).
  2. Após swap, re-arrancar crons + correr `meili_resync.sh` que
     compara DB rows criadas durante a janela contra v2 e adiciona
     os faltantes (delta-sync incremental).
  Wall: re-index 30min + sync delta ~2min. Búffer total: 45min de
  cron pause máximo.
- **FR-E4** Verificação: query "novo" antes e depois do swap retorna
  results ≤ 1s p95. Comparar `count` doc no v1 vs v2 (deve ser >=
  pre-migration count + delta de novos).

### FR-F — Re-Crawl Plan [P1]

- **FR-F1** TC tc_official: re-crawl obrigatório post-migration. Reusa
  `tc_missing_v3.txt` (4,366 URLs ainda missing). Esperado +3,000
  inserts new com nova chave (cada URL hex distinct cria row próprio
  mesmo se processo já em DB).
- **FR-F2** DGSI: re-crawl CONDICIONAL ao FR-A3. Se DGSI < 5% (Wilson
  upper), skip. Caso contrário, planear sweep por tribunal usando
  audit_coverage scripts (já existem).
- **FR-F3** Re-crawl tem `--rate-limit-safe` flag (concurrent=1,
  delay=2s) para não disruptir SLA daily-update durante execução.
  Trade-off: lento mas seguro.
- **FR-F4** **Kill switch**: operador pode parar re-crawl com `docker
  stop togga-tc-recovery-v4`. Pipeline UPSERT é idempotente — re-arrancar
  com mesmo `audit_urls_file` continua de onde parou (URLs já em DB
  fazem noop).
- **FR-F5** Re-crawl agendado em janela weekend (Sat-Sun overnight UTC)
  para evitar contention com cron `daily-update`.

### FR-G — Monitoring & Validation [P2]

- **FR-G1** Pós-migration, métrica `rows_per_unique_proc` por
  (tribunal, source) deve ser > 1.0 para TC tc_official (esperado
  ~1.15-1.20 baseado em sample rate).
- **FR-G2** Dashboard admin mostra esta métrica como coluna nova no
  /admin/crawler.
- **FR-G3** Alerta healthchecks: threshold variável por (tribunal,
  source), populado após FR-A. Para TC tc_official: alerta se ratio <
  1.10. Para DGSI: threshold depende do %distinct medido em FR-A. Se
  FR-A reporta %distinct=8%, threshold = max(1.0, expected_ratio * 0.85)
  = 1.06. Se FR-A reporta < 5%, threshold = 1.0 (qualquer ratio acima
  é OK).

---

## 5. Requisitos Não-Funcionais (NFR)

- **NFR-1 (Disponibilidade)**: 0 downtime de search ou API durante
  migration. Meilisearch swap atómico via alias.
- **NFR-2 (Migration safety)**: ALTER TABLE com `lock_timeout=120s`. Se
  excede, abort. Operador re-tenta fora de pico. `CREATE INDEX
  CONCURRENTLY` evita lock principal mas pode demorar ~1-2min wall.
- **NFR-3 (Pipeline performance)**: UPSERT throughput ≥ 95% do baseline
  pre-migration medido em test env (10k inserts/min em FR-C3 test).
- **NFR-4 (Re-crawl impact)**: durante FR-F1, latência DGSI/TC oficial
  daily-update não pode aumentar mais que p95 +20%. Monitorizar via
  `crawl_run_stats.duration_ms` antes e depois.
- **NFR-5 (Backwards compat)**: existing `/acordao/{id}` URLs (linkadas
  externamente) continuam a funcionar — `id` é PK, não muda.
  `/api/processos/{X}` accepta header retro-compat (FR-D1).
- **NFR-6 (Test coverage)**: pipeline test ≥ 80% das paths novas (FR-C3).
  Frontend e2e test cobre os 2 happy paths (N=1, N≥2).
- **NFR-7 (Data integrity)**: pre e post migration, `SELECT COUNT(*)
  FROM acordaos WHERE removed_at IS NULL` deve manter consistência
  (post = pre, modulo inserts de cron daily-update durante janela).
  Audit logged.

---

## 6. Constraints (CON)

- **CON-1**: VPS 4 vCPU, 8GB RAM — re-crawl não pode exceder concurrency
  actual (max 7 spiders × 2 concurrent = 14 simultaneous).
- **CON-2**: DGSI robots.txt ≥ 1s delay, TC oficial 1.5s (custom). Não
  violar.
- **CON-3**: Postgres 16 (já em prod). ALTER TABLE ADD UNIQUE não
  precisa de extensions; usa btree default.
- **CON-4**: Meilisearch 1.x — alias swap é nativo.
- **CON-5**: Frontend Next.js 16, React 19, TS 6 — breaking changes
  no Next 16 já trataram em PRD anterior; este PRD só adiciona pages.
- **CON-6**: Não pode haver janela onde rows com mesmo
  (tribunal, source, url_original) existam antes de FR-B3. Caso
  pré-condição falhe, migration aborta sem efeito.
- **CON-7**: Budget tempo (revisto v1.1): **fases 1+2+3** = 8-10 dias
  (audit + migration + FR-B5 buffer + pipeline + deploy soak); **fase 4**
  (frontend) 3 dias; **fase 5** (Meili) 1 dia; **fase 6** (re-crawl TC)
  ≤ 1 dia wall; **fase 7** (DGSI re-crawl) variable based on FR-A3.
  Total scope mínimo: **3-4 semanas**.
- **CON-8**: Migration aplicada em janela **03:00–05:00 UTC** (overnight
  Lisboa madrugada) para minimizar coincidência com user traffic e
  cron jobs. `daily-update` cron pausado durante a janela.

---

## 7. User Stories

### Story 1 — Patricia procura processo no TC

**Como** utilizadora de jurisprudência,
**quero** ver todos os acórdãos relacionados com um processo,
**para** não perder contexto (decisão sumária + plenário, etc.).

**Acceptance criteria**:
- Given proc=1059/04 em TC tc_official com 2 acórdãos distintos no servidor
- When visito `/processo/1059/04`
- Then vejo header "Este processo tem 2 acórdãos:"
- And vejo 2 cards: ndoc=199/06 (06-Mar-2006) e ndoc=91/06 (02-Feb-2006)
- And cada card linka para `/acordao/{id}` correspondente

### Story 2 — Linus migra schema sem downtime

**Como** dev oncall,
**quero** aplicar migration safely em prod,
**para** não disruptir users a meio do dia.

**Acceptance criteria**:
- Pre-flight check: SELECT defensivo retorna 0 rows duplicados.
- ALTER TABLE corre em < 120s lock.
- 0 errors no API logs durante 5 min pós-migration.
- Search Meilisearch continua a responder (alias intacto).

### Story 3 — Grace decide scope cross-tribunal

**Como** PM,
**quero** ver relatório `data_loss_audit.md` antes de aprovar re-crawl
massivo,
**para** evitar gastar dias de spider-hours desnecessariamente.

**Acceptance criteria**:
- Relatório tem coluna `%distinct` por (tribunal, source)
- Recomendação data-driven (não palpite) sobre quais tribunais re-crawlar
- Estimativa wall-time de re-crawl por tribunal

### Story 4 — Margaret valida search after migration

**Como** QA,
**quero** confirmar que Meilisearch continua a indexar correctamente,
**para** garantir que users não perdem funcionalidade.

**Acceptance criteria**:
- Query "habeas corpus" retorna ≥ 100 results pre e post migration.
- Query por número de processo "1059/04" retorna ≥ 2 results
  (cobertura do caso multi-acórdão confirmado).
- Query por processo single-acórdão "123/2025" retorna 1 result e
  links direct para `/acordao/{id}`.
- p95 latency ≤ 1s em todos os queries acima.
- Click num result leva a página detalhe válida (`/acordao/{id}`).
- Durante o re-index window, search continua a responder via alias v1.

### Story 5 — Operator re-crawla TC

**Como** operador,
**quero** kick off re-crawl TC com 1 comando,
**para** popular as novas rows multi-acórdão.

**Acceptance criteria**:
- `docker compose ... run crawler scrapy crawl tc_official -a audit_urls_file=tc_missing_v3.txt`
  insere ≥ 3,000 novas rows.
- Pre-existing rows não duplicam.
- Logs mostram clearly inserts_new vs updates_changed.

---

## 8. Fora de Âmbito

- **Versioning histórico**: rastrear updates de texto_integral ao longo
  do tempo (mantém só "last seen" — comportamento actual).
- **Linking semântico**: detectar que acórdão B é "esclarecimento de A"
  — só mostrá-los lado a lado, sem relação tipada.
- **Dedup cross-tribunal**: mesmo processo em STJ e STA fica como 2
  entradas (design existente preservado).
- **Migrar outras tabelas**: `acordao_descritores`, `crawl_cursor`, etc.
  ficam intactas.
- **Reorganizar IDs internos**: PK `id` continua serial, não muda.
- **API breaking changes**: `/api/acordao/{id}` mantém shape;
  `/api/processo/{X}` muda de single → list (versionar via header
  `Accept` se necessário; default à list).

---

## 9. Métricas de Sucesso

| Métrica | Baseline | Target | Janela |
|---|---|---|---|
| `rows/unique_proc` TC tc_official | 1.000 | ≥ 1.10 | post-FR-F1 |
| `rows` TC tc_official | 24,865 | ≥ 27,800 (+3k) | post-FR-F1 |
| Frontend `/processo/X` smoke test pass | N/A | 100% | post-FR-D |
| Search Meilisearch p95 latency | < 1s | < 1.2s | durante migration |
| API error rate | < 0.1% | < 0.5% | durante migration |
| DGSI SLA daily-update p95 | < 24h | < 24h (no regression) | post-migration |
| `data_loss_audit %distinct` para DGSI | unknown | reportado | FR-A1 |
| Re-crawl spider-hours TC | 0 | ≤ 12h wall | FR-F1 |

---

## 10. Riscos e Mitigações

### R-1: ALTER TABLE com lock prolongado

**Risco**: ADD CONSTRAINT em tabela com 415k rows requer scan completo
para validar uniqueness. Pode demorar minutos com lock.

**Mitigação** (já em FR-B1): pattern `CREATE UNIQUE INDEX CONCURRENTLY`
+ `ATTACH` reduz lock a milisegundos (index build em ~1-2min wall sem
lock). `lock_timeout=120s` aplica só ao ATTACH step. Janela CON-8
(03:00-05:00 UTC) garante baixa carga.

### R-2: Pipeline ON CONFLICT key mismatch

**Risco**: deploy de imagem crawler com novo ON CONFLICT antes da
migration → spider falha com "constraint não existe".

**Mitigação** (já em FR-C1, FR-C4): feature flag `PIPELINE_CONFLICT_KEY`
permite deploy de imagem com default `v1` (comportamento idêntico)
e flip para `v2` apenas após migration confirmada. Deploy sequence
FR-C4 ordena os 7 passos com smoke test + monitoring 15min. Revert
instantâneo via env var sem rebuild.

### R-3: Frontend list shock

**Risco**: users acostumados a 1 acórdão por processo confundem-se com
N. Bug reports.

**Mitigação**: header explicativo "Este processo tem N acórdãos:" + UI
clara de discriminação (datas, tipos). Considerar tooltip "Porque há
mais que um?" link para FAQ.

### R-4: Re-crawl colidir com cron

**Risco**: re-crawl TC ocupa rate-limit DGSI/TC oficial budget,
disrupting daily-update spider.

**Mitigação**: re-crawl com `--rate-limit-safe` (concurrent=1, delay=2s).
Schedule em janelas mortas (Sat-Sun overnight). Monitor
`crawl_run_stats.duration_ms` durante execução.

### R-5: DGSI tem distinct rate > 5% (cenário pessimista)

**Risco**: data_loss_audit revela perdas massivas em DGSI. Re-crawl
massivo (dias). Disruption operacional.

**Mitigação**: FR-F2 é conditional. Se acontece, escalar com PM antes
de iniciar. Phased re-crawl (1 tribunal por semana). Comunicar a users
via banner "atualizando histórico, novos acórdãos a aparecer".

### R-6: Meilisearch swap falha

**Risco**: re-index falha a meio; alias swap deixa search broken.

**Mitigação**: usar pattern "blue/green" — index v2 populado totalmente
ANTES de tocar no alias. Swap é último step e atómico. Se falha,
revert imediato (alias volta para v1).

### R-7: Existing url_original UNIQUE global conflita

**Risco**: actual `acordaos_url_original_key UNIQUE (url_original)` pode
conflitar com new `UNIQUE (tribunal, source, url_original)`. Redundância
ou error.

**Mitigação**: keep both (redundância defensiva — nunca há 2 rows com
mesmo url_original anyway). Não há conflito; são índices independentes.
Validar em test env primeiro.

---

## 11. Roadmap de Fases

### Phase 1 — Data-Loss Audit (gating, week 1 day 1)

- **FR-A1, FR-A2, FR-A3, FR-A4**: script Wilson CI + relatório +
  decisão thresholds + skip-on-incomplete guard
- **Output**: decisão data-driven sobre scope

### Phase 2 — Migration Schema (week 1 day 2-4)

- **FR-B1, FR-B2, FR-B3, FR-B4, FR-B5**: migration SQL + pré-condição
  + rollback + dedup script (caso FR-B4 falhe)
- Aplicar em janela CON-8 (03:00-05:00 UTC)
- Buffer +1d caso FR-B5 dedup necessário

### Phase 3 — Pipeline Update (week 1 day 5 — week 2 day 1-2)

- **FR-C1, FR-C2, FR-C3, FR-C4**: pipeline feature flag + tests +
  deploy sequence (7 passos)
- Smoke test test env → prod com flag=v1 → flip v2 → monitor 15min
- **FR-C5 (v1 deprecation)**: deferred 7d soak antes de remover

### Phase 4 — Frontend List View (week 2 day 3-5)

- **FR-D1, FR-D2, FR-D3, FR-D4, FR-D5**: API list + page + UI cards +
  smoke test + SEO canonical link

### Phase 5 — Meilisearch Re-Index (week 3 day 1)

- **FR-E1, FR-E2, FR-E3, FR-E4**: blue/green swap + Meili guard dual
  (cron pause + delta-sync) + verification

### Phase 6 — Re-Crawl TC (week 3 day 2 — weekend)

- **FR-F1, FR-F3, FR-F4, FR-F5**: scrapy crawl tc_official com kill
  switch + agendado weekend
- Monitor row count delta

### Phase 7 — Re-Crawl DGSI (conditional, week 4+)

- **FR-F2**: depende de FR-A3 outcome
- Por tribunal, 1 por semana

### Phase 8 — Monitoring (week 4 day 1)

- **FR-G1, FR-G2, FR-G3**: métrica + dashboard col + healthchecks alert
  com threshold variável por (tribunal, source)

**Total revisado**: **3-4 semanas para scope mínimo** (TC only);
**6-8 semanas se DGSI re-crawl** massivo. CON-7 actualizado.

---

## Apêndice A — Decisão de Unique Key

### Opção (a) — `(tribunal, source, url_original)` ✅ RECOMENDADA

**Pros**:
- URL é sempre presente (NOT NULL guarantee no schema actual)
- Sempre único por construção (URLs DGSI e tc_official são canónicas)
- Migration trivial (drop old, add new)
- ON CONFLICT estável

**Contras**:
- `processo` deixa de ser único — frontend precisa list view
- url_original UNIQUE global redundante mas inofensivo

### Opção (b) — `(tribunal, source, processo, n_documento)`

**Pros**:
- Preserva `processo` como descriminador primário
- Semanticamente claro

**Contras**:
- **DESCARTADA**: validação 2026-05-20 (§2.5) mostra `n_documento` é
  100% NULL em 4 tribunais (TCAN, TCAS, TRE) e ~100% em TRC. Chave
  composta seria sempre `(tribunal, source, processo, NULL)` →
  duplicates infinitos.

### Decisão: (a)

URL é sempre canónico e único. Frontend list view é trabalho one-off.
Vai-se.

---

## Apêndice B — Amostra empírica

### Dados raw da sample 2026-05-20

Script `compare_republications.py` (rate-limited 1.5s), 6 URLs do
`tc_missing_v3.txt`:

```
 1. SAME      proc=201/96    DB(201/96, 1042c, 1996-02-28)  MISSING(201/96, 1042c, 1996-02-28)
 2. DISTINCT  proc=252/10    DB(252/10, 10229c, 2010-01-01) MISSING(252/10, 10229c, 2010-06-18)
 3. DISTINCT  proc=568/07    DB(568/07, 21249c, 2007-06-20) MISSING(568/07, 21249c, 2007-11-14)
 4. DISTINCT  proc=1059/04   DB(199/06, 6031c, 2006-03-16)  MISSING(91/06, 1009c, 2006-02-02)
 5. DISTINCT  proc=318/93    DB(318/93, 38070c, 1993-05-05) MISSING('', 1350c, 1993-11-04)
 6. DISTINCT  proc=338/92    DB(338/92, 15620c, 1992-12-10) MISSING(338/92, 15620c, 1992-10-27)
```

**Inferências**:
- 5/6 = 83% distinct rate.
- 3 sub-tipos de "distinct":
  - Same n_doc, diff data (3 casos): mistério — pode ser revisão.
  - Diff n_doc, diff size (1 caso): clearly two acórdãos.
  - DB completo, missing curto (1 caso): sumário vs corpo.

Para confirmar com confidence cross-tribunal, FR-A1 expande N=6 →
**N=200** com Wilson 95% CI e cobre todos os 12 (tribunal, source).
