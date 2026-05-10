# Epic 11: Cobertura DGSI — De 5% para 50%+

> Aumentar a cobertura da base Togga de ~3-5% (28k acórdãos) para 50%+ do
> universo DGSI em prazo razoável (semanas/meses, não anos), sem ser
> abusivo com o servidor governamental e sem riscos de compliance.

**Data:** 2026-05-10
**Origem:** Party-mode session 2026-05-10 (Winston/Gage/John/Quinn)
**Estado pós-MVP:** Epic 1-10 entregue; Togga em beta privado com 8 testers.

---

## Contexto

A auditoria do índice DGSI (`crawler/scripts/audit_dgsi_index.py`) revelou
que o universo é muito maior do que assumido durante o MVP:

| Tribunal | Estimativa do índice DGSI |
|---|---|
| STJ | ~73 000 |
| STA | >74 000 (em curso) |
| Outros 9 | TBD pela auditoria |
| **Total estimado** | **500 000 – 1 000 000** |
| **Atual em DB** | **28 411** |
| **Cobertura** | **~3-5%** |

O crescimento por noite caiu de +8 245 (6 mai) para +714 (10 mai). **Não é
exaustão do universo** — é um bug semântico no crawler: cada noite o spider
arranca em `Start=1` e o `CLOSESPIDER_TIMEOUT=43min` mata-o antes de chegar
ao final, portanto re-explora as mesmas primeiras páginas todas as noites
e descobre cada vez menos acórdãos novos.

A esta cadência, 1M acórdãos demoraria ~2.5 anos.

---

## Goal

> Em **8 semanas**, atingir cobertura **≥50% do índice DGSI**, com:
> - Delta diário 100% apanhado (acórdãos novos do dia chegam à DB em ≤24h)
> - Backfill histórico priorizado (STJ + Tribunais da Relação primeiro)
> - Zero incidentes de rate-limit / ban DGSI
> - Processo de takedown documentado e funcional

---

## Mapa de Stories

```
Story 11.1: Persistir cursor de paginação por tribunal     (destranca tudo)
Story 11.2: Auditoria completa do índice DGSI               (em curso)
Story 11.3: Identificação responsável (UA + robots + janela)
Story 11.4: Spider "delta diário" — primeira página cada dia
Story 11.5: Paralelismo controlado (2-3 spiders simultâneos)
Story 11.6: Backfill histórico priorizado por tribunal
Story 11.7: Compliance — takedown process + privacidade
Story 11.8: Amostra de qualidade do gap (50 acórdãos)
```

### Dependências

```
11.1 ──┬──▶ 11.4 ──▶ 11.5 ──▶ 11.6
       │
       └──▶ 11.6

11.2 ──▶ 11.6 (informa priorização)
11.3 ──▶ 11.5 (mandatório antes de paralelizar)
11.8 ──▶ 11.6 (qualifica esforço de backfill)
11.7  paralelo (não bloqueia técnico)
```

---

## Story 11.1: Persistir cursor de paginação por tribunal

> **Esta é a fix número um. Sem isto, mais hardware ou mais paralelismo não resolvem o crescimento decrescente.**

**As a** operador do crawler, **I want** que cada spider retome a paginação onde a noite anterior parou, **so that** apanhamos progresso real em vez de re-explorar as mesmas primeiras páginas.

**Acceptance Criteria:**

- [ ] Migration `005_crawl_cursor.sql` cria tabela `crawl_cursor (tribunal VARCHAR(10) PK, last_start INT NOT NULL DEFAULT 1, last_run_started_at TIMESTAMP, last_run_finished_at TIMESTAMP, last_completed_full_pass_at TIMESTAMP)` populada com row por tribunal a `last_start = 1`.
- [ ] `base_spider.py` lê `last_start` no `start_requests` e usa como ponto de partida; persiste `last_start = max(last_start, start)` à medida que pagina.
- [ ] Quando o spider chega ao fim do índice (página vazia ou apenas duplicados, igual ao `audit_dgsi_index`), grava `last_completed_full_pass_at = NOW()` e **reseta `last_start = 1`** para a próxima run apanhar deltas.
- [ ] CLI override: `scrapy crawl stj -a start_from=12345` força um valor específico (útil para retomas manuais).
- [ ] Persistência ocorre por batch (a cada N páginas) e no `close_spider` para não perder progresso em interrupção.

**Complexity:** M
**Dependencies:** —
**Refs:** Party-mode session, `crawler/togga_crawler/spiders/base_spider.py:38-96`

---

## Story 11.2: Auditoria completa do índice DGSI

**As a** product owner, **I want** o número exato de acórdãos no índice DGSI por tribunal, **so that** posso priorizar o backfill com base em dados em vez de estimativas.

**Acceptance Criteria:**

- [x] Script `crawler/scripts/audit_dgsi_index.py` criado (PR #20, merged).
- [x] Read-only no DGSI e na DB; sem fetch dos acórdãos individuais.
- [ ] Audit corrida até ao fim (ETA ~5h) com tabela final em `_phoenix-output/audit-dgsi-2026-05-10.txt`.
- [ ] Resultado documentado no fim deste épico (secção "Anexo A").

**Complexity:** XS (script já existe)
**Dependencies:** —
**Refs:** PR #20

---

## Story 11.3: Identificação responsável (UA + robots + janela horária)

**As a** dono do togga.pt, **I want** que o crawler se identifique e respeite as boas práticas, **so that** se um admin do DGSI vir spike de tráfego sabe quem somos e tem por onde nos contactar antes de banir.

**Acceptance Criteria:**

- [ ] `crawler/togga_crawler/settings.py:USER_AGENT` é `togga-bot/1.0 (+https://togga.pt; contact@togga.pt)`.
- [ ] `ROBOTSTXT_OBEY = True` confirmado (o Scrapy já faz por default mas validar).
- [ ] `AUTOTHROTTLE_ENABLED = True` com `AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0` — ajuste em runtime baseado em latency do servidor.
- [ ] `RETRY_HTTP_CODES` inclui 429 e 503 com back-off; em sequência de 5+ 429s o spider auto-pausa 10 min.
- [ ] Janela horária respeitada: cron arranca às 22h PT, termina ≤06h PT (já é o caso, validar).
- [ ] `contact@togga.pt` configurado como alias funcional (DNS MX + caixa; mesmo que reencaminhe para email pessoal).

**Complexity:** S
**Dependencies:** —
**Refs:** Quinn, Gage party-mode

---

## Story 11.4: Spider "delta diário" — primeira página cada dia

**As a** advogada na Togga, **I want** que acórdãos publicados ontem já estejam na Togga hoje, **so that** posso confiar na frescura da pesquisa.

**Acceptance Criteria:**

- [ ] Novo spider mode `delta` (ou flag `-a mode=delta`) que faz fetch **apenas** das primeiras 3 páginas-índice de cada tribunal (~300 acórdãos mais recentes).
- [ ] Cron `delta-update.sh` corre **3× ao dia** (8h, 14h, 20h PT) para os 11 tribunais — leve, ~5 min por run.
- [ ] Não conflita com o overnight backfill (lock simples por ficheiro / DB).
- [ ] Métrica em `meili_index_state` (ou nova tabela) regista quantos novos por delta-run.

**Complexity:** M
**Dependencies:** 11.1 (cursor) — opcional, mas ajuda a saber onde está a fronteira temporal
**Refs:** John party-mode (utilizador tipo 1)

---

## Story 11.5: Paralelismo controlado (2-3 spiders simultâneos)

**As a** operador, **I want** correr 2-3 spiders em paralelo durante a janela noturna, **so that** o throughput global aumenta sem aumentar a carga ao DGSI por tribunal individual.

**Acceptance Criteria:**

- [ ] `scripts/overnight-crawl.sh` reescrito para correr até 3 spiders simultâneos com `wait` por slots (não inundar mais que 3 ao mesmo tempo).
- [ ] Cada spider mantém o seu `DOWNLOAD_DELAY=2.0` independente — soma global ≤ 1.5 req/s ao DGSI.
- [ ] Script monitoriza taxa de 429/503 globalmente; se >5% num spider qualquer, reduz paralelismo a 1 e alerta.
- [ ] Validado: 1 noite com 2 spiders simultâneos antes de subir a 3.
- [ ] Documentado em `DEPLOY.md` que paralelismo está em uso e como reduzir em emergência.

**Complexity:** M
**Dependencies:** 11.1, 11.3 (UA antes de paralelizar)
**Refs:** Winston party-mode; ressalvas Quinn/Gage

---

## Story 11.6: Backfill histórico priorizado por tribunal

**As a** product owner, **I want** apanhar o backlog histórico em ordem de relevância prática, **so that** STJ e Relações (mais citados) ficam completos primeiro.

**Acceptance Criteria:**

- [ ] Plano de backfill por tribunal com ordem: STJ → TRL → TRP → TRC → TRG → TRE → STA → TCAS → TCAN → TC → TCON.
- [ ] Cada tribunal corre uma janela dedicada com cursor 11.1 + paralelismo 11.5; passa para o próximo só quando atingir `last_completed_full_pass_at IS NOT NULL`.
- [ ] Métrica weekly em `/admin` (ou notebook) mostra cobertura por tribunal: `db_count / index_count` (informado pelo audit 11.2).
- [ ] Sem regressão na frescura: o delta diário (11.4) não é prejudicado pelo backfill.

**Complexity:** L (semanas a meses de calendar time, baixo esforço de coding)
**Dependencies:** 11.1, 11.2, 11.3, 11.5
**Refs:** John, Quinn party-mode

---

## Story 11.7: Compliance — takedown process + privacidade

**As a** dono do togga.pt, **I want** ter um processo claro para remover acórdãos a pedido e disclaimers visíveis, **so that** o risco RGPD e ToS implícitas fica mitigado.

**Acceptance Criteria:**

- [ ] `TAKEDOWN.md` no repo com template de email, fluxo de processamento (admin-only), SLA (ex.: 7 dias).
- [ ] Endpoint `/admin/takedown` (ou via UI existente) que faz soft-delete em `acordaos` + remove do índice Meili.
- [ ] Footer da Togga com texto "Dados de dgsi.pt. Para pedidos de remoção: takedown@togga.pt" — confirmar e ajustar wording.
- [ ] Coluna `acordaos.removed_at TIMESTAMP NULL` (migration 006) — soft-delete em vez de DELETE.
- [ ] Pesquisa pública filtra `WHERE removed_at IS NULL`; admin pode listar removidos.
- [ ] Página `/sobre` (ou similar) com origem dos dados, RGPD info, contacto takedown.

**Complexity:** M
**Dependencies:** —
**Refs:** Quinn party-mode

---

## Story 11.8: Amostra de qualidade do gap

**As a** product owner, **I want** saber que percentagem do gap é conteúdo útil (acórdãos completos com sumário), **so that** ajusto a expectativa de "cobertura" para "cobertura útil".

**Acceptance Criteria:**

- [ ] Script ad-hoc `crawler/scripts/sample_gap.py` que escolhe 50 acórdãos do índice DGSI que **não** estão na DB, faz fetch, e reporta:
  - Tem sumário não-vazio? (S/N)
  - Tem texto integral >200 chars? (S/N)
  - É despacho/decisão singular vs acórdão substantivo? (heurística por keyword no `meio_processual`)
- [ ] Output classifica os 50: `% útil`, `% lixo administrativo`, `% indeterminado`.
- [ ] Resultado documentado neste épico (secção "Anexo B") e usado para ajustar a meta de "50% cobertura" se necessário (e.g., se 40% do gap é lixo, a meta efectiva pode ser 30% que cobre 50% do útil).

**Complexity:** S
**Dependencies:** —
**Refs:** Quinn party-mode

---

## Definition of Done (Epic-level)

- [ ] Cobertura ≥50% do índice DGSI total (medida por audit recorrente)
- [ ] Delta diário a apanhar 100% dos novos em ≤24h, validado por 1 semana
- [ ] Zero incidentes 429/503 sustentados (>10% num spider) durante 4 semanas
- [ ] `TAKEDOWN.md` publicado e endpoint funcional
- [ ] Métrica de cobertura por tribunal visível em `/admin`
- [ ] Documentação `DEPLOY.md` actualizada com paralelismo e cron

---

## Riscos

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| Ban do DGSI por excesso | Baixa | Alto (perdemos crawler) | UA identificável, autothrottle, ramp gradual 1→2→3 spiders, monitorizar 429/503 |
| Acórdão com dados pessoais escapa anonimização | Média | Médio (RGPD) | Story 11.7 (takedown rápido), disclaimer, soft-delete |
| Backfill compete com app por DB | Baixa | Médio | Backfill em janela noturna, batch commits pequenos, índices apropriados |
| Auditoria revela universo >>1M | Média | Alto (meta 50% pode não ser atingível em 8 semanas) | Decidir caso-a-caso após 11.2; redefinir meta para "50% do útil" se necessário |
| Paralelismo expõe bug em pipeline (race conditions) | Baixa | Médio | Validar 1 noite com 2 spiders antes de 3; rollback simples (env var) |

---

## Anexo A: Resultados da auditoria 11.2

> Corrida em 2026-05-10 (~2h30m, audit_dgsi_index.py).

```
Tribunal  Index   DB    Gap    Coverage
STJ       71080   2437  68643   3.4%
STA       89657   2503  87154   2.8%
TC         6107   1781   4326  29.2%
TCON       1235   1209     26  97.9%   ← praticamente completo
TRL       60227   4213  56014   7.0%
TRP       63464   3464  60000   5.5%
TRC       16427   2885  13542  17.6%
TRG       15427   2726  12701  17.7%
TRE       17885   1847  16038  10.3%
TCAS      25518   2332  23186   9.1%
TCAN      14907   3014  11893  20.2%
------------------------------------------
TOTAL    381934  28411 353523   7.4%
```

### Implicações para o plano

- **Universo total ~382k**, não 1M como temido nem 30k como assumido inicialmente. Em meio termo manageável.
- **Cobertura actual 7.4%**, não 3-5%. A meta de 50% (≈191k) é atingível em 8 semanas com paralelismo 2-3 e cursor a funcionar.
- **TCON está quase completo (97.9%)** — surpresa positiva, podemos ignorá-lo na priorização.
- **TC (29%), TCAN (20%), TRG (18%), TRC (18%), TRE (10%)** já têm cobertura razoável; os Tribunais da Relação e os Supremos (STJ, STA, TRL, TRP) são onde está 86% do gap absoluto (~305k de 353k).

### Ordem de backfill ajustada (vs Story 11.6 inicial)

Mantém a prioridade STJ → Relações → STA → TCA{S,N} → TC. Skip explicito do TCON
até que o spider tenha apanhado os 26 acórdãos remanescentes na próxima run delta.

---

## Anexo B: Amostra de qualidade do gap (Story 11.8)

> _Preencher após corrida do `sample_gap.py`._

| Métrica | Valor |
|---|---|
| Acórdãos amostrados | 50 |
| Com sumário não-vazio | ?% |
| Com texto integral ≥200 chars | ?% |
| Acórdãos substantivos (vs despachos) | ?% |
| Estimativa "% útil do gap" | ?% |

---

## Refs cruzadas

- Party-mode session: 2026-05-10 (memória de trabalho)
- PR #18 (hardening): logs completos, índice incremental, defesa pipeline, ExpandSection
- PR #19 (nginx resolver dinâmico)
- PR #20 (audit script)
- `_phoenix-output/planning-artifacts/epics-and-stories.md` (Epics 1-10 do MVP)
