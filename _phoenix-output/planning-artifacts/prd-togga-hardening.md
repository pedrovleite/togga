# PRD — Togga Hardening (Auditoria 2026-05-14)

> Endurecimento da plataforma a partir dos achados da auditoria de 2026-05-14.

**Versão:** 1.0
**Data:** 2026-05-14
**Autor:** Pedro (Product Owner) — gerado via phoenix-create-prd
**Estado:** ✅ COMPLETE (arquivado 2026-05-21)
**Origem:** `/Users/pedrovleite/.claude/plans/soft-jingling-stonebraker.md` (relatório de auditoria)

> **Resolução**: 4 fases shippadas (PRs #43-#47 + commits early May).
> TCAN truncation + SAVEPOINT per-item, TC oficial spider, CSP headers,
> dependabot, healthchecks ping, server_tokens off, backup chmod 600.
> Crawler error rate reduced; CI gates established.

---

## Índice

1. [Visão e Objetivos](#1-visão-e-objetivos)
2. [Personas](#2-personas)
3. [Requisitos Funcionais (FR)](#3-requisitos-funcionais-fr)
4. [Requisitos Não-Funcionais (NFR)](#4-requisitos-não-funcionais-nfr)
5. [Constraints (CON)](#5-constraints-con)
6. [User Stories](#6-user-stories)
7. [Fora de Âmbito](#7-fora-de-âmbito)
8. [Métricas de Sucesso](#8-métricas-de-sucesso)
9. [Riscos e Mitigações](#9-riscos-e-mitigações)
10. [Roadmap de Fases](#10-roadmap-de-fases)
11. [Notas](#11-notas)

---

## 1. Visão e Objetivos

### Visão
Trazer o crawler, a API e a infraestrutura da Togga a um estado robusto:
sem perda silenciosa de conteúdo, com rede de segurança automatizada
(CI + testes) e com superfície de ataque reduzida.

### Objetivos
- **OBJ-1:** Cobertura de conteúdo — reduzir erros do crawler para ~0
  nos casos identificados (TCAN) e tapar o buraco do TC recente.
- **OBJ-2:** Robustez do pipeline — uma exceção num acórdão não pode
  custar dezenas de acórdãos válidos.
- **OBJ-3:** Rede de segurança — CI verde em cada PR; cobertura de
  testes mínima nos routers críticos da API.
- **OBJ-4:** Hardening de segurança — fechar buracos de baixo custo
  identificados (CSP, SameSite, stubs expostos).
- **OBJ-5:** Limpar dívida técnica frontal (eslint-disable, stubs)
  para evitar bugs subtis em produção.

### Não-objetivos desta versão
- Mudanças de proposta de valor / produto.
- Migração de stack ou refactor large-scale.
- Itens do `LAUNCH.md` (Stripe, Resend, RGPD) — fora de âmbito,
  já tratados noutro fluxo.

---

## 2. Personas

### P1 — Pedro, Solo Dev / Operador
- **Contexto:** mantém a Togga em produção a solo. Faz crawl,
  deploy, monitorização e suporte.
- **Dor principal:** o crawler perde acórdãos silenciosamente
  (44+ erros TCAN num dia); a falta de CI gera medo de cada deploy;
  rotas Pro com stubs criam suporte oculto.
- **Necessidade:** sinal claro de quando algo parte, recuperação
  automática quando possível, defesas-em-camada mesmo a solo.

### P2 — Ana, Advogada (utilizadora Pro)
- **Contexto:** usa pesquisa cross-tribunal todos os dias.
- **Dor principal indirecta:** quando o TC ou TCAN ficam para trás
  na base, a Togga "falha" sem aviso — confiança erode.
- **Necessidade:** completude e frescura do índice; funcionalidades
  "Pro" anunciadas têm de funcionar (ex.: pesquisas guardadas).

### P3 — Atacante oportunista
- **Contexto:** scanner automático ou utilizador malicioso.
- **Vector:** CSRF cross-site, XSS através de CSP frouxo,
  enumeração via endpoints stub que devolvem 200 sem auth real.
- **Mitigação:** SameSite mais apertado, CSP com nonces, retirar
  ou implementar stubs.

---

## 3. Requisitos Funcionais (FR)

### Bloco A — Crawler / Cobertura de conteúdo

- **FR-1:** O pipeline tem de aceitar descritores e diplomas
  legislativos de qualquer tamanho sem rejeitar o acórdão.
- **FR-2:** A coluna `descritores.nome` armazena o valor **raw**
  (com acentos e capitalização originais) para display; o
  `nome_normalizado` mantém-se em `unidecode + lower` para lookup.
- **FR-3:** Quando um item falha o INSERT, **apenas esse item** é
  rejeitado — o resto do batch confirma normalmente (SAVEPOINT
  por item).
- **FR-4:** Os acórdãos do Tribunal Constitucional recentes têm de
  ser indexáveis a partir da fonte oficial
  (`tribunalconstitucional.pt`), além do DGSI.
- **FR-5:** A tabela `acordaos` distingue a fonte (`dgsi` |
  `tc_official`) e o upsert por `(tribunal, processo)` reconcilia
  duplicados.
- **FR-6:** Existe uma forma de re-enfileirar acórdãos previamente
  falhados (lista vem do `audit_log_system_events` ou do log nocturno).

### Bloco B — API / Pro

- **FR-7:** O endpoint `/pro/saved` (GET/POST/DELETE) é
  funcionalmente completo (persistência em BD) **ou** removido do
  router exposto até estar pronto.
- **FR-8:** Endpoints Pro devolvem sempre estado consistente —
  proibido retornar `{"message": "Not yet implemented"}` em
  produção.

### Bloco C — Qualidade / CI

- **FR-9:** Existe um workflow GitHub Actions que corre em cada
  PR e em pushes para `main`:
  - `pytest` em `crawler/` (já existem 213 linhas de testes).
  - `pytest` em `api/` (a criar).
  - `npm run build` + `tsc --noEmit` em `frontend/`.
- **FR-10:** Existe cobertura de testes mínima nos routers
  críticos da API (`auth`, `admin`, `payments`, `search`).
  Target inicial: smoke tests dos paths felizes + 1 caso de erro
  por rota.

### Bloco D — Segurança / Hardening

- **FR-11:** Cookies de sessão da API usam `SameSite=strict`
  para sessões autenticadas (Pro/admin) **ou** existe defesa
  CSRF complementar (double-submit token) nos endpoints de
  mutação.
- **FR-12:** A CSP servida pelo nginx remove `unsafe-eval` da
  diretiva `script-src`. Se `unsafe-inline` for necessário,
  passa a ser fornecido via nonce gerado por request.
- **FR-13:** Os `eslint-disable-next-line react-hooks/exhaustive-deps`
  em `frontend/app/admin/page.tsx` deixam de existir — funções
  `loadUsers`/`loadStats` envoltas em `useCallback` com deps
  explícitas.

---

## 4. Requisitos Não-Funcionais (NFR)

- **NFR-1 (Disponibilidade do índice):** após o fix do truncate,
  taxa de erro do pipeline em runs nocturnos < 0.5% (excluindo
  erros de rede do DGSI).
- **NFR-2 (Robustez):** numa run com N itens e K falhas, o número
  de itens efectivamente persistidos é ≥ N − K. (Hoje pode chegar
  a N − 50·K.)
- **NFR-3 (Tempo de feedback CI):** pipeline CI < 10 minutos.
- **NFR-4 (Reversibilidade):** todas as migrations introduzidas
  são compatíveis com rollback ou têm `DOWN` documentado em
  comentário no topo do ficheiro.
- **NFR-5 (Compatibilidade):** alterações ao schema não quebram
  a view `acordaos_recentes` nem o crawler-status admin.
- **NFR-6 (Segurança):** CSP final passa `securityheaders.com`
  com nota A ou superior.
- **NFR-7 (Operacional):** o re-crawl dos acórdãos TCAN falhados
  acontece sem intervenção manual (script idempotente).

---

## 5. Constraints (CON)

- **CON-1:** Pedro é solo dev — soluções têm de ser de baixa
  manutenção e bem documentadas (commit message + comentário
  quando o "why" não é óbvio).
- **CON-2:** Stack actual: Postgres + Scrapy + FastAPI + Next.js
  16 + Meilisearch. Mudanças de stack estão fora de âmbito.
- **CON-3:** O DGSI continua a ser fonte primária para tribunais
  já cobertos; o spider TC oficial é **aditivo**, não
  substitutivo.
- **CON-4:** Antes de codar o `tc_official_spider`, validar
  robots.txt e ToS de `tribunalconstitucional.pt`. Se o site
  bloquear scraping, a alternativa é feed/RSS oficial.
- **CON-5:** O `frontend/AGENTS.md` proíbe assumir Next.js
  pré-16 — qualquer mudança ao frontend tem de validar contra
  `node_modules/next/dist/docs/`.
- **CON-6:** `BETA_MODE=true` continua activo durante o
  hardening; nenhuma mudança de UX pública sai sem desligar
  explicitamente.

---

## 6. User Stories

Estrutura: `US-X: Como <persona> quero <objectivo> para <razão>.`
Cada story alinha-se com um ou mais FRs e mapeia ao tema da auditoria.

### Tema 1 — TCAN truncation (auditoria #1)
- **US-1.1:** Como operador, quero que descritores longos do TCAN
  sejam guardados sem rejeitar o acórdão, para parar de perder
  conteúdo. *(FR-1, FR-2)*
- **US-1.2:** Como utilizador, quero ver descritores na forma
  original (acentos, capitalização) na ficha do acórdão, em vez
  de versão normalizada. *(FR-2)*
- **US-1.3:** Como operador, quero re-crawlar os 44 acórdãos
  TCAN que falharam, para repor o conteúdo perdido. *(FR-6)*

### Tema 2 — TC oficial (auditoria #2)
- **US-2.1:** Como utilizador, quero encontrar acórdãos do TC
  publicados recentemente, mesmo que o DGSI ainda não os tenha,
  para confiar na completude do índice. *(FR-4, FR-5)*
- **US-2.2:** Como operador, quero distinguir na BD a fonte de
  cada acórdão (DGSI vs TC oficial), para diagnosticar lacunas
  de cobertura. *(FR-5)*

### Tema 3 — Pipeline robusto (auditoria #9)
- **US-3.1:** Como operador, quero que um item mau num batch só
  afete esse item, para não perder até 49 acórdãos válidos por
  erro. *(FR-3)*

### Tema 4 — Pro completo (auditoria #5)
- **US-4.1:** Como utilizador Pro, quero gravar uma pesquisa e
  voltar a ela mais tarde, para acompanhar temas recorrentes.
  *(FR-7, FR-8)*

### Tema 5 — CI + testes (auditoria #3, #4)
- **US-5.1:** Como operador, quero que cada PR corra testes e
  build automaticamente, para apanhar regressões antes do
  merge. *(FR-9)*
- **US-5.2:** Como operador, quero smoke tests nos routers
  críticos (auth, admin, payments, search), para detectar
  quebras óbvias antes de deploy. *(FR-10)*

### Tema 6 — Hardening (auditoria #6, #7, #8)
- **US-6.1:** Como operador, quero CSP sem `unsafe-eval` e
  idealmente sem `unsafe-inline` (via nonces), para reduzir
  superfície XSS. *(FR-12)*
- **US-6.2:** Como operador, quero defesas CSRF reforçadas em
  endpoints de mutação, para não depender apenas de SameSite=lax.
  *(FR-11)*
- **US-6.3:** Como dev, quero remover os `eslint-disable` do
  admin panel sem regressões, para confiar no linter. *(FR-13)*

---

## 7. Fora de Âmbito

- Refactors de larga escala (ex.: substituir Scrapy, migrar
  Next.js, mudar Postgres por outra BD).
- Itens do `LAUNCH.md` (Stripe, Resend, RGPD, beta off) — auditoria
  #12, tratado em fluxo separado.
- Mudanças à proposta de valor / pricing.
- Reescrita do parser para outros tribunais que não estão a falhar.
- Mudanças à política de takedown (`TAKEDOWN.md` mantém-se).
- Soft-delete, audit log, crawl cursor — auditoria #13: já bem
  geridos.
- Compressão de logs > 7 dias (auditoria #14): nice-to-have,
  não bloqueante.

---

## 8. Métricas de Sucesso

| Métrica | Baseline (2026-05-14) | Target pós-hardening |
|---|---|---|
| `log_count/ERROR` (TCAN, run nocturna) | 44 | < 3 |
| Acórdãos perdidos por batch após erro | até 49 | 0 (savepoint) |
| Acórdãos TC recentes (último ano) na BD | (a medir) | ≥ 80% do publicado oficialmente |
| Cobertura testes API (smoke) | 0% | ≥ 60% rotas críticas |
| CI verde nos últimos 10 PRs | n/a (sem CI) | 100% |
| Endpoints Pro a devolver "Not yet implemented" | 1 (`/pro/saved`) | 0 |
| CSP score (securityheaders.com) | (a medir) | A ou superior |
| eslint warnings em `frontend/app/admin/` | 2 disables | 0 |

---

## 9. Riscos e Mitigações

| Risco | Probab. | Impacto | Mitigação |
|---|---|---|---|
| **R1:** Migration 008 demora em produção (tabela `descritores` grande) | Média | Médio | Correr em janela de manutenção; `ALTER TYPE` em Postgres não bloqueia leitura para TEXT mas faz table rewrite em pré-15 — verificar versão. |
| **R2:** `tribunalconstitucional.pt` bloqueia scraping | Média | Alto | Validar robots/ToS antes; alternativa = RSS/feed. Plano B = manter só DGSI e comunicar lacuna. |
| **R3:** SameSite=strict parte deep-links externos | Alta | Médio | Aplicar só a cookies de admin/Pro; ou mover para double-submit CSRF token. |
| **R4:** Remover `unsafe-eval` quebra alguma biblioteca | Baixa | Médio | Testar em staging com CSP-Report-Only antes de hard enforce. |
| **R5:** SAVEPOINT por item degrada performance do crawler | Baixa | Médio | Beneficio supera custo (savepoint custa ~microsegundos); medir antes/depois. |
| **R6:** Testes da API expõem bugs latentes (good news / bad news) | Alta | Médio | Tratá-los como follow-up stories; não bloquear o setup do CI. |
| **R7:** Re-crawl dos 44 TCAN volta a falhar por motivo diferente | Baixa | Baixo | Capturar fixture HTML real antes; cobrir com test_parser. |

---

## 10. Roadmap de Fases

### Fase 1 — Estancar a hemorragia (1 dia)
- US-1.1, US-1.2, US-1.3 — fix TCAN + re-crawl.
- US-3.1 — SAVEPOINT por item.
- **Saída:** crawler nocturno com taxa de erro ≈ 0.

### Fase 2 — Rede de segurança (2-3 dias)
- US-5.1 — CI mínimo no GitHub Actions.
- US-5.2 — primeiros testes API (auth + admin).
- US-4.1 — implementar ou esconder `/pro/saved`.
- **Saída:** PRs com CI verde; produção sem stubs.

### Fase 3 — Cobertura TC (3-5 dias)
- US-2.1, US-2.2 — spider TC oficial + coluna `source`.
- **Saída:** TC actualizado, cobertura medida.

### Fase 4 — Hardening (2-3 dias)
- US-6.1 — CSP com nonce.
- US-6.2 — CSRF / SameSite.
- US-6.3 — eslint admin.
- **Saída:** securityheaders.com score A; sem disables.

### Critérios de transição entre fases
- Cada fase fecha com todos os FRs do seu tema cobertos por testes
  e merged em `main`.
- Migrações têm de ser ensaiadas em staging antes de produção.

---

## 11. Notas

### Pontos da auditoria que NÃO viraram requisitos

- **#10** (`crawler: restart: "no"`): re-classificado como
  intencional — o crawler corre one-shot via `overnight-crawl.sh`.
  Não é bug.
- **#11** (`node:24-alpine`): coerente com Next.js 16 (que exige
  Node 22+). Manter watch sobre patches.
- **#12** (`LAUNCH.md` pendentes): excluído por decisão explícita
  do PO — tratado noutro fluxo (Stripe, Resend, RGPD).
- **#13** (migrations e schema bem geridos): sinal positivo,
  mantém-se a prática.
- **#14** (rotação de logs sem compressão): nice-to-have, sem
  bloqueio; entra em backlog técnico.

### Dependências externas

- Postgres ≥ 12 para `ALTER TYPE TEXT` sem table rewrite (verificar
  a versão actual em produção).
- Acesso de leitura a `tribunalconstitucional.pt` (validar
  robots/ToS).
- GitHub Actions habilitado no repo.

### Ficheiros que serão tocados (preview, não-exaustivo)

| Tema | Ficheiro |
|---|---|
| Schema | `db/migrations/008_widen_descritores.sql` (novo) |
| Pipeline | `crawler/togga_crawler/pipelines.py` |
| Parser | `crawler/parsers/acordao_parser.py` |
| Spider TC | `crawler/togga_crawler/spiders/tc_official_spider.py` (novo) |
| API stubs | `api/routers/pro/saved.py` |
| API tests | `api/tests/test_*.py` (novos) |
| CI | `.github/workflows/ci.yml` (novo) |
| Frontend admin | `frontend/app/admin/page.tsx` |
| Infra | `nginx/nginx.conf` |
| API auth | `api/routers/auth.py` |

---

## Próximos passos

1. Validar este PRD com PO (Pedro). Iterar via `phoenix-edit-prd`
   se necessário.
2. Quando aprovado, correr `phoenix-validate-prd` para sanity check.
3. Avançar para arquitectura (`phoenix-create-architecture`) ou
   directamente para stories (`phoenix-create-epics-and-stories`)
   dado que a maioria dos fixes é táctico e o impacto arquitectónico
   é localizado.
