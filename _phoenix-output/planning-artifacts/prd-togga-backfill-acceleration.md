# PRD — Togga Backfill Acceleration

> Reduzir drasticamente o tempo até cobertura completa do índice DGSI,
> integrar o TC oficial sem agravar o backlog, e ganhar visibilidade
> real do trabalho útil vs. desperdiçado.

**Versão:** 1.0
**Data:** 2026-05-15
**Autor:** Pedro (Product Owner) — gerado via phoenix-create-prd
**Estado:** ✅ COMPLETE (arquivado 2026-05-21, superseded por backfill-efficiency)
**Origem:** auditoria de ritmo de backfill 2026-05-15 (resposta à dor
"o backfill está a demorar uma eternidade").

> **Resolução**: Fases 1-4 todas merged (PRs #48-#51 + commits 22c7c48,
> 36085dd, 8721219, 43191e6). Cache RFC2616, concorrência 2/4, two-phase
> crawl, FOCUS_TRIBUNAIS + tc_official, trabalho útil/desperdício metric
> shippados. Effectiveness improvements continuaram no PRD
> backfill-efficiency.

---

## Índice

1. [Visão e Objectivos](#1-visão-e-objectivos)
2. [Diagnóstico (factos)](#2-diagnóstico-factos)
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
Eliminar o desperdício estrutural do crawler para que a cobertura
overall do DGSI (actualmente 24.2%, ~97k/404k) suba para >80% em
**< 4 semanas**, sem aumentar pressão sobre o DGSI nem perder qualidade
do conteúdo. Em paralelo, integrar o TC oficial sem agravar o backlog.

### Objectivos
- **OBJ-1:** Cobertura overall ≥ 80% em ≤ 4 semanas (hoje: 30+ dias
  projectados a ritmo actual).
- **OBJ-2:** Reduzir requests-por-dia desperdiçados em ≥ 70% (medido
  como UPDATEs no-op + re-fetches sem cache hit).
- **OBJ-3:** Integrar `tc_official` no cron sem aumentar tempo total
  para cobertura overall ≥ 80%.
- **OBJ-4:** Métricas claras de "trabalho útil" — distinguir INSERTs
  novos vs UPDATEs no-op vs skipped na dashboard `/admin/crawler`.
- **OBJ-5:** Tribunais com cobertura >95% deixam de consumir slots
  no overnight (passam a delta-only).

### Não-objectivos desta versão
- Migrar para outro framework (Scrapy mantém-se).
- Mudar política de takedown ou retenção.
- Optimizações específicas de SQL / Postgres (separadas).
- Spiders novos para fontes não-DGSI (excepto `tc_official` já existente).

---

## 2. Diagnóstico (factos)

Da run de 2026-05-14 (cron normal 22h→06h + aggressive 4×/dia):

### Cobertura por tribunal
| Tribunal | DB | Universo | % | last_24h |
|---|---|---|---|---|
| STA | 8 522 | 89 700 | 9.5% | 599 |
| STJ | 10 112 | 73 000 | 13.9% | 662 |
| TRL | 12 045 | 60 263 | 20% | 3 201 |
| TRP | 10 944 | 63 500 | 17.2% | 691 |
| TCAS | 9 175 | 30 281 | 30.3% | 1 582 |
| TRE | 8 245 | 17 885 | 46.1% | 203 |
| TCAN | 9 002 | 20 412 | 44.1% | 1 232 |
| TRC | 10 190 | 16 446 | 61.9% | 69 |
| TRG | 12 712 | 15 439 | 82.3% | 0 |
| TC | 5 585 | 6 107 | 91.4% | 3 |
| TCON | 1 209 | 1 235 | 97.9% | 0 |
| **Total** | **97 749** | **~404 000** | **24.2%** | **~8 242** |

### Bottlenecks confirmados

1. **HTTPCACHE_EXPIRATION_SECS=86400** (default) é igual ao intervalo
   entre runs. **Zero cache hits**: `httpcache/firsthand ==
   httpcache/miss == request_count` em todas as runs.

2. **Cursor reset para 1 após full_pass** (`base_spider.py:128-131`).
   Tribunais com cobertura >80% (TC, TCON, TRG) re-iteram todo o
   índice cada noite. ~95% do tempo gasto em UPDATEs hash-iguais.

3. **STJ/STA/TRP** não chegam a 30% do índice numa janela de 5h.
   `max_start_seen=17000` para universos de 60-90k.

4. **DGSI não está a fazer rate-limit**: 200s ≈ requests, retries < 1%.
   Bottleneck somos nós, não a fonte.

5. **Sem visibilidade**: stats do Scrapy contam `item_scraped_count` mas
   não distinguem INSERTs novos vs UPDATEs no-op.

---

## 3. Personas

### P1 — Pedro, Solo Dev / Operador
- **Contexto:** mantém a Togga em produção a solo. Cada dia pergunta-se
  se vale a pena esperar pelo backfill terminar para fazer demos.
- **Dor:** o ritmo actual (~10k/dia) implica >30 dias para os 4 tribunais
  grandes; lança o TC oficial agora e o ritmo cai mais; não tem
  visibilidade real do progresso útil.
- **Necessidade:** acelerar sem partir nada, integrar TC oficial sem
  empurrar o resto para trás, ver no `/admin/crawler` se o trabalho de
  cada noite **vale a pena**.

---

## 4. Requisitos Funcionais (FR)

### Bloco A — HTTP cache que funciona

- **FR-1:** A cache HTTP do crawler retém respostas por **≥ 30 dias**
  (vs 24h default). Páginas DGSI antigas são imutáveis; re-fetchá-las
  diariamente é puro custo.
- **FR-2:** Cache usa policy condicional (RFC 2616 ou equivalente):
  envia `If-Modified-Since` / `If-None-Match` e aceita `304 Not Modified`
  sem re-download.

### Bloco B — Cursor inteligente

- **FR-3:** Após um `full_pass`, o cursor preserva
  `last_start=max_start_seen` (não reseta para 1). A próxima run usa
  modo "two-phase":
  1. Phase delta: primeiras N páginas (default N=10) para apanhar
     publicações novas no topo.
  2. Phase continue: arranca em `last_start` antigo para descobrir o
     que ainda falta (para tribunais não-100%).
- **FR-4:** Spider deteta early-stop: se uma página inteira do índice
  tem 100% URLs já em BD (no INSERT, todas vão para no-op UPDATE),
  marca-a como visited e avança. Logo, tribunais com >95% cobertura
  fazem 1-5 páginas / noite em vez de full index.

### Bloco C — Concorrência controlada

- **FR-5:** `CONCURRENT_REQUESTS=2` (vs 1 actual) por spider. AutoThrottle
  já está activo e ajusta dinamicamente — duplicar slots aproveita
  bandwidth ocioso sem ban.
- **FR-6:** `MAX_PARALLEL` do overnight passa de 3 para 4 (ou 5 se
  monitor não detectar 429s). Configurável por env var.

### Bloco D — Operacional

- **FR-7:** Tribunais com cobertura ≥ 95% passam automaticamente a
  modo "delta-only" no overnight (apenas Phase delta de FR-3, sem
  Phase continue). Liberta slots para tribunais grandes.
- **FR-8:** O `overnight-crawl.sh` aceita modo "focus":
  `FOCUS_TRIBUNAIS="sta stj trl trp"` corre só esses em 24/7 até
  cobertura overall atingir threshold.
- **FR-9:** O `tc_official` integra-se no overnight (em vez de manual).
  Tem o mesmo tratamento de Phase delta + Phase continue.
- **FR-10:** O `tc_backfill_descritores.py` (Pass 2) corre como cron
  semanal separado (ao Sábado), idempotente. Não interfere com Pass 1.

### Bloco E — Observabilidade

- **FR-11:** O pipeline distingue **inserts_new** vs **updates_changed**
  vs **updates_noop** vs **skipped_url_collision** em métricas próprias,
  expostas no `/admin/crawler-status` por tribunal e por run.
- **FR-12:** A dashboard mostra "trabalho útil da última noite" — não
  `item_scraped_count` total mas só os INSERTs novos e UPDATEs com
  mudança real.

---

## 5. Requisitos Não-Funcionais (NFR)

- **NFR-1 (Compatibilidade DGSI)**: não exceder 2 req/s por host
  averaged 1min. AUTOTHROTTLE existente gere isso; alterações a
  CONCURRENT_REQUESTS / MAX_PARALLEL só passam se 429 < 0.5% requests.
- **NFR-2 (Idempotência)**: todas as mudanças preservam o invariante
  de UPSERT por `(tribunal, processo)`. Re-correr o backfill nunca
  perde nem duplica conteúdo.
- **NFR-3 (Reversibilidade)**: settings nova têm fallback para os
  valores actuais via env vars.
- **NFR-4 (Throughput)**: rate efectivo de **INSERTs novos** ≥ 25k/dia
  após Fase 1 (vs ~8k actual).
- **NFR-5 (Robustez)**: 0 acórdãos perdidos por erro de pipeline
  (já garantido pelo SAVEPOINT do PRD anterior).

---

## 6. Constraints (CON)

- **CON-1:** Solo dev — mudanças têm de ser bem documentadas e baixa
  manutenção.
- **CON-2:** DGSI é fonte pública mas frágil. Sem reverse engineering
  de APIs internas; só HTML scraping respeitoso.
- **CON-3:** Storage da VPS é limitado. Cache 30 dias × ~10 tribunais
  × ~50k pages × ~30kB ≈ 15 GB. Aceitável (80 GB disco).
- **CON-4:** TC oficial é fonte externa nova; aplicar mesmas regras
  de rate-limit que ao DGSI.
- **CON-5:** Mudanças ao `base_spider.py` afectam **todos** os spiders
  DGSI — testar com fixture STJ antes de deploy.

---

## 7. User Stories

Estrutura: `US-X: Como <persona> quero <objectivo> para <razão>.`
Cada story mapeia a um ou mais FRs. Acceptance criteria (AC) concretos.

### Tema 1 — Cache HTTP útil

- **US-1.1:** Como operador, quero que a cache HTTP retenha respostas
  por 30 dias, para não re-fetchar páginas DGSI imutáveis cada noite.
  *(FR-1)*
  - AC: `HTTPCACHE_EXPIRATION_SECS = 2 592 000` em `settings.py`.
  - AC: após 1 run completa, `httpcache/firsthand < httpcache/miss / 3`
    na run seguinte do mesmo spider.

- **US-1.2:** Como operador, quero que a cache faça conditional GET,
  para o DGSI mandar `304 Not Modified` em vez de body completo quando
  nada muda. *(FR-2)*
  - AC: `HTTPCACHE_POLICY='scrapy.extensions.httpcache.RFC2616Policy'`.
  - AC: nas runs seguintes, `response_status_count/304 > 0`.

### Tema 2 — Cursor inteligente

- **US-2.1:** Como operador, quero que após `full_pass` o cursor
  preserve o `last_start` em vez de resetar para 1, para o spider não
  re-iterar páginas já cobertas. *(FR-3)*
  - AC: `base_spider.py:131` deixa de fazer `new_start = 1` no
    `_reached_end_of_index` path; em vez disso usa `_max_start_seen`.
  - AC: na run após full_pass, `request_count` cai em pelo menos 50%
    para tribunais já 100% cobertos.

- **US-2.2:** Como operador, quero "two-phase crawl" (delta no topo +
  continue do cursor), para apanhar publicações novas + continuar
  backfill na mesma run. *(FR-3)*
  - AC: novo flag `-a two_phase=true` (default) faz:
    1. Pages 1..delta_pages (default 10).
    2. Continue de `last_start` antigo.
  - AC: TC (91%) próxima run tem delta_pages=10 + 0 continue = 10
    pages só.

- **US-2.3:** Como operador, quero early-stop quando uma página tem
  100% URLs já em BD, para spiders quase 100% cobertos não gastarem
  18 000s a fazer no-op UPDATEs. *(FR-4)*
  - AC: novo método em `base_spider` que faz pre-check em batch das
    URLs da página vs `acordaos.url_original`. Se 100% match, marca
    cursor avança e termina.
  - AC: TCON (98%) próxima run termina em < 5 minutos vs 52min actual.

### Tema 3 — Concorrência

- **US-3.1:** Como operador, quero `CONCURRENT_REQUESTS=2` por spider,
  para aproveitar bandwidth ocioso da VPS. *(FR-5)*
  - AC: `settings.py` actualizado.
  - AC: `items_per_minute` por spider ≥ +30% na run seguinte.
  - AC: 429s < 0.5% requests (rollback automático se NFR-1 falhar).

- **US-3.2:** Como operador, quero `MAX_PARALLEL=4` no overnight (vs 3)
  com env var override fácil, para correr mais spiders simultâneos sem
  exceder NFR-1. *(FR-6)*
  - AC: `overnight-crawl.sh` default = 4; manter override
    `MAX_PARALLEL=N` env var.

### Tema 4 — Operacional / scheduling

- **US-4.1:** Como operador, quero que tribunais com cobertura ≥ 95%
  passem automaticamente a delta-only mode, para libertarem slots aos
  grandes. *(FR-7)*
  - AC: `overnight-crawl.sh` consulta cobertura por tribunal antes de
    arrancar; se ≥ 95%, invoca spider com `-a delta_pages=10
    -a two_phase=false` (só Phase delta).

- **US-4.2:** Como operador, quero modo "focus" — `FOCUS_TRIBUNAIS=
  "sta stj trl trp"` corre **só** esses em loop até overall ≥ 80%, para
  fechar o backlog dos grandes mais rápido. *(FR-8)*
  - AC: env var `FOCUS_TRIBUNAIS` filtra `SPIDERS` array.
  - AC: env var `FOCUS_UNTIL_COVERAGE=80` re-arranca em loop até
    cobertura atingida.

- **US-4.3:** Como operador, quero adicionar `tc_official` ao
  `overnight-crawl.sh` com as mesmas regras dos restantes spiders, para
  não correr manualmente. *(FR-9)*
  - AC: `SPIDERS_FALLBACK` inclui `tc_official`.
  - AC: `tc_official` herda as mesmas optimizações de cache /
    concurrency.

- **US-4.4:** Como operador, quero o `tc_backfill_descritores.py` a
  correr como cron semanal Sábado 04:00, para não interferir com Pass 1
  e ainda assim ter descritores actualizados. *(FR-10)*
  - AC: cron registado em `/etc/cron.d/togga` ou no overnight script
    (com lock dedicado).
  - AC: lock independente do `togga-overnight.lock`.

### Tema 5 — Observabilidade

- **US-5.1:** Como operador, quero o pipeline registar separadamente
  inserts_new, updates_changed, updates_noop, skipped_url_collision,
  para saber se o trabalho da noite vale alguma coisa. *(FR-11)*
  - AC: novos counters expostos em `crawler.stats` do Scrapy.
  - AC: persistidos por run em `audit_log_system_events` ou tabela
    nova `crawl_run_stats(tribunal, run_id, ...)`.

- **US-5.2:** Como operador, quero ver no `/admin/crawler-status` o
  "trabalho útil da última noite" — número de inserts_new por tribunal,
  não o `item_scraped_count` total, para deixar de me iludir com runs
  cheias mas inúteis. *(FR-12)*
  - AC: nova coluna no painel: "Novos / 24h".
  - AC: nova coluna: "Updates no-op / 24h" (sinaliza desperdício).

---

## 8. Fora de Âmbito

- Reescrita do crawler em outra framework.
- Migração da BD para outro engine.
- Spiders novos além de `tc_official` (já em curso).
- Optimizações da API ou frontend.
- Hardening de segurança (CSP, SameSite, eslint) — coberto pelo PRD
  Fase 4 anterior.
- Implementação de testes para a API (Fase 2 anterior).
- Captura de mais fixtures TCAN além da já existente.

---

## 9. Métricas de Sucesso

| Métrica | Baseline (2026-05-15) | Target pós-roadmap |
|---|---|---|
| Cobertura overall | 24.2% | ≥ 80% em ≤ 4 semanas |
| INSERTs novos / 24h (overall) | ~8 200 | ≥ 25 000 |
| Cache hit rate | 0% | ≥ 50% |
| Requests / acórdão útil | ~10 (estimado) | ≤ 2 |
| Tempo TC oficial backfill (1 ano) | ~3h (smoke) | < 1h após cache quente |
| `closespider_timeout` em STA/STJ/TRP | 100% das runs | < 30% |
| Tribunais com cov ≥ 95% que correm 18 000s | 3 (TC, TCON, TRG quase) | 0 |

---

## 10. Riscos e Mitigações

| Risco | Probab. | Impacto | Mitigação |
|---|---|---|---|
| **R1:** DGSI faz rate-limit / ban após CONCURRENT_REQUESTS=2 | Média | Alto | AUTOTHROTTLE já gere; monitorizar 429 em cada run; rollback automático via env var se 429 > 0.5%. |
| **R2:** Cache 30 dias enche disco da VPS | Baixa | Médio | 15 GB estimados; alerta a 50 GB; gzip dos ficheiros .body. |
| **R3:** Cursor preserva `last_start` mas spider perde publicações novas no topo | Baixa | Médio | Two-phase (US-2.2) garante delta no topo + continue. Risco residual: nenhum. |
| **R4:** Early-stop quando 100% URLs em BD perde acórdão re-publicado com alteração | Média | Baixo | Hash check no `_upsert_acordao` apanha; apenas perdemos o trigger de re-fetch mas o conteúdo já em BD continua válido. |
| **R5:** Métricas insert_new vs update_noop adicionam overhead de DB | Baixa | Baixo | Contadores in-memory; persistidos no close_spider. |
| **R6:** Refactor ao base_spider quebra TCAN/STJ/TRL/STA | Média | Alto | Testes com fixtures existentes + smoke `-a limit=10` por tribunal antes de deploy. |
| **R7:** TC oficial integrado no overnight aumenta carga | Baixa | Médio | Two-phase + cache aplicam-se; cobertura cresce sem aumentar requests totais. |

---

## 11. Roadmap de Fases

### Fase 1 — Quick wins (1 dia)
**Output esperado**: 2x throughput sem mudanças estruturais.
- **US-1.1, US-1.2** — cache 30d + RFC2616 (2 linhas + uma constante).
- **US-3.1** — `CONCURRENT_REQUESTS=2`.
- **US-3.2** — `MAX_PARALLEL=4` no overnight.

Medir 1 run completa antes de Fase 2.

### Fase 2 — Cursor inteligente (1-2 dias)
**Output esperado**: tribunais com cobertura alta deixam de consumir slots.
- **US-2.1** — preservar `last_start` após full_pass.
- **US-2.2** — two-phase crawl.
- **US-2.3** — early-stop em página 100% em BD.
- **US-4.1** — `cov ≥ 95%` automaticamente delta-only.

Testes com fixtures antes de deploy. Smoke `-a limit=10` por spider.

### Fase 3 — Operacional + TC oficial (1 dia)
**Output esperado**: zero crawls manuais, `tc_official` integrado.
- **US-4.2** — modo `FOCUS_TRIBUNAIS` no overnight.
- **US-4.3** — `tc_official` no `SPIDERS_FALLBACK`.
- **US-4.4** — cron semanal para `tc_backfill_descritores.py`.

### Fase 4 — Observabilidade (1 dia)
**Output esperado**: dashboard mostra trabalho útil, não vaidade.
- **US-5.1** — métricas inserts_new / updates_noop / etc.
- **US-5.2** — `/admin/crawler-status` mostra novos/24h.

### Critérios de transição entre fases
- Cada fase fecha quando:
  - Todos os FRs do tema têm AC verde.
  - 1 run noturna completa demonstra o efeito esperado.
  - Sem regressão (cobertura por tribunal não desce).

---

## Ficheiros que serão tocados (preview)

| Tema | Ficheiro |
|---|---|
| Cache | `crawler/togga_crawler/settings.py` |
| Cursor | `crawler/togga_crawler/spiders/base_spider.py` |
| Spider TC | `crawler/togga_crawler/spiders/tc_official_spider.py` (alinhar com base) |
| Pipeline | `crawler/togga_crawler/pipelines.py` (métricas insert/update split) |
| Scheduling | `scripts/overnight-crawl.sh` |
| Cron | `scripts/tc_backfill_descritores.py` + entrada cron |
| Admin API | `api/routers/admin.py` (FR-12 novos campos) |
| Admin UI | `frontend/app/admin/crawler/page.tsx` |
| Migrations | `db/migrations/010_crawl_run_stats.sql` (FR-11, se persistirmos) |

---

## Próximos passos

1. Validar este PRD com PO (Pedro).
2. Implementar Fase 1 e medir 1 run nocturna.
3. Decidir se avança directo para Fase 2 ou ajusta.

Anti-pattern a evitar: aplicar tudo de uma vez. Cada fase tem de
mostrar efeito mensurável antes da seguinte.
