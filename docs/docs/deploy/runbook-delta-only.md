---
sidebar_position: 5
---

# Runbook — Delta-only rollback

Procedimento de emergência para desligar o modo `delta-only` dos spiders se
houver regressão de freshness ou outra falha relacionada (PRD
backfill-efficiency, Story 4.4).

## Quando usar

Liga o telemóvel a vermelho e segue este runbook quando uma destas
condições se observar:

- O `/admin/crawler` indica spiders todos em modo `delta` mas o overnight
  log diz `togga/inserts_new=0` em runs consecutivos quando *devia* haver
  publicações novas (validar comparando com dgsi.pt).
- `recent_errors_24h` no admin tem erros recorrentes do tipo `cursor regressed`
  ou `delta lookback exceeded universe`.
- Após uma alteração ao `delta_mode_logic.py` ou `base_spider.py`, queremos
  confirmar que o problema é a feature flag e não outro código.

Não usar para:

- Performance lenta (mexe na concorrência ou `DOWNLOAD_DELAY` em vez disto).
- Disparar backfill TC específico (usa `POST /admin/crawler/tc-backfill`).

## Comandos exactos

Todos correm na VPS via `ssh togga` (utilizador com sudo).

### Desligar (rollback)

```bash
sudo /opt/togga/scripts/disable-delta-only.sh
```

O script é idempotente: editar `.env` em `/opt/togga/`, mudar
`DELTA_ONLY_ENABLED=0`, e reiniciar o container `api`. O `crawler`
container é one-shot (lançado pelo cron), portanto não precisa restart —
a próxima invocação lê a env do `.env` actualizado.

**Garantias:**

- `crawl_cursor.last_start` de cada spider é preservado.
- Próximo cron tick: spiders fazem backfill clássico (cursor = last_start
  sem lookback buffer).
- Admin UI (`/admin/crawler`) mostra banner vermelho no topo.

### Re-ligar

```bash
sudo /opt/togga/scripts/enable-delta-only.sh
```

Mesmo padrão. Spiders retomam delta-only no próximo cron tick. O cursor
não foi corrompido durante o rollback, portanto retomam exactamente onde
estavam.

## Verificação

### Via API

```bash
curl -s -H "Cookie: $ADMIN_COOKIE" https://togga.pt/admin/crawler-status \
  | jq .delta_only_enabled
# Esperado após disable: false
# Esperado após enable:  true
```

### Via UI

Abrir `https://togga.pt/admin/crawler`:

- **Desligado**: banner vermelho em destaque no topo a dizer "⚠️ Delta-only
  mode disabled".
- **Ligado**: nenhum banner.

### Via logs

No próximo overnight (ou run manual), procurar a linha do `base_spider`:

```
[mode: backfill] cursor_start=N last_start=N coverage=X% full_pass=bool delta_enabled=False
```

Se `delta_enabled=False`, o rollback está activo.

## Restaurar em caso de duvida

Se ficares com `delta_enabled=False` durante mais de uns runs, garantir
que isso não é o estado pretendido. Em caso de dúvida:

```bash
# Confirma estado actual no .env de prod
ssh togga 'grep "^DELTA_ONLY_ENABLED" /opt/togga/.env || echo "(não definido — default ligado)"'
```

Se a linha não existir ou for `=1`, está ligado. Se for `=0`, está
desligado e a UI deve mostrar o banner.

## Histórico

| Data | Razão do rollback | Acção | Notas |
|------|-------------------|-------|-------|
| —    | (nenhum ainda)    | —     | Story 4.4 entregue 2026-05-16; primeira vez que esta capacidade existe |
