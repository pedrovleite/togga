#!/bin/bash
# Story 3.3 do PRD backfill-efficiency.
#
# Calcula `rate_24h` (acórdãos criados últimas 24h) vs `rate_7d_median`
# (mediana de diários nos 7 dias anteriores). Se rate_24h < 50% da
# mediana E mediana > 1000, faz ping `/fail` em healthchecks.io para
# alertar o operador. Caso contrário ping `/success`.
#
# Threshold configurável via env `RATE_DROP_THRESHOLD` (default 0.5).
# `RATE_DROP_MIN_MEDIAN` (default 1000) evita alertas spurious quando
# o sistema está em modo lento legítimo.
#
# Healthchecks URL: `HC_PING_RATE_DROP_URL` (env). Sem essa env, o script
# apenas loga e não pinga — útil para dry-run.
#
# Idempotente. Corre cada hora via cron.

set -e

# Carregar /opt/togga/.env se existir (cron não passa env do shell user).
# `set -a` exporta automaticamente as variáveis declaradas. Apenas
# variáveis simples `KEY=value` — sem expressões complexas, sem source
# de scripts externos.
ENV_FILE="/opt/togga/.env"
if [ -f "$ENV_FILE" ]; then
    set -a
    # shellcheck source=/dev/null
    . "$ENV_FILE"
    set +a
fi

THRESHOLD="${RATE_DROP_THRESHOLD:-0.5}"
MIN_MEDIAN="${RATE_DROP_MIN_MEDIAN:-1000}"
HC_URL="${HC_PING_RATE_DROP_URL:-}"

cd /opt/togga

# Calcula as duas métricas via SQL. JSON output simples para parsear.
RESULT=$(docker compose -f docker-compose.prod.yml exec -T db \
    psql -U postgres -d togga -t -A -F'|' -c "
WITH daily AS (
    SELECT DATE_TRUNC('day', criado_em AT TIME ZONE 'UTC')::DATE AS day,
           COUNT(*) AS n
    FROM acordaos
    WHERE removed_at IS NULL
      AND criado_em >= NOW() - INTERVAL '8 days'
    GROUP BY 1
)
SELECT
    COALESCE((SELECT n FROM daily WHERE day = (NOW() AT TIME ZONE 'UTC')::DATE - 0), 0) AS rate_24h,
    COALESCE((
        SELECT percentile_disc(0.5) WITHIN GROUP (ORDER BY n)
        FROM daily
        WHERE day < (NOW() AT TIME ZONE 'UTC')::DATE
    )::int, 0) AS rate_7d_median;
")

# Output: "rate_24h|rate_7d_median"
RATE_24H=$(echo "$RESULT" | grep '|' | head -1 | cut -d'|' -f1 | tr -d '[:space:]')
RATE_MEDIAN=$(echo "$RESULT" | grep '|' | head -1 | cut -d'|' -f2 | tr -d '[:space:]')

# Defaults se parse falhar
RATE_24H="${RATE_24H:-0}"
RATE_MEDIAN="${RATE_MEDIAN:-0}"

# Compara via python3 para suportar floats no threshold.
STATUS=$(python3 -c "
r24 = int('$RATE_24H')
med = int('$RATE_MEDIAN')
th = float('$THRESHOLD')
mm = int('$MIN_MEDIAN')
if med < mm:
    print('ok_low_baseline')
elif r24 < med * th:
    print('drop')
else:
    print('ok')
")

PCT=$(python3 -c "
r24 = int('$RATE_24H')
med = int('$RATE_MEDIAN')
if med == 0: print('n/a')
else: print(f'{r24/med*100:.0f}%')
")

echo "$(date +'%Y-%m-%d %H:%M:%S') rate_24h=$RATE_24H median_7d=$RATE_MEDIAN pct=$PCT status=$STATUS"

if [ -z "$HC_URL" ]; then
    echo "(no HC_PING_RATE_DROP_URL set — skipping ping)"
    exit 0
fi

case "$STATUS" in
    drop)
        # Fail ping com body explicativo. Healthchecks regista último
        # fail e envia notificação configurada (email/Slack/Pulse).
        BODY="Rate drop detected: 24h=$RATE_24H vs median 7d=$RATE_MEDIAN ($PCT). Threshold=$THRESHOLD."
        curl -fsS --retry 3 --max-time 10 \
            --data-raw "$BODY" \
            "$HC_URL/fail" > /dev/null
        echo "→ pinged /fail"
        ;;
    ok|ok_low_baseline)
        curl -fsS --retry 3 --max-time 10 "$HC_URL" > /dev/null
        echo "→ pinged /success"
        ;;
esac
