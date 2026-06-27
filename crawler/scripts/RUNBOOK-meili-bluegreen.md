# Runbook — Mudar settings do índice Meilisearch (blue-green)

## ⚠️ O trap

Qualquer alteração a `INDEX_SETTINGS` em `index_meilisearch.py`
(`typoTolerance`, `synonyms`, `rankingRules`, `searchableAttributes`, ...)
faz o Meilisearch **reprocessar todos os documentos do índice live**. Em
produção (~98k acórdãos) isto causa **OOM / crash-loop**.

Aconteceu em **2026-05-29** ao tentar adicionar ~80 pares de synonyms
(AO45↔AO90, `excepção`↔`exceção`, ...): o `update_settings` disparou
reindex completo → OOM → crash loop. Settings foram revertidas.

`configure_index()` corre em **todas** as execuções do
`index_meilisearch.py` (incluindo o cron incremental diário). Por isso uma
mudança em `INDEX_SETTINGS` aplica-se sozinha ao índice live na próxima
corrida do cron — a menos que seja feita pelo caminho seguro abaixo.

## A guarda no código

Desde o #206, `configure_index()` só (re)aplica settings quando:
- o índice é **criado de novo**, ou
- a corrida é `--full` (`force_settings=True`).

Corridas incrementais sobre um índice já populado **saltam**
`update_settings`. Logo, mesmo que o cron escape, não dispara o reindex.

## Procedimento seguro (blue-green)

Aplicar mudanças de settings **só** via blue-green. O `meili_bluegreen.py`
importa `INDEX_SETTINGS` e popula um índice `acordaos_v2` limpo, depois faz
swap atómico do alias — **0 downtime** de pesquisa.

Pré-requisitos: ambiente de produção carregado (`DATABASE_URL`,
`MEILISEARCH_URL`, `MEILI_MASTER_KEY` a apontar para o Meili de produção).

A partir de `crawler/`:

```bash
# 1. Pausar o cron daily-update (operador — fora do script),
#    para o index_meilisearch incremental não correr a meio.

# 2. Blue-green: cria acordaos_v2 com os settings atuais + swap atómico.
python -m scripts.meili_bluegreen

# 3. Resync: apanha rows criados/atualizados durante o reindex.
python -m scripts.meili_resync

# 4. Re-arrancar o cron daily-update (operador).
```

## Notas

- `--full` no `index_meilisearch.py` também é seguro (apaga o índice e
  recria do zero — `update_settings` corre num índice vazio, sem reprocessar
  docs). Mas tem downtime de pesquisa durante o reindex, ao contrário do
  blue-green. Preferir blue-green em produção.
- No ranking, `descritores` já vem antes de `sumario` nos
  `searchableAttributes` — a "prioridade" de descritores também existe no
  lado da relevância, não só na UI.
