#!/bin/bash
# Togga deploy — pull main, apply migrations, rebuild app images,
# restart proxy, smoke-test.
#
# Idempotent and safe to re-run. Designed to be invoked from /opt/togga
# on the production VPS:
#
#     ./scripts/deploy.sh
#
# Migrations are applied in lexical order from db/migrations/. They
# must be idempotent (CREATE IF NOT EXISTS / ADD COLUMN IF NOT EXISTS /
# ON CONFLICT DO NOTHING) — no migration tracking table for now.

set -euo pipefail

REPO=/opt/togga
COMPOSE="docker compose -f $REPO/docker-compose.prod.yml"

cd "$REPO"

log() { printf '\n=== %s ===\n' "$*"; }

log "git fetch & pull"
git fetch origin main
HEAD_BEFORE=$(git rev-parse HEAD)
HEAD_REMOTE=$(git rev-parse origin/main)
if [ "$HEAD_BEFORE" = "$HEAD_REMOTE" ]; then
    echo "Already up to date at $HEAD_BEFORE."
    PULLED=0
else
    # Stash any local edits (permission-bit drift on cron scripts is common
    # in this repo). pop after pull; conflicts surface immediately.
    # `git stash push` defaults to tracked files only — that is exactly
    # what we want here; untracked stuff like nginx/certs/ stays in place.
    STASH_OUT=$(git stash push -m "deploy.sh auto-stash $(date -u +%FT%TZ)" || true)
    git pull --ff-only origin main
    if [[ "$STASH_OUT" != *"No local changes"* ]]; then
        git stash pop || {
            echo "Stash pop conflict — leaving stash for manual resolution." >&2
            echo "Run: git stash list && git stash show -p stash@{0}" >&2
            exit 1
        }
    fi
    PULLED=1
    echo "Pulled: $HEAD_BEFORE → $(git rev-parse HEAD)"
fi

log "applying migrations (idempotent)"
# `lock_timeout=60s`: se uma migration espera um lock por mais de 60s
# (típico quando há spiders em `idle in transaction`), aborta com erro.
# Operador relança o deploy depois de parar concorrência. Sem isto, o
# deploy ficava pendurado sem timeout (2026-05-16 incident).
#
# Capturamos a saída do psql para um ficheiro temporário em vez de fazer
# `psql | grep`, porque o pipe escondia o exit code do psql sob o do grep
# (e o `|| true` que filtrava o "grep: 0 matches" também apanhava erros
# reais do psql). Agora qualquer migration que falhe aborta o deploy.
TMP_MIG_OUT=$(mktemp)
trap 'rm -f "$TMP_MIG_OUT"' EXIT
for migration in db/migrations/*.sql; do
    [ -f "$migration" ] || continue
    name=$(basename "$migration")
    # Suffix `.notxn.sql` → migrations que não podem correr dentro de
    # transaction (e.g. CREATE INDEX CONCURRENTLY). Aplicar via
    # `psql -1=NO` (modo "no auto-commit transaction"), com
    # `lock_timeout` injectado pelo próprio SQL.
    if [[ "$name" == *.notxn.sql ]]; then
        echo "→ $name (no-txn mode)"
        if ! cat "$migration" \
                | $COMPOSE exec -T db psql -U postgres -d togga \
                  -v ON_ERROR_STOP=1 > "$TMP_MIG_OUT" 2>&1; then
            echo "ERROR: migration $name failed:" >&2
            cat "$TMP_MIG_OUT" >&2
            exit 1
        fi
    else
        echo "→ $name"
        if ! { echo "SET lock_timeout = '60s';"; cat "$migration"; } \
                | $COMPOSE exec -T db psql -U postgres -d togga \
                  -v ON_ERROR_STOP=1 > "$TMP_MIG_OUT" 2>&1; then
            echo "ERROR: migration $name failed:" >&2
            cat "$TMP_MIG_OUT" >&2
            exit 1
        fi
    fi
    # Filtra mensagens verbose de DDL idempotente (CREATE, ALTER, ...).
    # `|| true` aqui é seguro porque o psql já saiu OK.
    grep -vE '^(CREATE|INSERT|ALTER|UPDATE|DROP) ' "$TMP_MIG_OUT" || true
done

# Rebuild SEMPRE, não só quando este run fez pull (incidente 2026-07-03):
# um deploy que falha após o pull (e.g. migration com lock timeout) deixa
# o código novo no disco; o re-run vê "Already up to date" → PULLED=0 e
# saltava o rebuild — smoke test verde com imagens velhas a servir.
# Com layer cache do Docker, um rebuild sem alterações custa segundos.
#
# chmod defensive: scripts/*.sh perdem execute bit ocasionalmente em git
# (observado 2026-05-22 daily-update.sh + 2026-05-24 backup.sh,
# cron-ping.sh, init-production.sh). chmod +x aqui evita regressão
# silenciosa cron-by-cron.
log "ensuring scripts/*.sh have execute bit"
chmod +x scripts/*.sh 2>/dev/null || true

log "rebuilding crawler image (used by cron 22h)"
$COMPOSE --profile crawl build crawler

log "rebuilding + upping api & frontend"
$COMPOSE up -d --build api frontend

# FR-D1 (PRD daily-update-overhaul): sync + restart cron quando os
# ficheiros instalados em /etc/cron.d/ diferem do repo. Cron daemon
# Vixie/ISC não auto-recarrega cron.d changes — comprovado 2026-05-21
# com daily-update + coverage health-check + tc-stubs-retry todos a não
# disparar. Comparação por conteúdo (cmp) em vez de git diff do pull,
# pelo mesmo motivo do rebuild: um re-run pós-falha tem PULLED=0 mas
# pode ter cron.d por sincronizar.
CRON_CHANGED=0
for f in scripts/cron.d/*; do
    [ -f "$f" ] || continue
    name=$(basename "$f")
    if ! cmp -s "$f" "/etc/cron.d/$name"; then
        cp "$f" "/etc/cron.d/$name"
        chmod 644 "/etc/cron.d/$name"
        echo "  /etc/cron.d/$name updated"
        CRON_CHANGED=1
    fi
done
if [ "$CRON_CHANGED" -eq 1 ]; then
    log "cron.d changes detected — restart cron"
    systemctl restart cron
    echo "  cron daemon restarted"
fi

log "restarting nginx"
# With the dynamic resolver in nginx.conf this is mostly a no-op, but
# ensures any nginx.conf change in the pull lands and reloads the SSL
# session cache. ~3s of downtime.
$COMPOSE restart nginx

log "waiting for healthchecks"
for service in db meilisearch redis api; do
    printf '  %s ... ' "$service"
    until [ "$($COMPOSE ps --format '{{.Service}} {{.Health}}' | awk -v s="$service" '$1==s {print $2}')" = "healthy" ]; do
        sleep 2
    done
    echo "healthy"
done

log "smoke test"
HTTP_CODE=$(curl -sk -o /dev/null -w '%{http_code}' --resolve togga.pt:443:127.0.0.1 https://togga.pt/)
if [ "$HTTP_CODE" = "200" ]; then
    echo "https://togga.pt → HTTP $HTTP_CODE ✅"
else
    echo "https://togga.pt → HTTP $HTTP_CODE ❌" >&2
    $COMPOSE logs nginx --tail 20 >&2
    exit 1
fi

log "final state"
$COMPOSE ps
echo
echo "Deploy OK. Watermark / counts:"
$COMPOSE exec -T db psql -U postgres -d togga -c \
    "SELECT 'meili_index_state' AS what, last_indexed_at::text AS value FROM meili_index_state UNION ALL SELECT 'acordaos_total', COUNT(*)::text FROM acordaos;"
