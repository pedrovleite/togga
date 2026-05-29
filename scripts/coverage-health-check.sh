#!/bin/bash
# Healthcheck operacional: detecta crawler silenciado, full_pass stale e
# burst de erros no overnight log. Alerta via healthchecks.io.
#
# Substitui a v1 (coverage-drop vs 24h-snapshot) que tinha 2 bugs
# load-bearing descobertos 2026-05-29:
#   1. tribunal_source_universe.universe_size é floored a GREATEST(old,
#      COUNT(*)), logo coverage NUNCA cai → drop-detector morto.
#   2. OVERNIGHT_LOG procurava /var/log/togga/overnight-${TODAY}.log
#      que deixou de existir em 14-05 (logs rolaram para
#      /var/log/togga-overnight.log único) → check de erros morto.
#
# A v2 abandona coverage-based detection (frágil em tribunais multi-source
# como TC) e usa STAGNATION:
#   A. stale full_pass: tribunal sem `last_completed_full_pass_at`
#      actualizado há > STALE_FULL_PASS_DAYS dias
#   B. throughput drop: tribunal com >0 inserts/updates nos dias 8-30
#      mas 0 nos últimos 7 dias (era POR ISTO que o digest broken passou
#      8 dias sem detecção — daily-update sem inserts não disparava nada)
#   C. overnight errors do dia: filtra rolling log pelo prefixo de data
#      do dia + grep ERROR
#
# Run via cron `togga-coverage-health-check` cada hora.

set -euo pipefail

REPO=/opt/togga
COMPOSE="docker compose -f $REPO/docker-compose.prod.yml"
PING_URL="${COVERAGE_HC_URL:-}"
STALE_FULL_PASS_DAYS="${STALE_FULL_PASS_DAYS:-7}"
ERROR_COUNT_THRESHOLD="${ERROR_COUNT_THRESHOLD:-100}"
OVERNIGHT_LOG_PATH="${OVERNIGHT_LOG_PATH:-/var/log/togga-overnight.log}"

cd "$REPO"

# Universe floor INSERT/UPDATE: mantém-se. Não é input do healthcheck
# (v2 ignora-o), mas o admin dashboard depende disto para evitar
# coverage > 100% (visto 2026-05-21 e 2026-05-25). Idempotente sub-second.
$COMPOSE exec -T db psql -U postgres -d togga -c "
INSERT INTO tribunal_source_universe (tribunal, source, universe_size, updated_at)
SELECT tribunal, source, COUNT(*), NOW()
FROM acordaos WHERE removed_at IS NULL
GROUP BY tribunal, source
ON CONFLICT (tribunal, source) DO UPDATE
SET universe_size = GREATEST(tribunal_source_universe.universe_size, EXCLUDED.universe_size),
    updated_at = NOW();
" > /dev/null 2>&1 || true

violations=()

# A. Stale full_pass
stale=$($COMPOSE exec -T db psql -U postgres -d togga -tA -F$'\t' -c "
SELECT tribunal,
       ROUND(EXTRACT(EPOCH FROM (NOW() - last_completed_full_pass_at)) / 86400)::INT AS days_stale
FROM crawl_cursor
WHERE last_completed_full_pass_at IS NOT NULL
  AND last_completed_full_pass_at < NOW() - INTERVAL '${STALE_FULL_PASS_DAYS} days'
ORDER BY last_completed_full_pass_at
")
while IFS=$'\t' read -r tribunal days_stale; do
    [ -z "$tribunal" ] && continue
    violations+=("tribunal $tribunal sem full_pass há ${days_stale}d (threshold ${STALE_FULL_PASS_DAYS}d)")
done <<< "$stale"

# B. Throughput drop: tribunal com actividade nos dias 8-30 mas 0 nos
# últimos 7d. Não usa threshold percentual — só apanha o cenário binário
# "parou completamente", que é o que interessa para alerta.
silent=$($COMPOSE exec -T db psql -U postgres -d togga -tA -F$'\t' -c "
WITH recent AS (
  SELECT tribunal, SUM(inserts_new + updates_changed) AS sum_recent
  FROM crawl_run_stats
  WHERE started_at > NOW() - INTERVAL '7 days'
  GROUP BY tribunal
),
prior AS (
  SELECT tribunal, SUM(inserts_new + updates_changed) AS sum_prior
  FROM crawl_run_stats
  WHERE started_at > NOW() - INTERVAL '30 days'
    AND started_at <= NOW() - INTERVAL '7 days'
  GROUP BY tribunal
)
SELECT p.tribunal, p.sum_prior
FROM prior p
LEFT JOIN recent r USING (tribunal)
WHERE p.sum_prior > 0
  AND COALESCE(r.sum_recent, 0) = 0
ORDER BY p.tribunal
")
while IFS=$'\t' read -r tribunal sum_prior; do
    [ -z "$tribunal" ] && continue
    violations+=("tribunal $tribunal silencioso: 0 inserts/updates últimos 7d (vs $sum_prior nos 23d anteriores)")
done <<< "$silent"

# C. Overnight errors do dia. Rolling log com mistura de bash stamps +
# Python timestamps (`YYYY-MM-DD HH:MM:SS [logger] ERROR: ...`). Filtra
# pelo prefixo Python (pretty-printed pelo logging) que é o único que
# usa ISO date prefix.
TODAY=$(date -u +%Y-%m-%d)
if [ -f "$OVERNIGHT_LOG_PATH" ]; then
    # Não usar pipefail trap: `grep "$TODAY"` com 0 matches retorna 1
    # mesmo válido (= "log do dia ainda vazio"). Fallback explícito para 0.
    err_count=$(grep "^$TODAY" "$OVERNIGHT_LOG_PATH" 2>/dev/null | grep -c "ERROR" || true)
    err_count=${err_count:-0}
    if [ "$err_count" -gt "$ERROR_COUNT_THRESHOLD" ]; then
        violations+=("overnight log de $TODAY tem $err_count errors (threshold $ERROR_COUNT_THRESHOLD)")
    fi
else
    violations+=("OVERNIGHT_LOG_PATH não encontrado: $OVERNIGHT_LOG_PATH")
fi

if [ "${#violations[@]}" -gt 0 ]; then
    echo "VIOLATIONS:"
    printf '  %s\n' "${violations[@]}"
    if [ -n "$PING_URL" ]; then
        curl -fsS -m 10 --retry 3 \
            --data "Health violations: ${violations[*]}" \
            "$PING_URL/fail" || true
    fi
    exit 1
fi

echo "Health OK (no stale >$STALE_FULL_PASS_DAYS d, no silent tribunals 7d, overnight errors <$ERROR_COUNT_THRESHOLD)"
if [ -n "$PING_URL" ]; then
    curl -fsS -m 10 --retry 3 "$PING_URL" || true
fi
exit 0
