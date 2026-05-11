# Epic 12: Robustez do overnight crawl

> A primeira noite com cursor + paralelismo (Epic 11) deu +9 397 novos —
> 13× mais que a noite anterior. Mas 3 issues comportamentais ficaram
> evidentes nos logs: um spider hung sem progresso, falha em marcar
> "índice esgotado" quando termina por fim natural da paginação, e
> tribunais a ficar de fora da janela 22h-06h por falta de slot.

**Data:** 2026-05-11
**Origem:** Análise do `/var/log/togga/overnight-2026-05-10.log` na manhã seguinte.
**Pré-requisitos:** Epic 11 deployed (cursor, paralelismo, autothrottle).

---

## Contexto

Resultados da noite 10→11:

| Tribunal | Δ noite | Cursor final | Status |
|---|---|---|---|
| TC | +3 801 | 6 107 = index | Esgotou ✓ |
| TRL | +3 799 | 60 227 = index | Esgotou ✓ |
| STJ | +1 160 | 72 617 > 71 080 | Esgotou ✓ |
| STA | +633 | 86 054 < 89 657 | Em progresso |
| TCON | 0 | 1 235 = index | Já estava completo |
| **TRP** | **0** | **3 862** | **Hung após 4 min** ⚠️ |
| TRC, TRG, TRE, TCAS, TCAN | 0 | 1 | Sem slot ⚠️ |

3 problemas operacionais a tratar.

---

## Goal

> Eliminar **três modos de falha silenciosa** do overnight, sem aumentar
> a carga ao DGSI: hang sem watchdog, "índice esgotado" não detectado, e
> tribunais perpetuamente sem slot.

---

## Mapa de Stories

```
Story 12.1: Investigar e mitigar o hang do TRP   (root cause first)
Story 12.2: Marcar full_pass na ausência de "next page link"
Story 12.3: Rotação justa de tribunais entre noites
```

### Dependências

```
12.1  ───▶ informa decisões de 12.4 (watchdog) se for caminho
12.2  paralela (bug independente, fix de poucos minutos)
12.3  paralela (mudança de ordem no overnight-crawl.sh)
```

---

## Story 12.1: Investigar e mitigar o hang do TRP

**As a** operador, **I want** que um spider preso (sem progresso de cursor
por mais de N minutos) seja detectado e abortado, **so that** não
desperdiço slot da janela noturna a esperar por um spider morto.

**Sintoma observado** (overnight 2026-05-10):
- TRP arranca 03:24:48, avança até `last_start=3862` em 03:28:02 (4 min).
- Depois **fica parado**: o cursor não avança entre 03:28:02 e 06:00:09 (2h32m).
- `item_scraped_count=39`, `finish_reason=closespider_timeout`.

**Acceptance Criteria:**

- [ ] **Investigação primeiro** — ler `docker logs togga-overnight-trp-*` (raw, não filtrado) para identificar a causa: 503/429 do DGSI? Erro de TCP? Loop em retry? Erro silencioso no pipeline?
- [ ] Documentar a causa raiz neste épico (secção "Anexo A").
- [ ] **Watchdog** no overnight-crawl.sh: para cada spider em execução, se `crawl_cursor.updated_at` não avança em N minutos (default 10), enviar SIGTERM ao container. Implementação simples: loop paralelo que polls a DB e mata containers staled.
- [ ] Log claro do watchdog: `"$tribunal: cursor stalled at $start for ${minutes}min — killing"`.
- [ ] Se a causa raiz exigir mais (e.g., bug em Scrapy/middleware), criar story separada.

**Complexity:** M
**Dependencies:** —
**Refs:** Epic 11 Story 11.5 (paralelismo); `overnight-crawl.sh:run_spider`.

---

## Story 12.2: Marcar full_pass na ausência de "next page link"

**As a** operador, **I want** que o cursor reset para 1 imediatamente
quando o spider chega ao fim natural do índice DGSI (sem mais páginas
"Next"), **so that** a próxima noite não desperdiça uma run no-op em
`Start=N` fora do índice.

**Sintoma observado:**
- TC, TCON, TRL atingiram o tamanho do índice e terminaram com `finish_reason=finished`.
- Mas `crawl_cursor.last_completed_full_pass_at` ficou em NULL.
- Causa: `base_spider.parse_index` só faz `_reached_end_of_index=True` quando uma página devolve **0 links acordão**. Não trata o caso de "página com links mas sem link 'Next'".

**Acceptance Criteria:**

- [ ] `parse_index` em `base_spider.py`: após processar uma página com links, se a procura por `next_start` não encontrar valor maior que o `current_start`, marcar `_reached_end_of_index = True` (mesmo comportamento que página vazia).
- [ ] `closed()` então faz reset para 1 e regista `last_completed_full_pass_at`.
- [ ] Validar com a próxima run de STJ/TC/TCON/TRL — todos devem ter `full_pass` preenchido na próxima manhã.
- [ ] **Edge case**: assegurar que não dispara `_reached_end_of_index` quando há `next_start` mas é igual a `current_start` (proteção contra paginação degenerada — não devia acontecer mas vale guardar).

**Complexity:** S
**Dependencies:** —
**Refs:** Epic 11 Story 11.1; `base_spider.parse_index`.

---

## Story 12.3: Rotação justa de tribunais entre noites

**As a** product owner, **I want** que TRC, TRG, TRE, TCAS, TCAN não
fiquem perpetuamente sem slot porque STJ + STA absorvem a janela
inteira, **so that** todos os tribunais avançam ao longo da semana.

**Sintoma observado:**
- 5 spiders skipped na noite 10→11 com "no time left in window".
- A lista `SPIDERS=(stj sta tc tcon trl trp trc trg tre tcas tcan)` é
  fixa e sempre processada na mesma ordem.
- STJ + STA chegam primeiro, monopolizam slots durante horas, os de
  trás ficam para outra noite.

**Acceptance Criteria:**

- [ ] `overnight-crawl.sh` lê a ordem dos spiders da DB,
  priorizando os que **mais demorou** desde o último `last_run_finished_at`
  (round-robin natural). Spiders com `full_pass` recente vão para o fim.
- [ ] Spiders **ainda em backfill** (sem full_pass) ficam à frente — para
  acelerar a primeira passagem completa.
- [ ] Ordem sugerida: priority = `(full_pass IS NULL) DESC, last_run_finished_at ASC NULLS FIRST`
  → tribunais ainda em backfill primeiro, depois por staleness.
- [ ] Validar com 2 noites consecutivas — TRC/TRG/etc devem aparecer numa delas.

**Complexity:** S
**Dependencies:** —
**Refs:** Epic 11 Story 11.5.

---

## Definition of Done (Epic-level)

- [ ] Nenhum spider hung sem watchdog por mais de 10 min.
- [ ] Todos os spiders que esgotam o índice marcam `last_completed_full_pass_at`.
- [ ] Em 7 dias consecutivos, todos os 11 tribunais correm pelo menos 1 vez.

---

## Anexo A: Investigação do hang TRP

**Diagnóstico (2026-05-11):** flap de rede/DGSI, **não bug do TRP**.

### Evidência dos stats finais

```
'downloader/exception_type_count/scrapy.exceptions.DownloadTimeoutError': 302
'retry/count': 302
'retry/reason_count/scrapy.exceptions.DownloadTimeoutError': 302
'downloader/request_count': 382
'downloader/response_count': 80        # apenas 80 respostas para 382 pedidos
'response_received_count': 80
'scheduler/enqueued': 4304             # 4304 enfileirados, só 381 dequeued
'item_scraped_count': 39
'finish_reason': 'closespider_timeout'
```

### Cronologia

- 03:24:48 spider arranca
- 03:25:09–03:28:02 cursor avança 397 → 3 862 em 8 saltos (normal)
- 03:28:02 último `parse_index INFO` — "Found 100 acordao links"
- 03:28:50 logstats: 80 pages crawled, 39 items scraped
- **03:28:50 → 06:00:00**: logstats reportam **0 pages/min, 0 items/min** durante 2h32m
- 06:00:02 SIGTERM por `closespider_timeout`

### Causa

302 `DownloadTimeoutError` consecutivos a partir de ~03:29. Como Scrapy
**não loga timeouts a INFO** (só DEBUG), o log parece silencioso, mas o
RETRY middleware está a refazer pedidos que falham todos. AutoThrottle
detecta o stress e dilata `DOWNLOAD_DELAY` para o máximo, estagnando
completamente. Twisted reactor continua vivo (logstats firing every
60s) mas zero throughput útil.

**Importante:** o spider TRL/STA paralelo também parou exactamente na
mesma altura (logstats interleaved mostram contadores congelados em
4713 pages a partir das 03:29:00). Isto confirma que o DGSI parou de
responder ao nosso IP, não algo específico do TRP.

### Hipóteses originais

- ❌ DGSI 503/429 + AutoThrottle maxxed — parcialmente: foram timeouts, não 503/429
- ❌ TCP hang num acordão específico — não, são 302 timeouts em pedidos diferentes
- ❌ Pipeline lock contention — pipeline saudável (escreveu 39 items quando havia respostas)
- ❌ Twisted reactor deadlock — reactor a tickar (logstats firing)
- ✓ **DGSI parou de responder a este IP durante ~2h32m**

### Decisão

Não é razoável tentar diagnosticar/resolver flaps do lado DGSI (fora do
nosso controlo). A mitigação correta é o **watchdog**: detectar
estagnação em N min via `crawl_cursor.updated_at` e SIGTERM o
container, libertando o slot para outro tribunal.
