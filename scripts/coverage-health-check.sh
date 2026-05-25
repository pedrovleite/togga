#!/bin/bash
# Healthcheck: coverage gap per (tribunal, source) vs 24h ago.
# Alerta via healthchecks.io se drop > 2pp em qualquer linha OU
# se overnight log de hoje tem > 100 errors.
#
# Substitui FR-B2/B3 do PRD coverage-gap (arquivado) com solução leve.
# Captura cenários como o de 2026-05-21 (615 erros ingestion_lag silentes).
#
# Run via cron `togga-coverage-health-check` cada hora.

set -euo pipefail

REPO=/opt/togga
COMPOSE="docker compose -f $REPO/docker-compose.prod.yml"
PING_URL="${COVERAGE_HC_URL:-}"
DROP_PP_THRESHOLD="${DROP_PP_THRESHOLD:-2.0}"
ERROR_COUNT_THRESHOLD="${ERROR_COUNT_THRESHOLD:-100}"
STATE_FILE="/var/lib/togga/coverage-snapshot.tsv"

cd "$REPO"
mkdir -p "$(dirname "$STATE_FILE")"

# Floor update: garante universe_size >= COUNT(*) actual por (tribunal,
# source). Sem isto, daily-update + overnight inserem rows novas e
# universe_size fica stale (audit_coverage só actualiza quando manual).
# Sintoma: admin dashboard mostra coverage > 100% (observado 2026-05-21
# e 2026-05-25). Idempotente sub-second com GREATEST semantics.
$COMPOSE exec -T db psql -U postgres -d togga -c "
INSERT INTO tribunal_source_universe (tribunal, source, universe_size, updated_at)
SELECT tribunal, source, COUNT(*), NOW()
FROM acordaos WHERE removed_at IS NULL
GROUP BY tribunal, source
ON CONFLICT (tribunal, source) DO UPDATE
SET universe_size = GREATEST(tribunal_source_universe.universe_size, EXCLUDED.universe_size),
    updated_at = NOW();
" > /dev/null 2>&1 || true

# Current coverage per (tribunal, source): rows / universe_size
current=$($COMPOSE exec -T db psql -U postgres -d togga -tA -F$'\t' -c "
WITH db AS (
  SELECT tribunal, source, COUNT(*) AS rows
  FROM acordaos WHERE removed_at IS NULL
  GROUP BY tribunal, source
)
SELECT d.tribunal, d.source, d.rows,
  COALESCE(u.universe_size, 0) AS universe,
  ROUND(d.rows * 100.0 / NULLIF(u.universe_size, 0), 2) AS pct
FROM db d LEFT JOIN tribunal_source_universe u USING (tribunal, source)
ORDER BY d.tribunal, d.source")

violations=()

# Compare vs snapshot (if exists)
if [ -f "$STATE_FILE" ]; then
    while IFS=$'\t' read -r tribunal source rows universe pct; do
        [ -z "$tribunal" ] && continue
        old=$(grep -P "^${tribunal}\t${source}\t" "$STATE_FILE" 2>/dev/null | awk -F'\t' '{print $5}')
        [ -z "$old" ] && continue
        # pct novo vs antigo (drop > threshold é alerta)
        if awk "BEGIN { exit !(($old - $pct) > $DROP_PP_THRESHOLD) }"; then
            violations+=("$tribunal/$source coverage caiu de ${old}% → ${pct}% (>${DROP_PP_THRESHOLD}pp)")
        fi
    done <<< "$current"
fi

# Save current snapshot for next run
echo "$current" > "$STATE_FILE"

# Check error counts in today's overnight log (last 24h)
TODAY=$(date -u +%Y-%m-%d)
OVERNIGHT_LOG="/var/log/togga/overnight-${TODAY}.log"
if [ -f "$OVERNIGHT_LOG" ]; then
    # grep -c retorna 0 + exit 1 sem matches; `|| echo 0` duplicava o
    # valor (0\n0). Usar grep || true + fallback explícito.
    err_count=$(grep -c "ERROR" "$OVERNIGHT_LOG" 2>/dev/null || true)
    err_count=${err_count:-0}
    if [ "$err_count" -gt "$ERROR_COUNT_THRESHOLD" ]; then
        violations+=("overnight log de hoje tem $err_count errors (threshold $ERROR_COUNT_THRESHOLD)")
    fi
fi

if [ "${#violations[@]}" -gt 0 ]; then
    echo "VIOLATIONS:"
    printf '  %s\n' "${violations[@]}"
    if [ -n "$PING_URL" ]; then
        curl -fsS -m 10 --retry 3 \
            --data "Coverage health violations: ${violations[*]}" \
            "$PING_URL/fail" || true
    fi
    exit 1
fi

echo "Coverage OK (no drops >${DROP_PP_THRESHOLD}pp; overnight errors below ${ERROR_COUNT_THRESHOLD})"
if [ -n "$PING_URL" ]; then
    curl -fsS -m 10 --retry 3 "$PING_URL" || true
fi
exit 0
