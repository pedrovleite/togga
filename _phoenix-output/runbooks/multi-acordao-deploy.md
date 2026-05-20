# Runbook — Multi-Acórdão Deploy

> Sequência operacional para aplicar o PRD `prd-togga-multi-acordao.md`
> em prod. Cobre Phase 2 (migration), Phase 3 (pipeline flip), Phase 5
> (Meili re-index) e Phase 6 (re-crawl TC).

**Operador:** dev oncall (Linus equivalente).
**Janela recomendada:** CON-8 — **03:00-05:00 UTC** (overnight Lisboa).
**Total wall:** ~6h (migration 5min + pipeline flip 30min + Meili
reindex 30min + TC re-crawl ~5h).

---

## Pre-flight checklist

- [ ] PR #139 (backend) merged em main
- [ ] PR #140 (frontend) merged em main
- [ ] PR #141 (monitoring) merged em main
- [ ] PR #142 (Meili) merged em main
- [ ] PR #143 (este runbook) merged
- [ ] `data_loss_audit.py` correu (FR-A) — relatório lido
- [ ] Decisão scope (FR-A3) tomada: TC-only OR cross-tribunal
- [ ] Snapshot DB pre-migration: `docker exec togga-db-1 pg_dump
      togga > /tmp/togga-pre-023.dump`
- [ ] **TODOS os crons togga-\* PAUSADOS** (ver Pre-Phase 0)

---

## Pre-Phase 0 — Pause all crons (CRITICAL)

**Race window** (code review MA-4): entre migration apply (Phase 2 drop
constraint) e pipeline flip v2 (Phase 3 step 4), cron jobs que disparam
pipeline v1 vão dar `ERROR: there is no unique or exclusion constraint
matching the ON CONFLICT specification` — porque
`ON CONFLICT (tribunal, processo)` deixou de existir.

```bash
ssh togga

# Pausa TODOS os crons togga-* (excepto backup + certbot que não tocam DB)
sudo bash -c '
  for f in /etc/cron.d/togga-overnight \
           /etc/cron.d/togga-daily-update \
           /etc/cron.d/togga-monthly-full-rescan \
           /etc/cron.d/togga-rescan-watchdog \
           /etc/cron.d/togga-tc-backfill-worker \
           /etc/cron.d/togga-tc-descritores \
           /etc/cron.d/togga-universe-discover \
           /etc/cron.d/togga-rate-check \
           /etc/cron.d/togga-mv-efficiency-refresh; do
    [ -f "$f" ] && mv "$f" "$f.paused"
  done
'

# Verifica: só backup + certbot ficam ON
ls /etc/cron.d/togga-* 2>/dev/null | grep -v ".paused\|.bak"

# Aborta qualquer crawl/audit container em curso
docker ps --filter "name=togga-overnight\|togga-crawler-run\|togga-recovery\|togga-audit" \
  --format "{{.Names}}" | xargs -r docker stop
```

**Resume após Phase 3 step 7 sucesso** (smoke test v2 OK):

```bash
sudo bash -c '
  for f in /etc/cron.d/togga-*.paused; do
    mv "$f" "${f%.paused}"
  done
'
ls /etc/cron.d/togga-*
```

---

## Phase 2 — Migration Schema (15 min wall)

```bash
ssh togga
cd /opt/togga
git pull origin main

# Step 1: pre-check
docker compose -f docker-compose.prod.yml exec -T db \
  psql -U postgres -d togga -f /dev/stdin < db/scripts/precheck_unique_url.sql
# EXPECTED: 0 rows
# IF > 0: STOP. Run db/scripts/dedup_url_original.sql with manual review.

# Step 2: apply migration via deploy.sh (lê .notxn suffix)
./scripts/deploy.sh
# Verifica em logs: "→ 023_unique_url_original.notxn.sql (no-txn mode)"
# Wall: 1-3min (CREATE INDEX CONCURRENTLY)

# Step 3: verify
docker exec togga-db-1 sh -c 'psql -U postgres -d togga -c "\d acordaos"' \
  | grep -E "tribunal_source_url|tribunal_processo"
# EXPECTED: acordaos_tribunal_source_url_key UNIQUE CONSTRAINT
#           acordaos_tribunal_processo_key AUSENTE
```

**Rollback (se algo correr mal):**
```bash
docker exec -i togga-db-1 psql -U postgres -d togga < db/migrations/023_rollback.sql
```
**WARNING**: rollback FALHA se pipeline v2 já inseriu rows multi-acórdão.
Detectar com: `SELECT tribunal, processo, COUNT(*) FROM acordaos WHERE
removed_at IS NULL GROUP BY 1,2 HAVING COUNT(*) > 1;` — esperado 0
antes da v2 flip.

---

## Phase 3 — Pipeline flip v1 → v2 (30 min wall)

Pre-condition: Phase 2 done.

```bash
# Step 1: rebuild crawler image com flag default v1
cd /opt/togga
docker compose -f docker-compose.prod.yml --profile crawl build crawler

# Step 2: smoke test v1 (deve continuar a funcionar)
docker compose -f docker-compose.prod.yml --profile crawl run --rm \
  -e PIPELINE_CONFLICT_KEY=v1 crawler \
  scrapy crawl trp -s CLOSESPIDER_PAGECOUNT=2
# EXPECTED: 0 errors, inserts/updates normal

# Step 3: flip env var em docker-compose.prod.yml
# (edit file, set PIPELINE_CONFLICT_KEY=v2 no service crawler)
vim docker-compose.prod.yml

# Step 4: smoke test v2
docker compose -f docker-compose.prod.yml --profile crawl run --rm \
  -e PIPELINE_CONFLICT_KEY=v2 crawler \
  scrapy crawl tc_official -a audit_urls_file=/tmp/tc_missing_v3.txt \
  -s CLOSESPIDER_ITEMCOUNT=5
# EXPECTED: log "PostgresPipeline using conflict_key=v2"
# EXPECTED: inserts_new > 0 (cria rows multi-acórdão)

# Step 5: monitor 15min via crawl_run_stats
docker exec togga-db-1 psql -U postgres -d togga -c \
  "SELECT tribunal, inserts_new, updates_changed, finish_reason
   FROM crawl_run_stats ORDER BY started_at DESC LIMIT 5"
```

**Rollback (degradação detectada):**
- Edit `docker-compose.prod.yml`: `PIPELINE_CONFLICT_KEY=v1`
- `docker compose -f docker-compose.prod.yml restart crawler`
- 0 rebuild necessário.

---

## Phase 5 — Meilisearch Blue/Green (30 min wall)

Pre-condition: Phase 2 + Phase 3 done.

```bash
cd /opt/togga
./scripts/meili-reindex-bluegreen.sh
# Script vai pausar cron daily-update, rebuild index, swap, resync,
# rearranque cron. Interactive (precisa ENTER para confirmar steps).
```

Verificação:
```bash
# Count Meili igual a DB
curl -s http://localhost:7700/indexes/acordaos/stats \
  -H "Authorization: Bearer $MEILI_MASTER_KEY" | jq '.numberOfDocuments'

docker exec togga-db-1 psql -U postgres -d togga -tA -c \
  "SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL"
```

---

## Phase 6 — Re-Crawl TC tc_official (5-6h wall)

Pre-condition: Phase 2 + Phase 3 (v2 flipped) done.

```bash
# Scheduled em weekend (Sat-Sun) overnight UTC para evitar contention
# com daily-update cron.

ssh togga
cd /opt/togga

# Step 1: confirma flag v2
grep PIPELINE_CONFLICT_KEY docker-compose.prod.yml
# EXPECTED: v2

# Step 2: kick off re-crawl com rate-limit-safe
docker compose -f docker-compose.prod.yml --profile crawl run --rm -d \
  --name togga-tc-recrawl-v4 \
  -v /tmp:/audit \
  -e PIPELINE_CONFLICT_KEY=v2 \
  crawler \
  scrapy crawl tc_official \
  -a audit_urls_file=/audit/tc_missing_v3.txt \
  -s CONCURRENT_REQUESTS=1 -s DOWNLOAD_DELAY=2.0

# Step 3: monitor progress
watch -n 60 'docker exec togga-db-1 psql -U postgres -d togga -tA -c \
  "SELECT COUNT(*) FROM acordaos WHERE tribunal='\''TC'\'' AND source='\''tc_official'\'' AND criado_em > NOW() - INTERVAL '\''6 hours'\'' AND removed_at IS NULL"'

# Step 4 (kill switch caso necessário):
# docker stop togga-tc-recrawl-v4
# Pipeline é idempotente — re-arrancar com mesmo audit_urls_file continua.

# Step 5: post-run verification
docker exec togga-db-1 psql -U postgres -d togga -c \
  "SELECT tribunal, source, COUNT(*) AS rows, COUNT(DISTINCT processo) AS uniq,
   ROUND(COUNT(*)::numeric / NULLIF(COUNT(DISTINCT processo),0), 3) AS ratio
   FROM acordaos WHERE tribunal='TC' AND removed_at IS NULL GROUP BY 1,2"
# EXPECTED: ratio TC/tc_official > 1.10
# EXPECTED: rows TC/tc_official aumentou >= 3000
```

---

## Phase 7 — Re-Crawl DGSI (conditional)

Pre-condition: Phase 6 done + FR-A3 decision = "cross-tribunal" ou "urgent".

Per tribunal, 1 sweep por weekend:

```bash
# Para cada tribunal classificado como "needs re-crawl":
docker compose -f docker-compose.prod.yml --profile crawl run --rm -d \
  --name togga-{tribunal}-recrawl-v4 \
  -v /tmp:/audit \
  -e PIPELINE_CONFLICT_KEY=v2 \
  crawler \
  scrapy crawl {tribunal_lower} \
  -a audit_urls_file=/audit/{tribunal_lower}_missing.txt \
  -s CONCURRENT_REQUESTS=1 -s DOWNLOAD_DELAY=2.0
```

---

## Phase 8 — Monitoring + Alert (1 dia)

```bash
# Apply migration 024 (MV)
./scripts/deploy.sh
# verifica: \dm | grep rows_per_unique_proc

# Manual refresh inicial
docker exec togga-db-1 psql -U postgres -d togga -c \
  "REFRESH MATERIALIZED VIEW CONCURRENTLY mv_rows_per_unique_proc"

# Setup cron alert
sudo tee /etc/cron.d/togga-multi-acordao-ratio-check > /dev/null <<EOF
MULTI_ACORDAO_HC_URL=https://hc-ping.com/CHANGE_ME
0 * * * * root /opt/togga/scripts/check-multi-acordao-ratio.sh > /var/log/togga-multi-acordao-ratio.log 2>&1
EOF
```

---

## Success criteria

| Métrica | Pre | Post Phase 6 | Verify |
|---|---|---|---|
| Schema constraint | `(tribunal, processo)` | `(tribunal, source, url_original)` | `\d acordaos` |
| Pipeline flag | n/a (hardcoded v1) | v2 in env | `grep PIPELINE_CONFLICT_KEY docker-compose.prod.yml` |
| TC tc_official rows | 24,865 | ≥ 27,800 | SQL count |
| TC tc_official ratio | 1.000 | ≥ 1.10 | `SELECT ... FROM mv_rows_per_unique_proc` |
| `/processo/X` API | single object | list paginated | curl |
| `/processo/X` page | single render | N cards | browser |
| Meili count | ~X | ≥ DB count | `/indexes/acordaos/stats` |
| Healthcheck.io | unknown | green | dashboard hc-ping.com |

---

## Troubleshooting

### Migration 023 timeout
- `lock_timeout = '120s'` expira em load alto. Retry em janela mais quiet.
- CREATE INDEX CONCURRENTLY pode demorar mais (não bloqueia). Wait.

### Pipeline v2 errors após flip
- Check logs: `docker logs togga-crawler-{...} 2>&1 | grep -i "error\|conflict"`
- Likely cause: schema migration não foi aplicada. Verify constraint.
- Quick revert: `PIPELINE_CONFLICT_KEY=v1` + restart.

### Meili re-index falha mid-way
- `acordaos_v2` index pode ficar partial. Drop manualmente:
  `curl -X DELETE http://localhost:7700/indexes/acordaos_v2 -H "Authorization: Bearer $MEILI_MASTER_KEY"`
- Re-run script.
- Alias `acordaos` mantém-se intacto durante o populate — search OK.

### Re-crawl produz menos inserts que esperado
- Verify flag `PIPELINE_CONFLICT_KEY=v2` no docker-compose.
- Verify schema tem nova constraint.
- Check `data_loss_audit` ratio para validar expected.
