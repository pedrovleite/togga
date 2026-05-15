#!/bin/bash
# Refresh da MV `mv_crawler_efficiency` (Story 3.1).
#
# `REFRESH MATERIALIZED VIEW CONCURRENTLY` permite queries em curso
# sem bloquear. Falha silenciosa se o postgres estiver indisponível —
# o cron volta a tentar daqui a 5min.

set -e

cd /opt/togga

docker compose -f docker-compose.prod.yml exec -T db \
    psql -U postgres -d togga -c \
    "REFRESH MATERIALIZED VIEW CONCURRENTLY public.mv_crawler_efficiency;" \
    > /dev/null
