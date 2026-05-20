# Recovery Roadmap — Multi-Acórdão

> Plano operacional COMPLETO para recuperar todos os acórdãos
> historicamente colapsados pelo UPSERT v1, cross-tribunal.
> Complementa `multi-acordao-deploy.md` (que cobre migration + flip).
>
> Insight chave (2026-05-20): a perda histórica não é permanente —
> DGSI/TC servers ainda têm todos os hex IDs originais; `audit_coverage`
> descobre os que não estão no `url_original` actual e re-recovery com
> v2 cria rows novos.

**Versão:** 1.0
**Data:** 2026-05-20
**Autor:** Pedro (Product Owner) + Claude
**Pré-condição:** migration 023 aplicada + pipeline v2 activo (já feito hoje)

---

## Princípio operacional

```
v1 UPSERT (tribunal, processo) historicamente:
  - DB tinha hex_A em url_original
  - Recovery fetched hex_B (mesmo processo) → UPDATE row com hex_B
  - hex_A "perdido" do DB.url_original

v2 UPSERT (tribunal, source, url_original) agora:
  - audit_coverage descobre hex_A como missing
  - v2 recovery: INSERT new row (hex_A não existe como url_original)
  - DB agora tem hex_A + hex_B como rows distintas

Resultado: 1 iteração audit+recovery por tribunal recupera (quase) tudo.
Limite: parse_fails (páginas vazias no servidor) ficam missing
permanently até fonte preencher.
```

---

## Estado actual (2026-05-20 18:30 UTC)

| Tribunal | Source | Universe | DB rows actual | Gap | Status |
|---|---|---|---|---|---|
| **TC** | tc_official | 29,231 | 27,115 (subindo) | -2,116 | ✅ recovery v4 EM CURSO (41% done) |
| STA | dgsi | 89,700 | 65,379 | -24,321 | ❌ pendente |
| STJ | dgsi | 73,000 | 68,654 | -4,346 | ❌ pendente |
| TRP | dgsi | 63,500 | 62,557 | -943 | ❌ pendente |
| TRL | dgsi | 60,263 | 56,773 | -3,490 | ❌ pendente |
| TCAS | dgsi | 24,530 | 24,543 | +13 | ⚠️ universe stale, re-audit |
| TCAN | dgsi | 14,146 | 14,172 | +26 | ⚠️ universe stale, re-audit |
| TRG | dgsi | 15,238 | 15,246 | +8 | ⚠️ universe stale, re-audit |
| TRE | dgsi | 17,759 | 17,759 | 0 | ⚠️ universe stale, re-audit |
| TRC | dgsi | 16,318 | 16,318 | 0 | ⚠️ universe stale, re-audit |
| TC | dgsi | 6,107 | 5,582 | -525 | ❌ pendente |
| TCON | dgsi | 1,209 | 1,209 | 0 | ✓ aparentemente fechado |

**Total acórdãos a recuperar (estimate baseline)**: ~40k (mas data_loss_audit
sugere 97% distinct → real é provavelmente +50-80k cross-tribunal)

---

## Cálculo de tempo por tribunal

Para cada tribunal: **3 fases**, custos rate-limited por DGSI 1s/req
ou TC 1.5s/req:

### Fase A — `audit_coverage` (full grid walk)

```
pages_to_walk ≈ universe / 100 + 5 buffer pages
wall = pages × 1.5s × (1/concurrent)
```

| Tribunal | Pages | Wall (concurrent=1) | Wall (concurrent=2) |
|---|---|---|---|
| STA | 902 | 23min | 12min |
| STJ | 735 | 18min | 9min |
| TRP | 640 | 16min | 8min |
| TRL | 608 | 15min | 8min |
| TC tc_official | 295 (year-based) | 50min | 25min |
| TCAS | 250 | 6min | 3min |
| TRE | 183 | 5min | 3min |
| TRC | 168 | 4min | 2min |
| TRG | 158 | 4min | 2min |
| TCAN | 147 | 4min | 2min |
| TC dgsi | 67 | 2min | 1min |
| TCON | 17 | 30s | 15s |
| **Total audit (sequential)** | — | **~98min** | **~50min** |

### Fase B — recovery scrapy (URLs missing)

```
urls_missing ≈ universe × pct_distinct (data_loss_audit)
wall = urls × delay / concurrent
```

Para DGSI usar `pct_distinct ≈ 5-10%` (gap entre universe e db) como
proxy ate ter data_loss_audit completo. TC tc_official: já temos ~4,366
missing actual em audit v3.

| Tribunal | Missing estimate | Wall (concurrent=2, delay=1.5s) |
|---|---|---|
| STA | ~24,000 | 5h |
| STJ | ~4,500 | 56min |
| TRP | ~1,000 | 12min |
| TRL | ~3,500 | 44min |
| TC tc_official | ~4,366 (v4 actual) | 55min (3h estado real por server-slow) |
| TCAS | ~3,000 (estimate) | 38min |
| TRE | ~3,000 | 38min |
| TRC | ~2,000 | 25min |
| TRG | ~2,000 | 25min |
| TCAN | ~2,000 | 25min |
| TC dgsi | ~525 | 7min |
| TCON | 0 | — |
| **Total recovery (sequential, concurrent=2)** | — | **~13.5h** |

### Fase C — verification re-audit + sample

```
re-audit: mesma wall da Fase A
sample classify 50 URLs: ~2min
```

Total por tribunal verification: ~30min wall extra.

---

## Roadmap calendárico

### Phase 6 — TC tc_official (em curso)

- v4 recovery a correr (Up 1h, 41% done)
- ETA fechar: ~20:00 UTC hoje
- Esperado: +3,500-3,800 inserts new
- Next: Phase 5 Meili re-index após v4 fechar

### Phase 5 — Meilisearch re-index

- Wall: ~30min
- **Quando**: imediatamente após TC v4 fechar
- Cron já pausado (Pre-Phase 0). Re-arrancar depois.
- Cmd: `./scripts/meili-reindex-bluegreen.sh`

### Phase 6b — TC tc_official iteration 2

- Após v4 + Meili, re-correr `audit_coverage_tc.py`
- Esperado missing < 500 (parse_fails maioria)
- Se >500 hex IDs novos: 2ª recovery (rápida, ~15min)
- **Wall total**: 1h

### Phase 7 — DGSI cross-tribunal

**Estratégia: paralelizar 3-4 tribunais com rate-budget compartilhado.**

Para parallel safety: 3 spiders × 1s delay = 3 req/s para DGSI (servidor único).
DGSI tolera (já fazemos 7 spiders em overnight). Mas durante daily-update window,
descer para 2 paralelos.

#### Phase 7.1 — Pequenos (verificação stale universes)

Run **em paralelo** (5 tribunais):
- TCAS, TCAN, TRE, TRC, TRG, TCON, TC dgsi
- Total wall: ~30min audit + ~2h recovery + ~30min verify = **~3h**
- Janela: weekend ou overnight

#### Phase 7.2 — TRL + TRP + STJ

- TRL: 15min audit + 44min recovery = 1h
- TRP: 16min audit + 12min recovery = 28min
- STJ: 18min audit + 56min recovery = 1h14min
- 3 paralel: max 1h14min wall + verify 30min = **~2h**

#### Phase 7.3 — STA (mais grande)

- 23min audit + **5h recovery** = 5h23m
- Sozinho ou + small ones em paralelo
- **Wall**: ~6h
- Janela: weekend overnight

#### Total Phase 7

| Sub-phase | Wall (paralel optimized) | Calendar |
|---|---|---|
| 7.1 (small tribunais) | 3h | sábado tarde |
| 7.2 (TRL+TRP+STJ) | 2h | sábado noite |
| 7.3 (STA) | 6h | domingo overnight |
| **Total** | **~11h** | **2-3 dias calendar** |

### Phase 8 — Monitoring

- Cron `check-multi-acordao-ratio.sh` install
- Verify dashboard col em `/admin/crawler`
- Wall: 30min, qualquer dia

### Phase 9 — Final verification

- Re-correr `data_loss_audit.py` cross-tribunal pós-recovery
- Esperado: %distinct desce drasticamente (de 97% para <5%)
- Wall: 30min total
- Calendar: 1 semana após Phase 7

---

## Sumário tempo total

| Tier | Wall | Calendar |
|---|---|---|
| Hoje (Phase 6 TC + Meili) | ~3h restantes | esta noite |
| Phase 6b TC iteration 2 | 1h | amanhã morning |
| Phase 7.1 small DGSI | 3h | sábado tarde |
| Phase 7.2 medium DGSI | 2h | sábado noite |
| Phase 7.3 STA | 6h | domingo overnight |
| Phase 8 monitoring | 30min | qualquer day |
| Phase 9 final audit | 30min | semana 23 |
| **GRAND TOTAL WALL** | **~16h spider-time** | **~5 dias calendar** |

---

## Comandos operacionais (template)

### Audit per tribunal (DGSI)

```bash
ssh togga
cd /opt/togga
docker compose -f docker-compose.prod.yml --profile crawl run --rm \
  -v /tmp:/audit crawler \
  python -m scripts.audit_coverage --tribunal STA --output /audit/sta_missing.txt
```

### Recovery per tribunal (com v2)

```bash
docker compose -f docker-compose.prod.yml --profile crawl run --name togga-{trib}-recover -d \
  -v /tmp:/audit \
  -e PIPELINE_CONFLICT_KEY=v2 \
  crawler \
  scrapy crawl {trib_lower} \
  -a audit_urls_file=/audit/{trib_lower}_missing.txt \
  -s CONCURRENT_REQUESTS=2 -s DOWNLOAD_DELAY=1.0
```

### Verificação ratio

```bash
docker exec togga-db-1 psql -U postgres -d togga -c \
  "REFRESH MATERIALIZED VIEW CONCURRENTLY mv_rows_per_unique_proc"

docker exec togga-db-1 psql -U postgres -d togga -c \
  "SELECT tribunal, source, rows, unique_proc, ratio
   FROM mv_rows_per_unique_proc ORDER BY ratio DESC"
```

---

## Critérios de sucesso

Por tribunal:
- Ratio rows/unique_proc > 1.05 (sinal forte de multi-acórdão a render)
- Recovery `inserts_new` > 0
- `data_loss_audit %distinct` < 10% (era 97% pré-migration)

Cross-tribunal final:
- Todos os 12 (tribunal, source) com ratio > 1.0 ou 100% confirmed coverage
- Healthcheck.io alert green
- Sample N=50 manual: confirma rows distintas para mesmo processo
