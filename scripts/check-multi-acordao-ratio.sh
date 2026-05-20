#!/bin/bash
# Healthcheck: ratio rows/unique_proc por (tribunal, source).
# Alerta via healthchecks.io se ratio < threshold expected.
#
# Threshold por (tribunal, source):
# - TC tc_official: 1.10 (post FR-F1 expectation, esperado ~1.15-1.20)
# - Outros: 1.0 (any positive — colapso original era 1.000 exato)
#
# Run via cron `togga-multi-acordao-ratio-check` cada hora.
# Story 7.3 do PRD multi-acórdão.

set -euo pipefail

REPO=/opt/togga
COMPOSE="docker compose -f $REPO/docker-compose.prod.yml"
PING_URL="${MULTI_ACORDAO_HC_URL:-}"

cd "$REPO"

# Refresh MV antes da check (custo ~ms)
$COMPOSE exec -T db psql -U postgres -d togga -c \
    "REFRESH MATERIALIZED VIEW CONCURRENTLY mv_rows_per_unique_proc" \
    > /dev/null 2>&1 || true

# Get ratios as TSV: tribunal\tsource\tratio
ratios=$($COMPOSE exec -T db psql -U postgres -d togga -tA -F$'\t' -c \
    "SELECT tribunal, source, ratio FROM mv_rows_per_unique_proc ORDER BY tribunal, source")

violations=()
while IFS=$'\t' read -r tribunal source ratio; do
    # Skip empty lines
    [ -z "$tribunal" ] && continue

    # Threshold lookup
    if [ "$tribunal" = "TC" ] && [ "$source" = "tc_official" ]; then
        threshold="1.10"
    else
        threshold="1.0"
    fi

    # Compare ratio < threshold via awk (float compare)
    if awk "BEGIN { exit !($ratio < $threshold) }"; then
        violations+=("$tribunal/$source ratio=$ratio < $threshold")
    fi
done <<< "$ratios"

if [ "${#violations[@]}" -gt 0 ]; then
    echo "VIOLATIONS:"
    printf '  %s\n' "${violations[@]}"
    if [ -n "$PING_URL" ]; then
        curl -fsS -m 10 --retry 3 \
            --data "Multi-acórdão ratio violations: ${violations[*]}" \
            "$PING_URL/fail" || true
    fi
    exit 1
fi

echo "All tribunals OK (ratio >= threshold)"
if [ -n "$PING_URL" ]; then
    curl -fsS -m 10 --retry 3 "$PING_URL" || true
fi
exit 0
