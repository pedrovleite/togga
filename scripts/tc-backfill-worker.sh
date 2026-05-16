#!/bin/bash
# Worker do TC backfill (PRD backfill-efficiency Epic 2).
#
# Processa jobs em `tc_backfill_jobs` com status='queued'. Apenas 1 job
# de cada vez (lock partial unique index garante na DB; lock OS adicional
# para evitar 2 workers simultâneos no mesmo host).
#
# Disparado:
#   - via cron `togga-tc-backfill` a cada 5 min
#   - manualmente: `sudo /opt/togga/scripts/tc-backfill-worker.sh`
#
# Fluxo:
#   1. SELECT FOR UPDATE SKIP LOCKED do próximo `queued`.
#   2. UPDATE status='running' + started_at + subprocess_pid.
#   3. docker compose run --rm crawler scrapy crawl tc_official \
#        -a year_min=X -a year_max=Y
#   4. UPDATE status='completed'/'failed' + finished_at + last_processed_year.
#   5. Story 2.3: se completed, encadeia `tc_backfill_descritores
#      --since-job-id=$JOB_ID --emit-coverage-json`. Lê coverage_pct
#      e marca `completed_with_warnings` se <90%.

set -e

LOG_DIR="${TOGGA_LOG_DIR:-/var/log/togga}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/tc-backfill-worker-$(date +%Y-%m-%d).log"

log() { echo "$(date +'%Y-%m-%d %H:%M:%S') $@" | tee -a "$LOG_FILE"; }

# JOB_ID é populado depois que reclamamos um job. Trap garante que
# nunca deixamos um job órfão em `running` se o script morrer entre
# o claim e o update final (ex.: kernel kill, set -e em update intermédio).
JOB_ID=""
cleanup() {
    local rc=$?
    if [ -n "$JOB_ID" ]; then
        # Tentar marcar como failed só se ainda estiver em running.
        # `|| true` para não trap recursive.
        docker compose -f docker-compose.prod.yml exec -T db \
            psql -U postgres -d togga -c "
                UPDATE tc_backfill_jobs
                SET status='failed', finished_at=NOW(),
                    errors=errors || jsonb_build_array(jsonb_build_object(
                        'at', NOW()::text,
                        'reason', 'worker_exit_orphan',
                        'rc', $rc
                    )),
                    updated_at=NOW()
                WHERE job_id='$JOB_ID' AND status='running';
            " 2>>"$LOG_FILE" || true
        log "cleanup: job $JOB_ID marked failed (rc=$rc)"
    fi
}
trap cleanup EXIT

LOCK="/var/lock/togga-tc-backfill-worker.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
    # Outro worker em execução — sair em silêncio (cron volta a tentar).
    exit 0
fi

# Story 5.5: lock exclusivo vs overnight crawl. Se há containers
# `togga-overnight-*` activos, este job é adiado para o próximo tick
# (5 min). Investigação Story 5.4 mostrou que executar TC backfill em
# concorrência com 4 spiders DGSI satura bandwidth/DB e mata 18+ spiders
# pelo watchdog. Para troubleshoot, operador pode forçar via env
# `TC_BACKFILL_FORCE=1` (ex.: emergency manual run).
if [ "${TC_BACKFILL_FORCE:-0}" != "1" ]; then
    OVERNIGHT_RUNNING=$(docker ps --filter "name=togga-overnight-" --format '{{.Names}}' 2>/dev/null | head -1)
    if [ -n "$OVERNIGHT_RUNNING" ]; then
        log "skipped: overnight container running ($OVERNIGHT_RUNNING) — TC backfill awaits clear window"
        exit 0
    fi
fi

cd /opt/togga

# psql helper — corre dentro do container db.
psql_q() {
    docker compose -f docker-compose.prod.yml exec -T db \
        psql -U postgres -d togga -t -A -F'|' -c "$1"
}

# 1. Apanha o próximo job queued (atómico via UPDATE...RETURNING).
#
# `psql -t -A -F'|'` devolve a row (se houver) + sempre a command tag
# "UPDATE N" como linha extra. Filtramos por linhas que contenham `|`
# para isolar a row real — a command tag não tem `|`. Robusto a 0 ou 1
# row de retorno.
JOB_RAW=$(psql_q "
    UPDATE tc_backfill_jobs
    SET status = 'running',
        started_at = NOW(),
        subprocess_pid = $$,
        updated_at = NOW()
    WHERE job_id = (
        SELECT job_id FROM tc_backfill_jobs
        WHERE status = 'queued'
        ORDER BY created_at
        FOR UPDATE SKIP LOCKED
        LIMIT 1
    )
    RETURNING job_id, year_min, year_max, last_processed_year;
")
JOB=$(echo "$JOB_RAW" | grep '|' | head -1)

if [ -z "$JOB" ]; then
    # Nenhuma row devolvida — nada para fazer. Silent exit.
    exit 0
fi

JOB_ID=$(echo "$JOB" | cut -d'|' -f1 | tr -d '[:space:]')
YEAR_MIN=$(echo "$JOB" | cut -d'|' -f2 | tr -d '[:space:]')
YEAR_MAX=$(echo "$JOB" | cut -d'|' -f3 | tr -d '[:space:]')
RESUME_FROM=$(echo "$JOB" | cut -d'|' -f4 | tr -d '[:space:]')

# Defensa em profundidade: se o parse não produzir um UUID válido,
# abortar antes de lançar o spider. Story 2.1 já cria com gen_random_uuid().
if ! echo "$JOB_ID" | grep -qE '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'; then
    log "ERRO: JOB_ID parsed '$JOB_ID' não é UUID — abort. Raw:"
    log "$JOB_RAW"
    JOB_ID=""  # impede o trap de tentar update com UUID inválido
    exit 1
fi

# Resume: se há last_processed_year, retomar a partir de last+1.
if [ -n "$RESUME_FROM" ] && [ "$RESUME_FROM" != "" ]; then
    EFFECTIVE_MIN=$((RESUME_FROM + 1))
    if [ "$EFFECTIVE_MIN" -gt "$YEAR_MAX" ]; then
        log "job $JOB_ID: resume above year_max — marking completed"
        psql_q "UPDATE tc_backfill_jobs
                SET status='completed', finished_at=NOW(), updated_at=NOW()
                WHERE job_id='$JOB_ID';"
        JOB_ID=""  # trap não precisa limpar
        exit 0
    fi
    log "job $JOB_ID: resuming from year $EFFECTIVE_MIN (last_processed=$RESUME_FROM)"
else
    EFFECTIVE_MIN=$YEAR_MIN
fi

log "=== job $JOB_ID: tc_official year_min=$EFFECTIVE_MIN year_max=$YEAR_MAX ==="

START=$(date +%s)
EXIT_CODE=0

# 2. Lançar o crawler. Captura output para o log e para detectar
#    item_scraped_count. Não usa stdin.
SPIDER_OUTPUT=$(docker compose -f docker-compose.prod.yml --profile crawl run --rm \
    crawler scrapy crawl tc_official \
    -a year_min=$EFFECTIVE_MIN -a year_max=$YEAR_MAX 2>&1) || EXIT_CODE=$?

echo "$SPIDER_OUTPUT" >> "$LOG_FILE"

ELAPSED=$(( $(date +%s) - START ))
log "job $JOB_ID: spider exit=$EXIT_CODE elapsed=${ELAPSED}s"

# Extract item_scraped_count / inserts_new do output do spider.
ITEMS_SCRAPED=$(echo "$SPIDER_OUTPUT" | grep -oE "'item_scraped_count': [0-9]+" | tail -1 | grep -oE '[0-9]+' || echo "0")
INSERTS_NEW=$(echo "$SPIDER_OUTPUT" | grep -oE "togga/inserts_new: [0-9]+" | tail -1 | grep -oE '[0-9]+' || echo "0")
ITEMS_SCRAPED="${ITEMS_SCRAPED:-0}"
INSERTS_NEW="${INSERTS_NEW:-0}"

# 3. Update final state. `JOB_ID` é limpo após cada branch para o trap
#    de cleanup não fazer UPDATE redundante no exit normal.
if [ "$EXIT_CODE" -eq 0 ]; then
    psql_q "UPDATE tc_backfill_jobs
            SET status='completed',
                finished_at=NOW(),
                last_processed_year=$YEAR_MAX,
                items_scraped=$ITEMS_SCRAPED,
                inserts_new=$INSERTS_NEW,
                updated_at=NOW()
            WHERE job_id='$JOB_ID';"
    log "job $JOB_ID: spider COMPLETED items=$ITEMS_SCRAPED inserts_new=$INSERTS_NEW"

    # Story 2.3: chain Pass 2 dos descritores. Só para acórdãos
    # criados durante a janela deste job (via --since-job-id).
    # Limita o custo: ~5-10 min por job, mesmo em runs grandes
    # (vs. ~90 min em modo full).
    #
    # Gate vs overnight tc_official: o worker entra com gate no topo,
    # mas o chain corre depois do spider — overnight pode arrancar
    # entretanto. Skip do chain protege contra deadlocks em `acordaos`
    # (32 ocorrências em 2026-05-16). O chain é idempotente: o próximo
    # `tc-descritores-weekly` ou worker run apanha os mesmos items via
    # `--since-job-id`.
    OVERNIGHT_TC_NOW=$(docker ps --filter "name=togga-overnight-tc_official" --format '{{.Names}}' 2>/dev/null | head -1)
    if [ -n "$OVERNIGHT_TC_NOW" ] && [ "${TC_DESCRITORES_FORCE:-0}" != "1" ]; then
        log "job $JOB_ID: skipping descritores chain — overnight tc_official running ($OVERNIGHT_TC_NOW)"
        JOB_ID=""
        exit 0
    fi
    log "job $JOB_ID: chaining descritores pass (Story 2.3)"
    DESC_START=$(date +%s)
    DESC_EXIT=0
    DESC_OUTPUT=$(docker compose -f docker-compose.prod.yml --profile crawl run --rm \
        crawler python scripts/tc_backfill_descritores.py \
        --since-job-id="$JOB_ID" --emit-coverage-json 2>&1) || DESC_EXIT=$?
    echo "$DESC_OUTPUT" >> "$LOG_FILE"
    DESC_ELAPSED=$(( $(date +%s) - DESC_START ))

    # Sentinel `COVERAGE_JSON: {...}` é emitido pelo script no final.
    # Filtramos pela linha que arranca com o prefixo — robusto a logs
    # de stderr interleaved e independente de nesting do JSON.
    DESC_JSON=$(echo "$DESC_OUTPUT" | grep '^COVERAGE_JSON: ' | tail -n 1 | sed 's/^COVERAGE_JSON: //')
    COVERAGE_PCT=$(echo "$DESC_JSON" | python3 -c "import json,sys; d=json.loads(sys.stdin.read() or '{}'); print(d.get('coverage_pct', 0))" 2>/dev/null || echo "0")
    DESC_TOTAL=$(echo "$DESC_JSON" | python3 -c "import json,sys; d=json.loads(sys.stdin.read() or '{}'); print(d.get('total', 0))" 2>/dev/null || echo "0")

    if [ "$DESC_EXIT" -ne 0 ]; then
        # Pass 2 falhou — não é fatal. Backfill ficou OK, só a chain
        # de descritores é que está incompleta. Marcamos warnings.
        log "job $JOB_ID: descritores pass FAILED exit=$DESC_EXIT elapsed=${DESC_ELAPSED}s — marking completed_with_warnings"
        psql_q "UPDATE tc_backfill_jobs
                SET status='completed_with_warnings',
                    errors=errors || jsonb_build_array(jsonb_build_object(
                        'at', NOW()::text,
                        'reason', 'descritores_pass_failed',
                        'exit_code', $DESC_EXIT
                    )),
                    updated_at=NOW()
                WHERE job_id='$JOB_ID';"
    elif [ "$DESC_TOTAL" = "0" ]; then
        # Janela do job não produziu acórdãos novos (ex.: year range
        # não tinha nada novo). Não há nada para reconciliar — não é
        # warning, é "ok, sem trabalho". Não tocamos no status.
        log "job $JOB_ID: descritores pass — 0 acórdãos no scope, nada a reconciliar"
    else
        BELOW_THRESHOLD=$(python3 -c "print(1 if float('$COVERAGE_PCT') < 90.0 else 0)" 2>/dev/null || echo "0")
        if [ "$BELOW_THRESHOLD" = "1" ]; then
            log "job $JOB_ID: descritores coverage=${COVERAGE_PCT}% (n=$DESC_TOTAL) < 90% — marking completed_with_warnings"
            psql_q "UPDATE tc_backfill_jobs
                    SET status='completed_with_warnings',
                        descritores_coverage_pct=$COVERAGE_PCT,
                        updated_at=NOW()
                    WHERE job_id='$JOB_ID';"
        else
            log "job $JOB_ID: descritores coverage=${COVERAGE_PCT}% (n=$DESC_TOTAL) elapsed=${DESC_ELAPSED}s — COMPLETED"
            psql_q "UPDATE tc_backfill_jobs
                    SET descritores_coverage_pct=$COVERAGE_PCT,
                        updated_at=NOW()
                    WHERE job_id='$JOB_ID';"
        fi
    fi
    JOB_ID=""
else
    # Failed — preserva last_processed_year (worker estima como último ano
    # processado com sucesso; aproximação: EFFECTIVE_MIN-1 se nada saiu,
    # ou estimativa baseada em items_scraped).
    ESTIMATED_LAST=$((EFFECTIVE_MIN - 1))
    psql_q "UPDATE tc_backfill_jobs
            SET status='failed',
                finished_at=NOW(),
                last_processed_year=COALESCE(last_processed_year, $ESTIMATED_LAST),
                items_scraped=GREATEST(items_scraped, $ITEMS_SCRAPED),
                inserts_new=GREATEST(inserts_new, $INSERTS_NEW),
                errors=errors || jsonb_build_array(jsonb_build_object(
                    'at', NOW()::text,
                    'exit_code', $EXIT_CODE,
                    'effective_min', $EFFECTIVE_MIN,
                    'year_max', $YEAR_MAX
                )),
                updated_at=NOW()
            WHERE job_id='$JOB_ID';"
    log "job $JOB_ID: FAILED exit=$EXIT_CODE last_year=$ESTIMATED_LAST"
    JOB_ID=""
fi

# Rotação 90 dias.
find "$LOG_DIR" -name 'tc-backfill-worker-*.log' -mtime +90 -delete 2>/dev/null || true
