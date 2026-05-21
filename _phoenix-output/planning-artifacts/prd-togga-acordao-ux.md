# PRD — Togga Página de Acórdão: Rendering + UX/UI

> Revisão completa da página `/acordao/[id]` a partir da auditoria de 2026-05-15.
> A fase 1 (rendering legível do TC + listas multi-letra) já foi entregue no PR #52.
> Este PRD trata do que falta para a página atingir o nível "fixe".

**Versão:** 1.0
**Data:** 2026-05-15
**Autor:** Pedro (Product Owner) — gerado via phoenix-create-prd
**Estado:** ✅ COMPLETE (arquivado 2026-05-21)

> **Resolução**: Stories 0.1-5.4 todas merged em PRs #52-#74 (15-16/05).
> Radix overlays, useAuthMe, a11y WCAG AA, JSON-LD, format-text cleanup,
> back-to-search shippados. Fase 5 P2 polish marcado opcional.
**Origem:** auditoria em sessão Claude Code de 2026-05-15 + PR [#52](https://github.com/pedrovleite/togga/pull/52)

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
Tornar a página de acórdão a montra de qualidade do Togga: textos legíveis em qualquer ecrã, ações Pro óbvias e fiáveis, acessibilidade real, e zero cosmética partida na renderização de texto bruto da DGSI.

### Objetivos
- **OBJ-1:** Mobile-first — header, ações e listas têm de funcionar bem em ≤375 px sem layout shifts nem painéis presos.
- **OBJ-2:** Confiança nas ações Pro — gravar nota, guardar em coleção e citar nunca falham silenciosamente nem desaparecem para utilizadores não-Pro/não-autenticados.
- **OBJ-3:** Acessibilidade WCAG 2.1 AA básica — contraste, landmarks, ARIA em controlos custom, focus trap em overlays.
- **OBJ-4:** Rendering 100% limpo — zero parágrafos órfãos cosméticos (`5.ª.`, `27. BB:`, `45.º`, `J.`); parágrafos grandes do TC partidos em unidades legíveis.
- **OBJ-5:** Robustez de dados — links de tribunal/descritor não partem com inputs novos; metadata SEO/JSON-LD respeita os contratos das specs.

### Não-objetivos desta versão
- Redesenho completo da página (mantém-se a estrutura atual de secções).
- Novas funcionalidades Pro (TOC inteligente, anotação inline, partilha social).
- Mudanças na página de pesquisa, listagens, página inicial.
- Reescrever o pipeline de parsing do crawler (mantém-se o `formatJuridicalText` + variantes).

---

## 2. Personas

### P1 — Ana, Advogada (utilizadora Pro)
- **Contexto:** abre 5-15 acórdãos por dia; alterna entre desktop no escritório e iPhone 13 a caminho do tribunal.
- **Dor principal:** dropdowns "Citar" / "Guardar" / "Descarregar" abrem fora do sítio em mobile e ficam presos quando clica fora; nota privada perde texto quando fecha o tab a meio.
- **Necessidade:** ações primárias instantâneas, sem ter de "lutar" com a UI; confiança que o que escreveu fica guardado.

### P2 — Manuel, Estagiário (utilizador free)
- **Contexto:** abre acórdãos para preparar peças; ainda não fez upgrade.
- **Dor principal:** vê que existe um botão "Guardar" no header de outros utilizadores, mas para ele simplesmente desaparece — não há sinal de que precisa de fazer upgrade ou login.
- **Necessidade:** affordance clara de que há funcionalidades Pro/login, sem ser intrusiva.

### P3 — Helena, Advogada com baixa visão
- **Contexto:** usa o Mac com tamanho de texto aumentado e por vezes navega por teclado.
- **Dor principal:** os swatches de cor da nota são quadrados sem label; descritores em dark mode quase invisíveis; landmarks em falta confundem leitor de ecrã.
- **Necessidade:** contraste 4.5:1, ARIA labels nos controlos custom, focus visível em todos os controlos interativos.

### P4 — Pedro, Solo Dev / Operador
- **Contexto:** mantém a Togga em produção; quer dormir descansado.
- **Dor principal:** ao adicionar um novo tribunal, descobre que o slug `/tribunal/${sigla.toLowerCase()}` partiu por causa de um caso especial; órfãos cosméticos do TC reaparecem em todos os acórdãos novos.
- **Necessidade:** código defensivo, testes que travem regressões, métricas que dão sinal antes do utilizador chegar.

---

## 3. Requisitos Funcionais (FR)

### Bloco A — Overlays (P0)

- **FR-A1 (P0):** Os overlays de Citar, Guardar em coleção e Descarregar **fecham automaticamente** ao:
  - clicar fora do overlay,
  - premir `Escape`,
  - clicar noutro trigger que abre outro overlay.
- **FR-A2 (P0):** Em mobile (`<sm`, <640 px), os overlays são apresentados como **bottom-sheet** (`bottom: 1rem; inset-x: 1rem`) com backdrop semi-transparente; em desktop mantêm a forma de popover ancorado ao trigger.
- **FR-A3 (P0):** Cada trigger declara `aria-expanded`, `aria-haspopup="dialog"`, e `aria-controls` apontando para o overlay. O overlay tem `role="dialog"` com `aria-labelledby` e `aria-modal="true"`. (Decisão: usar `dialog` em todos os 3 — Save-to-Collection contém input editável, o que torna `role="menu"` semanticamente incorreto.)
- **FR-A4 (P0):** Quando um overlay abre, o foco move-se para o primeiro elemento focável; quando fecha, restaura-se ao trigger.

### Bloco B — Header e ações

- **FR-B1 (P0):** Em mobile o header colapsa para: badge tribunal + processo em linha 1; row de 4 botões ícone-only com `aria-label` em linha 2 (sem texto, 44×44 px touch target). Em ≥sm, layout atual com texto+ícone.
- **FR-B2 (P1):** O slug do tribunal é resolvido por um **mapeamento explícito** `TRIBUNAL_SLUGS` (não `tribunal.toLowerCase()`) com os 11 tribunais conhecidos; sigla desconhecida cai num fallback que linka para `/search?tribunal=<sigla>`.
- **FR-B3 (P1):** O botão "Ver original na DGSI" é movido para um componente partilhado `<ExternalLinkButton>` para uniformizar com Cite/Save/Download.

### Bloco C — Funcionalidades Pro (P1)

- **FR-C0 (P1, blocker para C1/C2):** O endpoint `/api/auth/me` devolve `{ ..., plano: "free" | "pro", is_admin: boolean, plano_ativo_ate: date|null }`. Estado de erro (401, 5xx) tratado como "anónimo". **Admin é flag separada** (não valor de `plano`) — permissão admin é ortogonal ao tier de pagamento, e o resto da API (admin router, dependencies, payments) já assume `plano in ("free","pro")`. Os componentes Pro lêem estes campos via um hook `useAuthMe()` que deriva `isPro = plano === "pro"` e `isAdmin = is_admin`.
- **FR-C1 (P1):** Quando o utilizador é **anónimo** (sem sessão), `NoteEditor` e `SaveToCollection` mostram um CTA discreto ("Inicia sessão para guardar / anotar") em vez de devolver `null` silenciosamente. Link aponta para `/auth/login?next=/acordao/<id>`.
- **FR-C2 (P1):** Quando o utilizador é **Free autenticado** (`plano == "free"`), mostra-se um CTA específico de upgrade ("Disponível no plano Pro — €2/mês"), com link para `/pro`.
- **FR-C3 (P1):** O auto-save da nota dispara com **debounce de 1 s no `onChange`** (além do `onBlur` atual) e flush em `beforeunload`. O estado "A guardar / Guardado / Falhou" é visível ao utilizador.
- **FR-C4 (P1):** Falha de save (rede, 5xx) é comunicada com mensagem visível e botão "Tentar de novo"; nunca é silenciosa.
- **FR-C5 (P1):** Os swatches de cor da nota expõem `aria-label="Cor amarela"`, `aria-pressed={cor===valor}` e são navegáveis por `Tab` + `Enter` / `Space`.

### Bloco D — Acessibilidade e contraste

- **FR-D1 (P1):** Todos os labels e metadata textos em `text-neutral-400` migram para **`text-neutral-500` (light) / `text-neutral-300` (dark)** para passar WCAG AA (4.5:1 para texto <18 px).
- **FR-D2 (P1):** `DescritorBadge` em dark mode usa `dark:text-neutral-300` (em vez de `400`) sobre `dark:bg-neutral-800`.
- **FR-D3 (P0):** O wrapper da página passa a `<main>`; os blocos Sumário, Texto Integral, Legislação, Jurisprudência e Citações Cruzadas mantêm-se em `<section>` com `aria-labelledby` apontando para o `<h2>` respectivo.
- **FR-D4 (P0):** Os separadores decorativos dentro de `<h2>` (`<span class="h-px flex-1">`) saem do heading e ficam como `::before/::after` CSS ou `<hr aria-hidden>` adjacente.
- **FR-D5 (P0):** Cada controlo interativo (botões, links, swatches, textarea) tem focus ring visível (`focus-visible:ring-2 focus-visible:ring-neutral-900` ou tokens existentes).

### Bloco E — Robustez de dados / SEO

- **FR-E1 (P1):** O `url` no JSON-LD da página é **absoluto** (`https://togga.pt/acordao/${id}`). Adicionar `NEXT_PUBLIC_SITE_URL` à config.
- **FR-E2 (P1):** A `description` do `generateMetadata` corta com reticências (`…`) se exceder 160 chars, e usa o sumário **stripped de HTML** se vier formatado.
- **FR-E3 (P1):** Os campos `legislacao_nacional` e `jurisprudencia_nacional` são partidos por `;` ou `\n` e renderizados como `<ul>`, com cada item linkável quando reconhecível (Lei/DL/Acórdão) — fallback: texto simples se o parser não souber.
- **FR-E4 (P1):** A lista de Citações Cruzadas em mobile (`<sm`) renderiza em stack vertical (tribunal+processo em linha 1, relator+data em linha 2) em vez do `justify-between` actual.

### Bloco F — Rendering format-text (resíduos)

- **FR-F1 (P1):** Linhas que são apenas `\d+\.[ªº]\.?$` (ex.: `5.ª.`) são removidas do output ou reabsorvidas no parágrafo seguinte; não viram `<p>`.
- **FR-F2 (P1):** Linhas que são `<single-letter>\.$` (ex.: `J.`) ou markers de grau (`45.º`) sem conteúdo seguem a mesma regra de reabsorção.
- **FR-F3 (P1):** Listas tipo `N. NOME:` (ex.: `27. BB:`) com conteúdo na linha seguinte ficam **junto** com o conteúdo (mesma técnica usada para markers Romanos) em vez de orfãos.
- **FR-F4 (P2):** Parágrafos > 1500 chars que contêm `;` são submetidos a uma quebra adicional em fim de período antes de capital com `\.[!?»”]\s+[A-Z]` no meio, com guarda de não fragmentar dentro de citação `«...»`.

### Bloco G — Tipografia / detalhes

- **FR-G1 (P2):** `break-all` nas pré-visualizações de citações (Cite) → `break-words` (`overflow-wrap: anywhere`).
- **FR-G2 (P2):** Container do `<article>` (texto integral) aumenta para `max-w-4xl` (896 px); o resto da página mantém `max-w-3xl`.
- **FR-G3 (P2):** A página gera automaticamente uma TOC à esquerda em ≥lg (≥1024 px) com os `<h3>` do texto integral; em <lg fica escondida. Smooth-scroll com `[&_h3]:scroll-mt-20` já preparado.
- **FR-G4 (P2):** O `back-to-search-link` usa `sessionStorage` para validar a presença de uma página interna na história antes de chamar `router.back()`; fallback para `/search`.

---

## 4. Requisitos Não-Funcionais (NFR)

- **NFR-1 (Performance):** Lighthouse mobile (slow 4G + CPU 4x) na página `/acordao/<id-grande>` ≥ 90 em Performance; ≥ 95 em Accessibility; ≥ 95 em Best Practices.
- **NFR-2 (Acessibilidade automática):** `axe-core` (via `@axe-core/cli` ou plugin browser) — 0 violations de severidade *serious* ou *critical* na página.
- **NFR-3 (Contraste):** todos os pares texto/fundo na página passam WCAG AA (4.5:1 ≥ 14 px, 3:1 ≥ 18 px) verificado manualmente com DevTools.
- **NFR-4 (Mobile usability):** zero overflows horizontais em iPhone SE (375 px), iPhone 13 (390 px) e Pixel 5 (393 px); touch targets ≥ 44×44 px.
- **NFR-5 (Compatibilidade):** mudanças não regredem rendering dos 5 acórdãos de referência (251818 TC, 251380 TRP, 245273 STJ, 245268 STJ, 6496 TRC).
- **NFR-6 (Cobertura de testes):** `format-text.test.ts` cresce com ≥ 4 novos casos cobrindo FR-F1 a FR-F4; suite continua a correr em `node --experimental-strip-types` em < 5 s.
- **NFR-7 (Bundle):** delta de JavaScript carregado pela página `/acordao/[id]` ≤ **+12 KB gzip** (revisto na ADR-001 — ver `adr-001-overlay-lib.md`. Valor original ≤ +5 KB era um placeholder; o spike empírico mostrou Radix Dialog ≈ +10.2 KB gzip e o trade-off vs a11y manual foi explicitamente aceite). Em caso de adição de novas Radix primitives, re-medir antes de exceder +20 KB agregado.

---

## 5. Constraints (CON)

- **CON-1:** Frontend é Next.js 16 + React 19 + Tailwind 4 — proibido assumir Next ≤ 15 ou React ≤ 18 (`frontend/AGENTS.md`). Antes de usar novas APIs, ler `node_modules/next/dist/docs/`.
- **CON-2:** Pedro é solo dev — sem dependências novas pesadas. Radix UI ou Headless UI são aceitáveis se trouxerem a11y robusta out-of-the-box e o bundle delta ficar ≤ +5 KB gzip (NFR-7); caso contrário, implementação manual.
- **CON-3:** A `formatJuridicalText` é executada **no servidor** — qualquer regex nova tem de ser ReDoS-safe (sem backtracking exponencial sobre input adversarial até 200 KB).
- **CON-4:** As mudanças têm de ser compatíveis com `dangerouslySetInnerHTML` (rendering atual) — não introduzir XSS por engano. Tudo o que vem do raw passa por `escapeHtml`.
- **CON-5:** `BETA_MODE=true` continua activo — alterações que mudem visualmente a percepção pública aprovadas pelo Pedro antes do merge.
- **CON-6:** Tudo a passar nos testes node existentes + os novos antes de merge.

---

## 6. User Stories

Estrutura: `US-X: Como <persona> quero <objectivo> para <razão>.` Cada story aponta para o(s) FR(s) que cobre.

### Tema 0 — Baseline e preparação (P0 — pré-requisito de tudo)
- **US-0.1:** Como dev, quero fixtures locais dos 5 acórdãos de referência (raw `texto_integral` + `sumario`) em `frontend/app/lib/__fixtures__/`, para regressão visual sem depender de prod ou DB. *(suporta NFR-5, FR-F1..F4)*
- **US-0.2:** Como Pedro, quero baselines medidas de Lighthouse Mobile, axe-core e contagem de orfãos cosméticos antes de Fase 1, para saber se as métricas melhoram. *(suporta §8 Métricas)*
- **US-0.3:** Como Pedro, quero `/api/auth/me` a expor `{ plano: "free"|"pro"|"admin" }`, para os componentes Pro poderem decidir CTAs. *(FR-C0 — blocker para Fase 2)*

### Tema 1 — Overlays usáveis em mobile (P0)
- **US-1.1:** Como Ana em mobile, quero que o menu de Citar/Guardar/Descarregar abra como bottom-sheet, para não aparecer fora de sítio. *(FR-A2)*
- **US-1.2:** Como Ana, quero fechar um menu clicando fora ou com Esc, para não ficar com painel preso. *(FR-A1)*
- **US-1.3:** Como Helena, quero foco previsível ao abrir/fechar menus, para navegar com teclado. *(FR-A3, FR-A4)*

### Tema 2 — Header mobile (P0/P1)
- **US-2.1:** Como Ana em iPhone 13, quero que o header não esmague o título com botões, para ler logo o processo. *(FR-B1)*
- **US-2.2:** Como Pedro, quero que o link do tribunal funcione mesmo que apareça uma sigla nova, para não criar 404s. *(FR-B2)*
- **US-2.3:** Como dev, quero um `<ExternalLinkButton>` partilhado para uniformizar o botão "Ver original". *(FR-B3)*

### Tema 3 — Pro / não autenticado (P1)
- **US-3.1:** Como Manuel (não autenticado), quero saber que existe a funcionalidade "guardar nota" e como aceder. *(FR-C1)*
- **US-3.2:** Como Manuel autenticado mas free, quero saber que é uma feature Pro. *(FR-C2)*
- **US-3.3:** Como Ana, quero que a nota seja gravada enquanto escrevo, para não perder texto. *(FR-C3, FR-C4)*
- **US-3.4:** Como Helena, quero usar teclado para escolher a cor da nota. *(FR-C5)*

### Tema 4 — Acessibilidade visual (P1)
- **US-4.1:** Como Helena com baixa visão, quero ler todos os labels e metadata sem esforçar a vista. *(FR-D1)*
- **US-4.2:** Como Helena em dark mode, quero ver os descritores claramente. *(FR-D2)*
- **US-4.3:** Como Helena com leitor de ecrã, quero landmarks `<main>` e headings limpos de conteúdo decorativo. *(FR-D3, FR-D4)*
- **US-4.4:** Como Helena por teclado, quero ver focus em todos os controlos. *(FR-D5)*

### Tema 5 — Dados / SEO (P1)
- **US-5.1:** Como Pedro, quero que o JSON-LD sirva URLs absolutas para o Schema.org validar. *(FR-E1)*
- **US-5.2:** Como utilizador via Google, quero ver descrições cortadas com `…` no preview. *(FR-E2)*
- **US-5.3:** Como Ana, quero ver a legislação e jurisprudência citada como lista navegável, não muro de texto. *(FR-E3)*
- **US-5.4:** Como Ana em mobile, quero ver a citação cruzada legível mesmo com relatores de nome longo. *(FR-E4)*

### Tema 6 — Resíduos format-text (P1/P2)
- **US-6.1:** Como Pedro, quero que orfãos como `5.ª.`, `J.`, `45.º` não aparecem como parágrafos soltos. *(FR-F1, FR-F2)*
- **US-6.2:** Como Ana, quero que listas de identificação (`27. BB: …`) apareçam juntas com o conteúdo, não soltas. *(FR-F3)*
- **US-6.3:** Como Ana a ler o TC, quero parágrafos partidos em fim de período quando ficam muito longos. *(FR-F4)*

### Tema 7 — Tipografia / detalhes (P2)
- **US-7.1:** Como Ana, quero pré-visualizações de citações que não partam palavras a meio. *(FR-G1)*
- **US-7.2:** Como Ana em desktop largo, quero a página de texto integral usar mais espaço horizontal. *(FR-G2)*
- **US-7.3:** Como Ana num TC com 30 secções, quero um índice lateral. *(FR-G3)*
- **US-7.4:** Como Ana, quero que "voltar" me leve para a pesquisa, não para fora do site. *(FR-G4)*

---

## 7. Fora de Âmbito

- Redesenho visual (cores de marca, logo, tipografia base).
- Anotação inline sobre o texto (sublinhar/destacar parágrafos).
- Comparação lado-a-lado de acórdãos.
- Sumarização AI / busca semântica no texto.
- Internacionalização — UI mantém-se em PT.
- Mudanças à API ou ao schema da BD (a API expõe o que precisamos).
- Trabalho em outras páginas (`/search`, `/tribunal/*`, `/colecoes`) que partilham componentes — partilha um componente, fica para outra iteração.
- Print stylesheet — fora deste PRD.

---

## 8. Métricas de Sucesso

| Métrica | Baseline (2026-05-15) | Target pós-PRD |
|---|---|---|
| Lighthouse Performance (3 acórdãos) | **79–80** (avg ~79) | ≥ 90 |
| Lighthouse Accessibility | **96** | ≥ 95 ✓ |
| Lighthouse Best Practices | **96** | ≥ 95 ✓ |
| axe-core total violations (251818) | **11** (8 contrast + 3 landmark) | 0 |
| Pares texto/fundo a falhar WCAG AA | **8** (selectors em baseline-2026-05-15.md) | 0 |
| Parágrafos órfãos em 5 acórdãos de ref. | **18** de 1 210 (1.49%); 16 são `f) e`/`a) a` em 251818 | < 5 (manter <0.5%) |
| Notas Pro perdidas por close-tab (medido em prod logs) | desconhecido | 0 reportes em 30 dias |
| 404s a `/tribunal/<sigla>` em /logs | (a medir) | 0 |
| Bundle JS extra da página /acordao | +10.2 KB gzip (Radix Dialog — ADR-001) | ≤ +12 KB gzip ✓ |
| Mobile horizontal overflow em iPhone SE | resolvido (Stories 1.2/1.3) | não ✓ |

> Detalhe completo em [baseline-2026-05-15.md](baseline-2026-05-15.md).

Notas:
- Lighthouse corre em CI ou via `npm run build && npx unlighthouse --site http://localhost:3000` em uma run periódica.
- axe-core via `@axe-core/cli` num CI step ou manual numa sessão de teste.

---

## 9. Riscos e Mitigações

| Risco | Probab. | Impacto | Mitigação |
|---|---|---|---|
| **R1:** Bottom-sheet/Popover sem dependência cresce muito o componente e introduz a11y bugs próprios | Média | Médio | Avaliar Headless UI (Disclosure) ou Radix (`@radix-ui/react-popover`) — bundle delta medido antes de decidir; se > 5 KB gzip cair na vanilla. |
| **R2:** Auto-save com debounce dispara muitos POSTs e estoura rate-limit | Baixa | Médio | Debounce 1 s + cancel-on-pending; só envia se mudou desde último save. |
| **R3:** Mudar `text-neutral-400 → 500` afeta outras páginas (componentes partilhados) | Média | Baixo | Mudança via prop / classe em vez de variable global; reviw visual em /search e /colecoes antes de merge. |
| **R4:** Partir parágrafos longos do TC quebra parágrafos legítimos (over-split) | Média | Médio | Adicionar testes com snippets reais antes; manter heurística conservadora (só quebra com `\.[!?»”]\s+[A-Z]` E paragraph > 1500 chars E não dentro de `«»`). |
| **R5:** TOC à esquerda compete com leitura em viewports estreitos | Baixa | Baixo | Só renderizar em ≥lg (1024 px); fixed à esquerda do `<article>`, scroll spy via Intersection Observer. |
| **R6:** ARIA mal aplicado dá pior experiência a leitores de ecrã | Média | Médio | Testar com VoiceOver (macOS) antes de merge; manter padrões standard (Radix-style) em vez de inventar. |
| **R7:** `NEXT_PUBLIC_SITE_URL` em falta nos envs partidos por SSR | Baixa | Baixo | Default hardcoded `https://togga.pt` na função utilitária; só usa env se definida. |
| **R8:** `/api/auth/me` não expõe `plano` hoje — FR-C0 obriga mudança na API antes de Fase 2 | Alta | Alto | Confirmar campo no router `auth` da API; se ausente, story dedicada (US-0.3) na Fase 0 antes de Fase 2 arrancar. |

---

## 10. Roadmap de Fases

### Fase 0 — Baseline e preparação (½–1 dia, blocker para tudo)
- US-0.1 — fixtures dos 5 acórdãos de referência commitadas.
- US-0.2 — Lighthouse + axe-core + contagem de orfãos medidos e registados em §8.
- US-0.3 — `/api/auth/me` a devolver `plano`.
- **Saída:** baseline numérica registada; fixtures disponíveis; backend pronto para FR-C0..C2.

### Fase 1 — P0 + a11y básica (3-4 dias)
- US-1.1, US-1.2, US-1.3 — overlays usáveis (bottom-sheet, click-outside, Esc, focus management). *(FR-A1..A4)*
- US-2.1 — header mobile ícone-only. *(FR-B1)*
- US-4.3 — `<main>` landmark, separadores fora dos headings. *(FR-D3, FR-D4)*
- US-4.4 — focus ring visível. *(FR-D5)*
- **Saída:** página utilizável em iPhone 13 sem painéis presos; landmarks corretos.

### Fase 2 — Pro CTA + autosave + contraste (2-3 dias)
- US-3.1, US-3.2 — CTAs para anónimos / free. *(FR-C1, FR-C2)*
- US-3.3, US-3.4 — autosave debounce + a11y swatches. *(FR-C3..C5)*
- US-4.1, US-4.2 — contraste neutral-400/500 + dark descritores. *(FR-D1, FR-D2)*
- **Saída:** Pro features visíveis para todos; nota não perde texto; contraste WCAG AA.

### Fase 3 — Robustez de dados / SEO (1-2 dias)
- US-2.2, US-2.3 — tribunal slug map + ExternalLinkButton. *(FR-B2, FR-B3)*
- US-5.1, US-5.2 — JSON-LD absoluto + meta description com reticências. *(FR-E1, FR-E2)*
- US-5.3 — legislação/jurisprudência como lista. *(FR-E3)*
- US-5.4 — citações cruzadas mobile-friendly. *(FR-E4)*
- **Saída:** zero 404s previsíveis em tribunal; SEO correto; listas legíveis.

### Fase 4 — Format-text residuais (1-2 dias)
- US-6.1, US-6.2, US-6.3 — limpeza de orfãos + reabsorção de markers + split de mega-parágrafos. *(FR-F1..F4)*
- **Saída:** zero orfãos cosméticos nos 5 acórdãos de referência; nenhum parágrafo > 1500 chars.

### Fase 5 — Polimento P2 (1-2 dias, opcional)
- US-7.1, US-7.2, US-7.3, US-7.4 — break-words, max-w-4xl no `<article>`, TOC, back link safe. *(FR-G1..G4)*
- **Saída:** experiência desktop polida; navegação segura.

### Critérios de transição entre fases
- Cada fase fecha com:
  - testes existentes verdes,
  - testes novos relevantes adicionados,
  - smoke manual visual em 3 acórdãos diferentes (TC, TRP, STJ) em mobile + desktop,
  - PR merged em `main` (não acumular).

---

## 11. Notas

### Pontos da auditoria que **não** viraram requisitos

- TOC inteligente com persistência de scroll position — adiado, faz parte de Fase 5 mínima (sem persistência).
- Print stylesheet — sai de âmbito (utilizadores fazem screenshot ou usam Download PDF existente).
- Mudar de Tailwind para CSS modules — não. Stack mantém-se.
- Substituir `dangerouslySetInnerHTML` por parser real (mdast/react renderer) — adiado; mais complexo e bundle pesa mais.

### Dependências externas

- Decisão sobre lib de popovers (Radix vs Headless UI vs vanilla) — antes de iniciar Fase 1.
- `NEXT_PUBLIC_SITE_URL` em `.env` e em `docker-compose.prod.yml` — antes de Fase 3.
- Snapshot dos 5 acórdãos de referência guardado em `/tmp` ou commitado em `frontend/app/lib/__fixtures__/` para regressão local — antes de Fase 4.

### Ficheiros que serão tocados (preview, não-exaustivo)

| Tema | Ficheiro |
|---|---|
| Overlays + a11y | `frontend/app/components/cite-button.tsx` |
| Overlays + a11y | `frontend/app/components/download-button.tsx` |
| Overlays + a11y | `frontend/app/components/save-to-collection.tsx` |
| Página | `frontend/app/acordao/[id]/page.tsx` |
| Nota | `frontend/app/components/note-editor.tsx` |
| Descritor | `frontend/app/components/descritor-badge.tsx` |
| Citações | `frontend/app/components/citacoes-cruzadas.tsx` |
| Back link | `frontend/app/components/back-to-search-link.tsx` |
| Format-text | `frontend/app/lib/format-text.ts` |
| Tests | `frontend/app/lib/format-text.test.ts` |
| Util novo | `frontend/app/lib/tribunal-slug.ts` (novo) |
| Util novo | `frontend/app/lib/site-url.ts` (novo) |
| Componente novo | `frontend/app/components/external-link-button.tsx` (novo) |
| Componente novo | `frontend/app/components/upgrade-cta.tsx` (novo) |
| Fixtures | `frontend/app/lib/__fixtures__/*.txt` (novos, 5 ficheiros) |
| Env | `.env` / `docker-compose.prod.yml` (adicionar `NEXT_PUBLIC_SITE_URL`) |

---

## Glossário

Termos usados consistentemente neste PRD:

- **Overlay** — nome genérico para os componentes Cite/Save/Download quando abertos.
- **Popover** — forma do overlay em **desktop** (≥sm, ≥640 px) — ancorado ao trigger.
- **Bottom-sheet** — forma do overlay em **mobile** (<sm, <640 px) — ancorado ao fundo do viewport com overlay semi-transparente.
- **Trigger** — botão que abre/fecha um overlay.
- **CTA** — call-to-action (botão/link visível que convida a uma ação).
- **Pro / Free / Anónimo** — três estados de utilizador:
  - Anónimo = sem sessão (401 do `/auth/me`)
  - Free = autenticado, `plano == "free"`
  - Pro = autenticado, `plano == "pro" | "admin"`
- **A11y** — accessibility (WCAG 2.1 AA salvo indicação contrária).
- **Acórdão de referência** — um dos 5 IDs fixados para regressão visual: 251818 (TC), 251380 (TRP), 245273 (STJ), 245268 (STJ), 6496 (TRC).

Termos depreciados (não usar): "menu", "painel", "dropdown" — sempre usar **overlay** + qualificador.

---

## Próximos passos

1. Validar este PRD com PO (Pedro). Iterar via `phoenix-edit-prd` se necessário.
2. Decidir lib de overlays (Radix vs Headless UI vs vanilla) — bloqueia Fase 1.
3. Quando aprovado, correr `phoenix-validate-prd` para sanity check.
4. Avançar para `phoenix-create-epics-and-stories` (skip architecture — impacto arquitetónico é nulo; tudo é trabalho táctico no frontend).
