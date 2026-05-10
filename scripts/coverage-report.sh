#!/bin/bash
# Coverage report — quantos acórdãos temos vs onde está o cursor.
# Útil para acompanhar o backfill do Epic 11 e decidir quando passar
# do tribunal corrente para o próximo.
#
# Ordem de prioridade (Story 11.6):
#   STJ → TRL → TRP → TRC → TRG → TRE → STA → TCAS → TCAN → TC → TCON
#
# Uso:
#   ./scripts/coverage-report.sh
set -e

cd /opt/togga 2>/dev/null || cd "$(dirname "$0")/.."

docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -F $'\t' -A -c "
SELECT
    c.tribunal AS \"Tribunal\",
    COALESCE(s.db_count, 0) AS \"DB\",
    c.last_start AS \"Cursor\",
    CASE
        WHEN c.last_completed_full_pass_at IS NOT NULL
        THEN to_char(c.last_completed_full_pass_at, 'YYYY-MM-DD')
        ELSE '—'
    END AS \"Full pass\",
    CASE
        WHEN c.last_run_finished_at IS NOT NULL
        THEN to_char(c.last_run_finished_at, 'YYYY-MM-DD HH24:MI')
        ELSE '—'
    END AS \"Last run\"
FROM crawl_cursor c
LEFT JOIN (
    SELECT tribunal, COUNT(*) AS db_count
    FROM acordaos
    WHERE removed_at IS NULL
    GROUP BY tribunal
) s ON s.tribunal = c.tribunal
ORDER BY
    CASE c.tribunal
        WHEN 'STJ' THEN 1 WHEN 'TRL' THEN 2 WHEN 'TRP' THEN 3
        WHEN 'TRC' THEN 4 WHEN 'TRG' THEN 5 WHEN 'TRE' THEN 6
        WHEN 'STA' THEN 7 WHEN 'TCAS' THEN 8 WHEN 'TCAN' THEN 9
        WHEN 'TC' THEN 10 WHEN 'TCON' THEN 11
        ELSE 99
    END;
" | column -t -s $'\t'

echo
echo "Total na DB:"
docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d togga -t -A -c \
    "SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL;"

echo
echo "Para correr só um tribunal até esgotar:"
echo "  docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler \\"
echo "    scrapy crawl <tribunal>"
echo "Ele retoma do crawl_cursor e auto-pára quando o índice esgota."
