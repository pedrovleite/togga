# Epics & Stories — Togga Página de Acórdão UX

> Backlog derivado de `prd-togga-acordao-ux.md` v1.0.
> A fase 1 do *rendering* de acórdãos (PR [#52](https://github.com/pedrovleite/togga/pull/52)) já foi entregue
> e não consta deste backlog — este documento cobre o trabalho remanescente.

**Data:** 2026-05-15
**Autor:** Pedro (Product Owner) — gerado via phoenix-create-epics-and-stories
**Estado:** Draft
**PRD de origem:** `prd-togga-acordao-ux.md`

---

## Mapa de Epics

```
Epic 0: Baseline e preparação                  (½–1 dia)   — 3 stories   [blocker]
Epic 1: Overlays e A11y P0                     (3–4 dias)  — 6 stories
Epic 2: Pro CTAs + autosave + contraste        (2–3 dias)  — 6 stories
Epic 3: Robustez de dados / SEO                (1–2 dias)  — 4 stories
Epic 4: Rendering format-text residual         (1–2 dias)  — 3 stories
Epic 5: Polimento P2 (opcional)                (1–2 dias)  — 4 stories
```

**Total:** 6 epics, 26 stories, 8.5–14.5 dias estimados.

### Grafo de dependências (Epics)

```
Epic 0 (Baseline + /auth/me plano + fixtures)
  │
  ├──▶ Epic 1 (Overlays a11y) ──▶ Epic 2 (Pro+contraste, requer C0)
  │                                     │
  │                                     ├──▶ Epic 3 (SEO/dados)
  │                                     │
  │                                     └──▶ Epic 5 (P2 polimento)
  │
  └──▶ Epic 4 (Format-text — usa fixtures)
```

**Caminho crítico:** 0 → 1 → 2 → 3 (~7–10 dias). Epic 4 pode correr em paralelo com 1/2/3. Epic 5 opcional, fica para depois.

---

## Convenções

- **Complexity:** S (<2h), M (2–6h), L (6h–1d), XL (>1d, considerar split).
- **AC em Given/When/Then** — testáveis manualmente ou via teste automático.
- **Refs** — FR(s) do PRD que a story implementa.
- **Snapshots de regressão** — todos os AC visuais devem ser verificados nos 5 acórdãos de referência: `251818` (TC), `251380` (TRP), `245273` (STJ), `245268` (STJ), `6496` (TRC).

---

## Epic 0: Baseline e preparação

> Pré-requisitos que destravam todos os outros epics. Não pode saltar.

---

### Story 0.1: Commitar fixtures dos 5 acórdãos de referência

**As a** dev, **I want** o raw `texto_integral` e `sumario` dos 5 acórdãos de referência guardados em `frontend/app/lib/__fixtures__/`, **so that** posso testar rendering local sem depender de prod ou da DB.

**Acceptance Criteria:**
- [ ] Given a DB de prod, when corro um script (committado em `scripts/dump-acordao-fixtures.ts` ou inline em comentário no ficheiro), then são gerados 5 ficheiros `acordao-<id>.json` com `{ id, tribunal, processo, sumario, texto_integral, data_sessao, descritores, ... }` em `frontend/app/lib/__fixtures__/`.
- [ ] Given um dos fixtures, when corro `node --experimental-strip-types app/lib/format-text.fixtures.test.ts`, then o output do `formatJuridicalText` é comparado contra um snapshot guardado em `__fixtures__/snapshots/`.
- [ ] Given um snapshot novo (primeiro run), then o ficheiro é criado automaticamente e a próxima execução passa; com `--update-snapshots` é regravado.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** US-0.1, NFR-5

---

### Story 0.2: Medir baselines (Lighthouse, axe-core, orfãos)

**As a** Pedro, **I want** as métricas de §8 medidas e registadas antes da Fase 1, **so that** consigo provar que o trabalho melhora os números.

**Acceptance Criteria:**
- [ ] Given dev local a apontar para prod-API (`NEXT_PUBLIC_API_URL=https://togga.pt/api`), when corro `npx unlighthouse-cli --site http://localhost:3000 --urls /acordao/251818,/acordao/251380,/acordao/245273`, then capturo Performance/A11y/Best Practices/SEO para os 3 IDs.
- [ ] Given a página `/acordao/251818` aberta, when corro `npx @axe-core/cli http://localhost:3000/acordao/251818`, then o output (contagem de serious/critical/moderate/minor) é guardado em `_phoenix-output/planning-artifacts/baseline-2026-05-15.md`.
- [ ] Given o output `formatJuridicalText` dos 5 fixtures (story 0.1), when conto parágrafos com `len(p.strip()) < 8 OR fullmatch [\d\s\-–—.,;:ªº]+`, then o número total fica registado em `baseline-2026-05-15.md`.
- [ ] Given `baseline-2026-05-15.md`, then preenche a coluna "Baseline" da tabela §8 do PRD.

**Complexity:** M
**Dependencies:** 0.1 (para a contagem de orfãos via fixtures locais)
**Refs:** US-0.2

---

### Story 0.3: Garantir contrato `/api/auth/me` (plano + is_admin)

**As a** dev, **I want** o endpoint `/api/auth/me` documentado com contrato firme `{ plano, is_admin, plano_ativo_ate }`, **so that** os componentes Pro podem decidir CTAs sem ambiguidade.

**Decisão durante execução:** o contrato original ("`plano: "free"|"pro"|"admin"`") foi descartado por implicar refactor cascata no admin router, dependencies (`require_pro`) e payments (`SELECT WHERE plano='pro'`). Admin fica como flag separada — ortogonal ao billing tier.

**Acceptance Criteria:**
- [x] Given uma sessão autenticada free, when `GET /auth/me`, then `plano == "free"` e `is_admin == false`.
- [x] Given uma sessão autenticada Pro com subscrição ativa, then `plano == "pro"` e `plano_ativo_ate` futuro.
- [x] Given uma sessão de utilizador com `is_admin == true`, then `is_admin == true` (o `plano` pode ser "free" ou "pro" — admin é ortogonal).
- [x] Given uma sessão sem cookies válidos, then `401` com `{detail: "Autenticação necessária"}`.
- [x] Given testes em `api/tests/test_auth.py`, then cobrem os 4 estados (free/pro/admin/anon) via `dependency_overrides` em `get_current_user`.
- [x] Given a docstring de `me()` em `routers/auth.py`, then documenta o contrato para o frontend.

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** US-0.3, FR-C0, R8

---

## Epic 1: Overlays e A11y P0

> Os 3 overlays (Cite/Save/Download) usáveis em mobile, com a11y de base; header colapsado em mobile; landmarks corretos.

---

### Story 1.1: Decidir biblioteca de overlays (spike)

**As a** dev, **I want** uma decisão escrita sobre Radix vs Headless UI vs vanilla, **so that** as próximas stories partem de premissa estável.

**Acceptance Criteria:**
- [ ] Given a opção Radix (`@radix-ui/react-dialog`), when meço o delta de bundle do `next build` com 1 import isolado, then o número é registado.
- [ ] Given a mesma análise para `@headlessui/react`, then o número é registado.
- [ ] Given uma comparação de a11y out-of-the-box (focus trap, Esc, click-outside), then é tabulada.
- [ ] Given a decisão final, then é commitada como `_phoenix-output/planning-artifacts/adr-001-overlay-lib.md` (formato MADR ligeiro: contexto / opções / decisão / consequências).
- [ ] Given a decisão, then satisfaz CON-2 (≤ +5 KB gzip se for lib) E R1 (a11y robusta).

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** US-1.1, US-1.2, US-1.3, CON-2, R1

---

### Story 1.2: Refactor `CiteButton` para usar o overlay primitivo da story 1.1

**As a** Ana em mobile, **I want** o overlay de Citar a abrir como bottom-sheet com fecho click-outside/Esc, **so that** não fica preso na UI.

**Acceptance Criteria:**
- [ ] Given a primitive escolhida (story 1.1), when refactor `cite-button.tsx`, then o trigger declara `aria-expanded`, `aria-haspopup="dialog"`, `aria-controls`.
- [ ] Given o overlay aberto, then tem `role="dialog"`, `aria-modal="true"`, `aria-labelledby="cite-title"`.
- [ ] Given viewport <640 px (testar em iPhone SE 375 px), then o overlay aparece no fundo do ecrã (`bottom: 1rem; inset-x: 1rem`) com backdrop semi-transparente.
- [ ] Given viewport ≥640 px, then o overlay aparece ancorado ao trigger (comportamento atual).
- [ ] Given o overlay aberto, when clico fora do painel, then fecha.
- [ ] Given o overlay aberto, when premir Escape, then fecha.
- [ ] Given o overlay a abrir, then o foco move-se para o primeiro elemento focável; quando fecha, restaura ao trigger.
- [ ] Given `break-all` nas pré-visualizações de citação, when refactor, then passa a `break-words` (FR-G1 antecipado por estar no mesmo ficheiro — barato).
- [ ] Given `npx @axe-core/cli` na página com overlay aberto, then 0 serious/critical.

**Complexity:** L
**Dependencies:** 1.1
**Refs:** FR-A1, FR-A2, FR-A3, FR-A4, FR-G1, US-1.1, US-1.2, US-1.3

---

### Story 1.3: Refactor `DownloadButton` e `SaveToCollection` para usar o overlay primitivo

**As a** Ana, **I want** os overlays de Descarregar e Guardar com o mesmo comportamento de Citar, **so that** a UI é previsível.

**Acceptance Criteria:**
- [ ] Given `download-button.tsx` e `save-to-collection.tsx`, when refactor, then ambos usam a primitive da story 1.1 e cumprem os mesmos AC de fecho/foco/ARIA da story 1.2.
- [ ] Given um trigger é aberto, when clico noutro trigger (ex.: Citar aberto e clico Guardar), then o anterior fecha e o novo abre.
- [ ] Given o overlay de Guardar contém `input` de texto, then `role="dialog"` (não `menu`) — confirmar com axe-core.

**Complexity:** L
**Dependencies:** 1.2
**Refs:** FR-A1..A4, FR-A3 (clarificação), US-1.1, US-1.2, US-1.3

---

### Story 1.4: Header mobile ícone-only

**As a** Ana em iPhone 13, **I want** o header sem 4 botões a esmagar o título, **so that** vejo logo o processo.

**Acceptance Criteria:**
- [ ] Given viewport <640 px, then o header é layout em 2 linhas: linha 1 = badge tribunal + `<h1>` processo; linha 2 = row de 4 botões ícone-only (Guardar/Citar/Descarregar/Original).
- [ ] Given um botão ícone-only, then tem touch target ≥ 44×44 px e `aria-label` descritivo (ex.: "Citar este acórdão").
- [ ] Given viewport ≥640 px, then o layout atual (ícone + texto, flex-wrap) mantém-se.
- [ ] Given processos longos (ex.: `9258/16.2T8CBR-A.L1.S1`), then o `<h1>` quebra graciosamente com `break-words` e o badge não é empurrado para fora.

**Complexity:** M
**Dependencies:** Nenhuma (mas valoriza-se de 1.2/1.3 já estarem feitos para não ter de rever este código duas vezes)
**Refs:** FR-B1, US-2.1

---

### Story 1.5: Wrapper `<main>` + headings sem decoração

**As a** Helena com leitor de ecrã, **I want** landmarks corretos e headings limpos, **so that** navego o documento sem ruído.

**Acceptance Criteria:**
- [ ] Given `page.tsx`, when refactor, then o `<div className="mx-auto max-w-3xl ...">` raiz passa a `<main>`; o atributo `id="main-content"` permite skip-link.
- [ ] Given cada `<h2>` de secção (Sumário, Texto Integral, Legislação, Jurisprudência, Citações Cruzadas), then os `<span class="h-px flex-1">` decorativos são removidos do interior; a linha decorativa passa a `::before/::after` CSS no `<h2>` ou `<hr aria-hidden>` adjacente.
- [ ] Given cada `<section>` à volta de um bloco, then tem `aria-labelledby` apontando para o id do `<h2>` correspondente.
- [ ] Given VoiceOver no macOS, when navego com rotor de headings, then leio só "Sumário", "Texto Integral", etc — sem ruído de span vazio.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-D3, FR-D4, US-4.3

---

### Story 1.6: Focus ring visível em todos os controlos

**As a** Helena por teclado, **I want** ver onde estou em qualquer momento, **so that** posso navegar a página.

**Acceptance Criteria:**
- [ ] Given qualquer botão, link, swatch ou textarea da página, when foco com `Tab`, then aparece um ring visível (`focus-visible:ring-2 focus-visible:ring-neutral-900 dark:focus-visible:ring-white` — ou tokens equivalentes).
- [ ] Given o foco aplicado, then o ring tem contraste ≥ 3:1 com o fundo (medido manualmente em DevTools).
- [ ] Given um teste a percorrer todos os controlos da página com `Tab`, then nenhum fica invisível.

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-D5, US-4.4

---

## Epic 2: Pro CTAs + autosave + contraste

> Funcionalidade Pro descoberta por todos; nota não perde texto; contraste WCAG AA universal.

---

### Story 2.1: Hook `useAuthMe()` partilhado

**As a** dev, **I want** um hook React centralizado que lê `/api/auth/me` e devolve `{ plano, isAuthenticated, isPro, isAdmin, isLoading }`, **so that** todos os componentes Pro usam a mesma fonte de verdade.

**Acceptance Criteria:**
- [ ] Given `frontend/app/lib/use-auth-me.ts` (novo), when invoco `useAuthMe()` num componente client, then devolve o objecto acima.
- [ ] Given múltiplos componentes na mesma página, then **só** uma chamada HTTP a `/api/auth/me` é feita (cache via React.cache ou SWR-style ref).
- [ ] Given uma resposta `401`, then `isAuthenticated == false, plano == null`.
- [ ] Given uma falha de rede, then `isAuthenticated == false, isLoading == false` (não-bloqueante).
- [ ] Given alteração de sessão (logout/login), then o cache invalida-se automaticamente em re-mount.

**Complexity:** M
**Dependencies:** 0.3
**Refs:** FR-C0

---

### Story 2.2: CTA "Inicia sessão" / "Disponível no Pro" em `NoteEditor`

**As a** Manuel não autenticado, **I want** ver que existe a feature de notas, **so that** sei como aceder.

**Acceptance Criteria:**
- [ ] Given um utilizador anónimo, when abre uma página de acórdão, then `NoteEditor` mostra um CTA discreto: "Inicia sessão para escrever notas privadas" com link para `/auth/login?next=/acordao/<id>`.
- [ ] Given um utilizador free autenticado, then o CTA muda para "Notas privadas — feature Pro (€2/mês)" com link para `/pro`.
- [ ] Given um utilizador Pro, then o editor de notas aparece normalmente (comportamento atual).
- [ ] Given o CTA, then tem hierarquia visual subtil (não compete com Sumário/Texto Integral) — ex.: card pequeno com `border-dashed border-neutral-300`.
- [ ] Given um teste manual com 3 sessões diferentes, then cada uma vê o CTA correto.

**Complexity:** M
**Dependencies:** 2.1
**Refs:** FR-C1, FR-C2, US-3.1, US-3.2

---

### Story 2.3: CTA "Inicia sessão" / "Disponível no Pro" em `SaveToCollection`

**As a** Manuel não autenticado, **I want** o mesmo tratamento para guardar em coleção, **so that** é coerente com a nota.

**Acceptance Criteria:**
- [ ] Given um utilizador anónimo, when carrega no botão "Guardar", then o overlay mostra "Inicia sessão para guardar em coleções" + link para `/auth/login?next=/acordao/<id>`.
- [ ] Given um utilizador free, then mostra "Coleções — feature Pro" + link para `/pro`.
- [ ] Given um utilizador Pro, then comportamento atual.
- [ ] Given o trigger (botão "Guardar") visível para todos os utilizadores (não escondido), então a affordance é descoberta. (Diferente do comportamento atual em que o botão desaparece para não-Pro.)

**Complexity:** S
**Dependencies:** 2.1
**Refs:** FR-C1, FR-C2, US-3.1, US-3.2

---

### Story 2.4: Auto-save com debounce + feedback explícito

**As a** Ana, **I want** que a nota seja gravada enquanto escrevo, **so that** não perco texto se fechar o tab.

**Acceptance Criteria:**
- [ ] Given a textarea em foco e a editar, when paro de escrever ≥ 1 s, then dispara um PUT (debounce 1 s no `onChange`).
- [ ] Given múltiplos PUTs em rápida sucessão, then só o último vai para o servidor (cancel-on-pending).
- [ ] Given a sair da página (`beforeunload`) com nota suja, then um `navigator.sendBeacon` flush garante save.
- [ ] Given o estado do save, then é visível em todos os momentos: "A guardar...", "Guardado", "Falhou — tentar de novo" (com botão).
- [ ] Given falha de save (rede ou 5xx), then mostra mensagem visível (não silente como hoje) e botão "Tentar de novo".
- [ ] Given um teste manual de stress (digitar 200 chars seguidos), then só 1 PUT é enviado no fim.

**Complexity:** L
**Dependencies:** Nenhuma direta (mas combina bem com 2.2 já refactorizado)
**Refs:** FR-C3, FR-C4, US-3.3

---

### Story 2.5: A11y dos swatches de cor da nota

**As a** Helena por teclado, **I want** escolher a cor da nota sem rato, **so that** posso usar a feature.

**Acceptance Criteria:**
- [ ] Given cada swatch, then tem `role="radio"`, `aria-checked={cor===valor}`, `aria-label="Cor amarela"` (ou nome equivalente).
- [ ] Given o conjunto dos 4 swatches, then estão envoltos num `role="radiogroup"` com `aria-label="Cor da nota"`.
- [ ] Given foco num swatch, when premo `←/→` (ou `↑/↓`), then move para swatch adjacente (padrão WAI-ARIA radiogroup).
- [ ] Given foco num swatch, when premo `Space`/`Enter`, then seleciona.
- [ ] Given um swatch selecionado, then o ring `ring-2 ring-neutral-400 ring-offset-1` continua a indicar seleção.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-C5, US-3.4

---

### Story 2.6: Migração de contraste neutral-400 → 500/300

**As a** Helena com baixa visão, **I want** todos os labels legíveis, **so that** não esforço a vista.

**Acceptance Criteria:**
- [ ] Given todos os usos de `text-neutral-400` na página de acórdão e nos seus componentes (`page.tsx:137,149,176,191,240,254`, `cite-button.tsx`, `save-to-collection.tsx`, `note-editor.tsx`, `citacoes-cruzadas.tsx`), when refactor, then migram para `text-neutral-500` (light) com `dark:text-neutral-300`.
- [ ] Given `DescritorBadge`, then dark mode usa `dark:text-neutral-300` sobre `dark:bg-neutral-800`.
- [ ] Given DevTools "Inspect → Accessibility" em cada label, then o contraste é ≥ 4.5:1.
- [ ] Given uma página de pesquisa ou coleções que use o mesmo componente, then o impacto é verificado (regressão visual manual).
- [ ] Given `axe-core`, then 0 violations de contraste após mudança.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-D1, FR-D2, US-4.1, US-4.2

---

## Epic 3: Robustez de dados / SEO

> Sem links partidos, SEO correto, listas legíveis.

---

### Story 3.1: Mapeamento explícito de tribunal slugs

**As a** Pedro, **I want** um mapa `TRIBUNAL_SLUGS` em vez de `tribunal.toLowerCase()`, **so that** o link nunca parte.

**Acceptance Criteria:**
- [ ] Given `frontend/app/lib/tribunal-slug.ts` (novo), then exporta `TRIBUNAL_SLUGS: Record<string, string>` com os 11 tribunais conhecidos (STJ, STA, TC, TCON, TRL, TRP, TRC, TRG, TRE, TCAS, TCAN) e um helper `slugify(sigla: string): string`.
- [ ] Given `page.tsx:79`, then usa `slugify(acordao.tribunal)` em vez de `acordao.tribunal.toLowerCase()`.
- [ ] Given uma sigla desconhecida (`XYZ`), then `slugify` devolve um link de fallback para `/search?tribunal=XYZ` em vez de `/tribunal/xyz` (que daria 404).
- [ ] Given um teste unitário em `tribunal-slug.test.ts`, then cobre os 11 conhecidos + 1 desconhecido.

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-B2, US-2.2

---

### Story 3.2: `<ExternalLinkButton>` partilhado

**As a** dev, **I want** o botão "Ver original na DGSI" como componente partilhado, **so that** posso reutilizá-lo e a UI fica consistente.

**Acceptance Criteria:**
- [ ] Given `frontend/app/components/external-link-button.tsx` (novo), then exporta `<ExternalLinkButton href label>` com o estilo atual do "Ver original".
- [ ] Given `page.tsx`, then o link inline (linhas 106-127) é substituído por `<ExternalLinkButton>`.
- [ ] Given o componente, then tem `aria-label` que descreve o destino externo + `target="_blank" rel="noopener noreferrer"` por defeito.
- [ ] Given mobile (ver story 1.4), then o componente colapsa para ícone-only.

**Complexity:** S
**Dependencies:** 1.4 (header layout já refatorado)
**Refs:** FR-B3, US-2.3

---

### Story 3.3: JSON-LD absoluto + meta description truncada

**As a** Pedro, **I want** o JSON-LD válido para o Schema.org, **so that** o Google interpreta o conteúdo corretamente.

**Acceptance Criteria:**
- [ ] Given `frontend/app/lib/site-url.ts` (novo), then exporta `SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "https://togga.pt"` e helper `absoluteUrl(path)`.
- [ ] Given `page.tsx:284`, then `url: absoluteUrl(\`/acordao/${id}\`)`.
- [ ] Given `generateMetadata`, then o `description` é stripped de HTML, truncado a 157 chars + `…` se exceder 160.
- [ ] Given `openGraph.url`, then também é absoluto.
- [ ] Given o validador do Schema.org (https://validator.schema.org/) testado contra `/acordao/251818` em prod, then 0 errors.
- [ ] Given `.env` e `docker-compose.prod.yml`, então `NEXT_PUBLIC_SITE_URL=https://togga.pt` está adicionado.

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-E1, FR-E2, US-5.1, US-5.2

---

### Story 3.4: Legislação/Jurisprudência como lista + citações cruzadas mobile

**As a** Ana, **I want** ver a legislação e jurisprudência citadas como lista, e citações cruzadas legíveis em mobile, **so that** posso scanear rapidamente.

**Acceptance Criteria:**
- [ ] Given os campos `legislacao_nacional` e `jurisprudencia_nacional` (currently `whitespace-pre-line` em `<p>`), when refactor, then é feito split por `;` ou `\n` e renderizado como `<ul>` com cada item em `<li>`.
- [ ] Given um item reconhecível (regex simples: "Lei n.º", "DL n.º", "Acórdão"), then é destacado com bold/cor; se não reconhecível, fica plain.
- [ ] Given um campo vazio, then a secção continua hidden (comportamento atual).
- [ ] Given `citacoes-cruzadas.tsx:39-60`, when viewport <640 px, then layout passa de `flex justify-between` para `flex-col gap-1`; tribunal+processo na linha 1, relator+data na linha 2.
- [ ] Given viewport ≥640 px, then layout atual mantém-se.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-E3, FR-E4, US-5.3, US-5.4

---

## Epic 4: Rendering format-text residual

> Limpar os últimos orfãos cosméticos do parser.

---

### Story 4.1: Reabsorver markers de grau e letras orfãs

**As a** Ana a ler um acórdão do TC, **I want** que `5.ª.`, `45.º`, `J.` não apareçam como parágrafos soltos, **so that** a leitura é fluida.

**Acceptance Criteria:**
- [ ] Given uma linha que é apenas `\d+\.[ªº]\.?$` (ex.: `5.ª.`, `45.º`), when processada por `formatJuridicalText`, then é reabsorvida no parágrafo seguinte (gluing à próxima linha não-vazia que comece uppercase) ou removida se não houver next-line viável.
- [ ] Given uma linha que é apenas `[A-Z]\.$` (ex.: `J.`, `A.`), then mesma regra.
- [ ] Given um teste novo em `format-text.test.ts` cobrindo ambos os casos, then passa.
- [ ] Given o fixture do TC 251818, when re-render, then os orfãos `45.º` e `J.` desaparecem.

**Complexity:** M
**Dependencies:** 0.1 (fixtures)
**Refs:** FR-F1, FR-F2, US-6.1

---

### Story 4.2: Reabsorver labels `N. NOME:` com conteúdo na linha seguinte

**As a** Ana, **I want** que linhas tipo `27. BB:` apareçam juntas com a frase que segue, **so that** vejo a identificação como heading do parágrafo.

**Acceptance Criteria:**
- [ ] Given uma linha `^\d{1,3}\.\s+[A-Z]+:$` (ex.: `27. BB:`) seguida (após blank lines) por linha com conteúdo uppercase, when processada, then é gluéd: `27. BB: arguida ouvida em audiência.` aparece como UM `<p>`.
- [ ] Given um teste novo cobrindo o caso, then passa.
- [ ] Given o fixture do TRP 251380, when re-render, then o orfão `27. BB:` desaparece.

**Complexity:** M
**Dependencies:** 0.1 (fixtures)
**Refs:** FR-F3, US-6.2

---

### Story 4.3: Split de mega-parágrafos com sentence boundaries

**As a** Ana a ler o TC, **I want** parágrafos > 1500 chars partidos em fim de período, **so that** a leitura respira.

**Acceptance Criteria:**
- [ ] Given um parágrafo `> 1500 chars` que contém `;` ou `\.[!?»”]\s+[A-Z]`, when processado, then é partido em parágrafos menores usando essas fronteiras como cue, com guarda de não fragmentar dentro de citação `«...»` ou `"..."`.
- [ ] Given um teste novo: input com parágrafo de 3000 chars com 2 boundaries naturais, then output produz 3 `<p>`.
- [ ] Given o fixture do TC 251818, then nenhum `<p>` excede 1500 chars (medido pós-render).
- [ ] Given um teste de regressão com input que NÃO deve partir (parágrafo dentro de citação), then o `<p>` mantém-se um.
- [ ] Given a função em modo benchmark (input de 200 KB com `console.time`), then <100 ms (ReDoS-safe, CON-3).

**Complexity:** L
**Dependencies:** 0.1 (fixtures), 4.1, 4.2 (para não interferir)
**Refs:** FR-F4, US-6.3, NFR-7, CON-3

---

## Epic 5: Polimento P2 (opcional)

> Detalhes que elevam a experiência mas não bloqueiam.

---

### Story 5.1: `break-words` em pré-visualizações de citação

**As a** Ana, **I want** as citações pré-visualizadas no overlay sem palavras partidas, **so that** consigo ler.

**Acceptance Criteria:**
- [ ] Given `cite-button.tsx:106,123`, when refactor, then `break-all` → `break-words` (ou `[overflow-wrap:anywhere]`).
- [ ] Given uma citação com URL longa, then quebra entre palavras, não a meio de palavras.

**Complexity:** S
**Dependencies:** 1.2 (mesmo ficheiro)
**Refs:** FR-G1, US-7.1

---

### Story 5.2: `<article>` em `max-w-4xl`

**As a** Ana em desktop largo, **I want** mais espaço horizontal para o texto integral, **so that** menos linhas curtas e leitura mais fluida.

**Acceptance Criteria:**
- [ ] Given `page.tsx:196`, when refactor, then o `<article>` (e talvez `<section>` que o envolve) usa `max-w-4xl` em ≥lg.
- [ ] Given o resto da página, then mantém `max-w-3xl`.
- [ ] Given viewport 1280 px, then o texto integral ocupa visivelmente mais largura que antes.
- [ ] Given viewport ≤lg (<1024 px), then `max-w-3xl` continua a aplicar (sem regressão mobile).

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** FR-G2, US-7.2

---

### Story 5.3: TOC lateral com scroll spy

**As a** Ana num TC com 30 secções, **I want** um índice à esquerda com os `<h3>`, **so that** salto rapidamente para uma secção.

**Acceptance Criteria:**
- [ ] Given um `<article>` com ≥3 `<h3>`, when viewport ≥lg, then aparece um `<nav class="sticky top-20">` à esquerda do `<article>` listando os headings com links `#id-do-heading`.
- [ ] Given cada `<h3>`, then tem `id` derivado do texto (slugify) gerado pelo `formatJuridicalText` ou pós-processamento client-side.
- [ ] Given scroll, then o item ativo na TOC é destacado via Intersection Observer (scroll spy).
- [ ] Given viewport <lg, then o `<nav>` está hidden.
- [ ] Given um clique num link, then smooth-scroll para o heading (suportado por `[&_h3]:scroll-mt-20` já em uso).
- [ ] Given um acórdão sem `<h3>`, then o `<nav>` não aparece (não há espaço desperdiçado).

**Complexity:** L
**Dependencies:** 1.5 (landmarks corretos)
**Refs:** FR-G3, US-7.3

---

### Story 5.4: `back-to-search-link` seguro

**As a** Ana, **I want** que "voltar" me leve para a pesquisa, não para fora do site, **so that** não perco contexto.

**Acceptance Criteria:**
- [ ] Given `back-to-search-link.tsx`, when refactor, then guarda em `sessionStorage` o último path interno visitado antes da página de acórdão.
- [ ] Given um clique no link, when há entrada interna em `sessionStorage`, then `router.push(stored)` em vez de `router.back()`.
- [ ] Given uma entrada externa (utilizador veio de fora do site), then o link aponta para `/search` como fallback.
- [ ] Given navegação interna `/search → /acordao/X → /acordao/Y`, when clico voltar em Y, then volto a X (não a search), o que mantém UX consistente.

**Complexity:** M
**Dependencies:** Nenhuma
**Refs:** FR-G4, US-7.4

---

## Sumário de complexidade por epic

| Epic | Stories | S | M | L | XL | Estimativa |
|---|---|---|---|---|---|---|
| 0. Baseline | 3 | 1 | 2 | 0 | 0 | ½–1 dia |
| 1. Overlays + A11y | 6 | 1 | 2 | 3 | 0 | 3–4 dias |
| 2. Pro + contraste | 6 | 1 | 4 | 1 | 0 | 2–3 dias |
| 3. Dados/SEO | 4 | 2 | 2 | 0 | 0 | 1–2 dias |
| 4. Format-text | 3 | 0 | 2 | 1 | 0 | 1–2 dias |
| 5. P2 polimento | 4 | 2 | 1 | 1 | 0 | 1–2 dias |
| **Total** | **26** | **7** | **13** | **6** | **0** | **8.5–14.5 dias** |

---

## Cobertura PRD → Stories

| FR | Story(ies) | NFR | Story(ies) |
|---|---|---|---|
| FR-A1..A4 | 1.2, 1.3 | NFR-1 (Lighthouse) | 0.2 + verificação em cada epic |
| FR-B1 | 1.4 | NFR-2 (axe-core) | 0.2 + cada story de a11y |
| FR-B2 | 3.1 | NFR-3 (contraste) | 0.2, 2.6 |
| FR-B3 | 3.2 | NFR-4 (mobile) | 0.2, 1.2, 1.3, 1.4, 3.4 |
| FR-C0 | 0.3, 2.1 | NFR-5 (regressão) | 0.1, todas as fixtures-based |
| FR-C1, C2 | 2.2, 2.3 | NFR-6 (testes <5s) | 4.1, 4.2, 4.3 |
| FR-C3, C4 | 2.4 | NFR-7 (bundle) | 1.1 (decisão lib) |
| FR-C5 | 2.5 | | |
| FR-D1, D2 | 2.6 | | |
| FR-D3, D4 | 1.5 | | |
| FR-D5 | 1.6 | | |
| FR-E1, E2 | 3.3 | | |
| FR-E3, E4 | 3.4 | | |
| FR-F1, F2 | 4.1 | | |
| FR-F3 | 4.2 | | |
| FR-F4 | 4.3 | | |
| FR-G1 | 1.2 (antecipado), 5.1 | | |
| FR-G2 | 5.2 | | |
| FR-G3 | 5.3 | | |
| FR-G4 | 5.4 | | |

**100% dos FRs estão cobertos por ≥ 1 story.**

---

## Próximos passos

1. Validar este backlog com Pedro (PO).
2. Quando aprovado, correr `phoenix-check-implementation-readiness` para garantir alinhamento PRD ↔ stories.
3. Para a Fase 0 e Fase 1, criar story files via `phoenix-create-story` para que `Linus` (dev) possa abrir e executar em sequência.
4. Decidir ferramentas:
   - Library de overlays (Story 1.1) — primeiro spike antes de qualquer Fase 1 story descer ao código.
   - Snapshot testing (story 0.1) — `node:test` ou inline com `assert`? Manter pragmático.
