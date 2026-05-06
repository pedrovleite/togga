#!/bin/bash
# Wraps an arbitrary command with healthchecks.io pings (start + exit code).
# Read HC_PING_URL from the environment (set in the cron file header).
# If HC_PING_URL is empty, runs the command transparently with no pings.
#
# Usage: cron-ping.sh <command> [args...]
set -u

HC_URL="${HC_PING_URL:-}"

[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/start" || true

"$@"
RC=$?

[ -n "$HC_URL" ] && curl -fsS -m 10 --retry 3 -o /dev/null "$HC_URL/$RC" || true

exit $RC
