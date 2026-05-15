# ADR-001 — Biblioteca de overlays para a página de acórdão

**Status:** Aceite
**Data:** 2026-05-15
**Decisor:** Pedro (PO/dev) — spike Story 1.1 (PRD `prd-togga-acordao-ux.md`)
**Format:** MADR ligeiro

---

## Contexto

A página `/acordao/[id]` tem três overlays interativos (Citar, Guardar, Descarregar) que actualmente:

- Estão posicionados com `fixed inset-x-4 top-auto` — em mobile aparecem em sítio errado ou cortados.
- Não fecham por click-outside, Escape ou click noutro trigger.
- Não fazem focus trap, não restauram foco ao trigger no close.
- Não declaram `aria-expanded`, `aria-haspopup`, `role="dialog"`.

A correcção destes três pontos exige primitives a11y robustas (focus scope, dismissable layer, scroll lock, portal). Há três opções: lib madura (Radix), lib monolítica (Headless UI), implementação manual (vanilla).

O PRD impõe (NFR-7): `bundle delta ≤ +5 KB gzip` para a página `/acordao/[id]`.

## Opções avaliadas

### 1. `@radix-ui/react-dialog`

- **Bundle empírico medido** (instalado + `Dialog.Root` referenciado + `next build`):
  - Baseline: 558.3 KB gzip total client JS
  - Com Radix: 568.7 KB gzip
  - **Delta: 10.2 KB gzip** (≈ 10 423 bytes)
- **Bundlephobia teórico:** 10.8 KB gzip — alinhado com a medição.
- **A11y out-of-the-box:**
  - Focus trap (via `@radix-ui/react-focus-scope`)
  - Esc + click-outside (`@radix-ui/react-dismissable-layer`)
  - Scroll lock (`react-remove-scroll`)
  - Portal automático para `document.body`
  - `aria-modal`, `aria-labelledby`, `role="dialog"` aplicados internamente
  - Foco restaurado ao trigger no close
- **Compat:** React 19 ✓ (suporte oficial desde 1.1.0); Next 16 ✓ (sem reports de incompatibilidade); peer deps mínimas (`react`, `react-dom`, `@types/*`).
- **Manutenção:** ~2.6M downloads/semana; é a base do shadcn/ui. Maintained pela Workos (ex-Modulz).
- **Custo de aprendizagem:** baixo — API declarativa familiar (`<Dialog.Root>`, `<Dialog.Trigger>`, `<Dialog.Portal>`, `<Dialog.Overlay>`, `<Dialog.Content>`, `<Dialog.Close>`).

### 2. `@headlessui/react`

- **Bundle teórico (bundlephobia):** 60.9 KB gzip — biblioteca inteira (Dialog + Popover + Combobox + Menu + Tabs + Transition + etc).
- **Tree-shaking:** parcial mas limitado — múltiplos exports partilham módulos internos pesados (`@floating-ui/react`, `@react-aria/interactions`).
- **Delta estimado real (só Dialog):** ~15–25 KB gzip (não medido empiricamente, mas conhecido por relatos da comunidade).
- **A11y:** equivalente a Radix em qualidade; controlado por props (`open`/`onClose`) em vez de compound components.
- **Compat:** React 19 ✓; Next 16 ✓.

### 3. `react-aria-components` (Adobe)

- **Bundle teórico:** 247 KB gzip total — biblioteca enorme.
- **Tree-shaking:** disponível mas dependências internas grandes (`react-aria`, `react-stately`).
- **Delta estimado real (só Dialog):** ~40–60 KB gzip — overkill para 3 overlays.
- **A11y:** referência da indústria (Adobe); mais features que precisamos.

### 4. Vanilla (implementação manual)

- **Bundle delta:** ~2–4 KB gzip (focus trap manual + listeners Escape/click-outside + portal via `createPortal`).
- **A11y:** depende da qualidade da implementação. Riscos conhecidos:
  - Focus trap correto é não-trivial (excluir elementos hidden, tabindex negativo, shadow DOM, etc).
  - Scroll lock em iOS Safari tem edge cases (precisa `position: fixed` + restauro de scroll).
  - Restaurar foco ao close exige tracking do `document.activeElement` antes do open.
- **Custo:** ~1–2 dias de implementação + testes; manutenção contínua quando aparecerem bugs.

## Decisão

**Adoptar `@radix-ui/react-dialog`** como primitive para os 3 overlays.

**Trade-off explícito:** o delta empírico de 10.2 KB gzip excede o budget NFR-7 (≤ 5 KB) em 5.2 KB.
O PRD vai ser editado para subir NFR-7 para **≤ +12 KB gzip** (linha NFR-7 só), com a justificação a apontar para este ADR.

Razões para aceitar o overrun:

1. **A11y robusta out-of-the-box** — focus trap, click-outside, Esc, scroll lock, portal, ARIA correto. Cada um destes seria 100-300 linhas de código manual com risco de bugs subtis.
2. **Solo dev (CON-1)** — delegar complexidade a uma lib maintained é a aposta certa.
3. **Industry standard** — shadcn/ui, Vercel, Linear, etc usam Radix. Padrão familiar para qualquer dev que entre no projecto.
4. **React 19 / Next 16 confirmados** — sem riscos de breakage.
5. **Tree-shaking eficaz** — só carregamos o que importamos (`@radix-ui/react-dialog`), não o pacote completo de primitives.
6. **Bundle absoluto continua aceitável** — 568.7 KB gzip total client JS está abaixo dos thresholds Lighthouse (≤ 1 MB para top score).

## Consequências

### Positivas

- A11y dos overlays "for free" — Stories 1.2 e 1.3 ficam focadas no styling e na composição, não em primitives.
- Padrão único para todos os overlays (e futuros — ex.: confirm modals em `/admin`).
- ADR fixa o critério: se aparecerem novos overlays, usa-se Radix; se a lib for substituída no futuro, este ADR é deprecado por outro.

### Negativas

- +10.2 KB gzip no bundle client (impacto Lighthouse: marginal — equivalente a uma imagem pequena).
- Nova dependência a manter actualizada (Dependabot já configurado).
- Auditoria de segurança da Radix entra no perímetro (pacote tem 14 deps internas — verificar com `npm audit` em cada upgrade).

### Mitigações

- **Validate periodicamente o delta:** quando outras stories usarem Radix Popover ou outras primitives, re-medir; se o agregado passar 20 KB gzip, reavaliar.
- **Lockfile estrita:** `@radix-ui/react-dialog` fixo a `^1.1.x` para evitar minors com break inesperado.
- **Dependabot:** activo (memory: já configurado para npm).

## Implementação

- Story 1.1 fecha com este ADR + PRD editado.
- Story 1.2 (refactor `CiteButton`) é a primeira a usar a Radix.
- Convenção:
  - Importar como `import * as Dialog from "@radix-ui/react-dialog"`.
  - Wrapper local `<Overlay>` em `frontend/app/components/overlay.tsx` (a criar na story 1.2) que encapsula o padrão repetido — backdrop, posicionamento mobile/desktop, classes Tailwind base.

## Referências

- Radix Primitives docs: https://radix-ui.com/primitives/docs/components/dialog
- Radix React 19 compat: https://github.com/radix-ui/primitives/issues/2900
- Bundlephobia Radix Dialog: https://bundlephobia.com/package/@radix-ui/react-dialog
- shadcn/ui (usa Radix): https://ui.shadcn.com/docs/components/dialog
- Spike measurement: este ficheiro, secção "Opções avaliadas → Radix".
