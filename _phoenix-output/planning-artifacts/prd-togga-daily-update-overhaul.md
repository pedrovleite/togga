# PRD — Daily-Update Overhaul

> Daily-update script é a única infrastructure-critical pipeline que corre
> automaticamente todos os dias para apanhar acórdãos novos. Hoje (2026-05-21)
> uma série de problemas foram descobertos: cron não auto-reloaded, tc_official
> não está incluído, 144min sequenciais, sem timeouts, sem coordenação com
> overnight. Este PRD ataca todos.

**Versão:** 1.0
**Data:** 2026-05-21
**Autor:** Pedro (Product Owner) + Claude
**Estado:** Draft
**Origem:** review pós-deploy multi-acordao (PRs #139-#156)

---

## 1. Problema

O daily-update (`scripts/daily-update.sh`) corre a cada manhã (04:30 UTC desde
PR #147) para apanhar acórdãos publicados nas últimas 24h. Cobre 11 spiders
DGSI com `delta_pages=3`. Memória: última run completa em 2026-05-20 demorou
**144 min**, +61 acórdãos novos.

Hoje no review descobrimos vários problemas:

### 1.1 Cobertura incompleta
- `SPIDERS=(stj sta tc tcon trl trp trc trg tre tcas tcan)` — **falta `tc_official`**
- Novos acórdãos publicados em `tribunalconstitucional.pt/tc/acordaos/*` só
  são apanhados pelo monthly rescan (1º do mês) — gap de até 31 dias

### 1.2 Robustez frágil
- Sem timeout per-spider — um hang prende tudo
- Sem retry on transient failures — DGSI down/lento perde items
- `|| true` em Meili re-index + DB count → encobre falhas
- Sem `set -o pipefail` — pipes ocultam exit codes
- Race condition com overnight slot 00:00 (termina 04:30, daily começa 04:30)

### 1.3 Performance pobre
- 11 spiders sequenciais × ~13min/spider = 144min wall
- Cold-start docker compose per spider (overhead ~12s × 11 = 2min)

### 1.4 Operations
- Cron daemon não auto-recarrega cron.d files → deploy hoje aboutou primeira
  daily-update às 04:30 UTC (e o de 06:30 anterior). Restart manual feito mas
  precisa hook no deploy.sh
- Sem memory limits em docker run → cron daemon hoje estava com 2.2GB peak

### 1.5 Observabilidade fraca
- Grep filter `item_scraped_count|finish_reason|Failed|Traceback` perde muito
- Sem aggregate per-spider stats no fim
- HC ping só status, sem corpo informativo
- Partial failures (e.g. 2/11 spiders falharam) não alertam

### 1.6 Correctness
- Meili re-index lê watermark sem coordinate com overnight em curso
- Re-index corre mesmo com 0 acórdãos novos (desperdício)

---

## 2. Objetivos

- **OBJ-1**: 0% de gaps cross-source: tc_official incluído no daily
- **OBJ-2**: Wall ≤ 60min (de 144 → 50min target)
- **OBJ-3**: 0 hangs silenciosos: per-spider timeout + retry
- **OBJ-4**: Detecção total de falhas: structured logs + HC ping body + alerting de partial failures
- **OBJ-5**: 0 erros encobertos: remover `|| true` patterns onde fail-loud é correto
- **OBJ-6**: Race-safe coordination com overnight + monthly rescan
- **OBJ-7**: Deploy.sh auto-reload cron quando cron.d muda

---

## 3. Requisitos Funcionais

### 3.1 Cobertura (FR-A)
- **FR-A1**: `SPIDERS` array inclui `tc_official` além dos 11 DGSI
- **FR-A2**: Probe pre-flight verifica AMBOS DGSI + tribunalconstitucional.pt
  (skip clean se algum down, log claro)

### 3.2 Robustez (FR-B)
- **FR-B1**: `timeout 30m` per spider (kill se exceder; log warning)
- **FR-B2**: Per-spider retry 1× em falha (e.g. 503 sustained, timeout)
- **FR-B3**: `set -o pipefail` no top do script
- **FR-B4**: Remover `|| true` de:
  - Meili re-index (linha 61) — falhas devem dar exit non-zero
  - DB count after (linha 64) — fail loud
  - Audit log insert (linha 70) — log warning mas não bloqueia (lower stakes)
- **FR-B5**: Gate coordenação com overnight: skip daily-update se
  `togga-overnight-*` containers a correr (mesmo padrão de tc-descritores
  com `OVERNIGHT_TC=...`)
- **FR-B6**: Mover schedule para 04:35 UTC (após overnight 00:00 slot
  garantidamente terminar — 4.5h + buffer)

### 3.3 Performance (FR-C)
- **FR-C1**: Parallelize 3 spiders concurrent via `xargs -P3`
  - DGSI tolera 7 paralel em overnight; daily com 3 + meilisearch em ramping
    fica dentro do polite limit
  - tc_official corre paralel a DGSI (servidor diferente)
- **FR-C2**: Docker memory limit `--memory 512m` per spider run (prevenção
  contra leaks)
- **FR-C3**: Target wall ≤ 60min (medido em 3 runs consecutivos)

### 3.4 Operations (FR-D)
- **FR-D1**: `deploy.sh` detecta se `scripts/cron.d/` mudou no git pull e
  faz `sudo systemctl restart cron` automaticamente
- **FR-D2**: Per-spider summary extraído do Scrapy stats:
  - `inserts_new`, `updates_changed`, `errors`, `elapsed_s`
  - Escrito para `/var/log/togga/delta-daily-stats-YYYY-MM-DD.tsv`
- **FR-D3**: Audit log entry estruturado:
  - `spiders_ok`: int
  - `spiders_failed`: list of names
  - `errors_total`: int
  - `tc_official_new`: int
  - `wall_seconds`: int

### 3.5 Observabilidade (FR-E)
- **FR-E1**: HC ping body com summary one-line: `+45 novos | 12/12 ok | wall=42min`
- **FR-E2**: Partial failure ping: se `spiders_failed > 0`, ping `/fail`
  endpoint com lista
- **FR-E3**: Estrutured `set -x` em modo debug se `DAILY_DEBUG=1` (off por
  default)

### 3.6 Correctness (FR-F)
- **FR-F1**: Skip Meili re-index se `+novos == 0` (poupa ~5min)
- **FR-F2**: Meili re-index incremental usa lock `/var/lock/togga-meili-reindex.lock`
  para coordenar com overnight Meili sync

---

## 4. Não-objetivos

- Não migrar para sistema de jobs (Celery/RQ); cron + bash continua suficiente
- Não substituir Scrapy por outro framework
- Não fazer alteração radical à estrutura `delta_pages=3` (semântica core inalterada)

---

## 5. Roadmap

7 commits sequenciais num único PR:

| # | Commit | Files | Objetivo |
|---|---|---|---|
| 1 | PRD doc | `_phoenix-output/planning-artifacts/prd-togga-daily-update-overhaul.md` | Este file |
| 2 | Cobertura | `scripts/daily-update.sh` | FR-A1, FR-A2 |
| 3 | Robustez | `scripts/daily-update.sh` + `scripts/cron.d/togga-daily-update` | FR-B1..B6 |
| 4 | Performance | `scripts/daily-update.sh` | FR-C1, FR-C2, FR-C3 |
| 5 | Operations | `scripts/deploy.sh` | FR-D1 |
| 6 | Observability | `scripts/daily-update.sh` + helper | FR-D2, FR-D3, FR-E1, FR-E2, FR-E3 |
| 7 | Correctness | `scripts/daily-update.sh` | FR-F1, FR-F2 |

---

## 6. Critérios de aceitação

- [ ] 1 run completo em prod com wall ≤ 60min
- [ ] tc_official em SPIDERS — verificar que tc_official deltapages corre
- [ ] Per-spider timeout testado (introduzir um spider que demora > 30min para verificar kill)
- [ ] HC ping body inspecionável em healthchecks.io dashboard
- [ ] Audit log row tem todos os campos estruturados
- [ ] `deploy.sh` modifica cron.d → restart cron automaticamente
- [ ] Skip Meili reindex confirmado em runs com 0 acórdãos novos (e.g. Domingo)
