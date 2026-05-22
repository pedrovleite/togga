# PRD — Compliance Legal RGPD/PT (Privacidade, Termos, Cookies)

> Audit pós-abertura de signup público (PR #161) descobriu **zero
> compliance docs**. Crítico em RGPD (multas até €20M / 4% revenue) e
> obrigatório antes de qualquer marketing ou expansão.

**Versão:** 1.0
**Data:** 2026-05-22
**Autor:** Pedro (Product Owner) + Claude
**Estado:** Draft

---

## 1. Problema

Audit hoje:

| Compliance | Estado |
|---|---|
| Política de Privacidade | ❌ |
| Termos e Condições | ❌ |
| Política de Cookies | ❌ |
| Cookie consent banner | ✅ não necessário (zero tracking cookies) |
| Checkbox aceitar termos no signup | ❌ |
| Footer com links legais | ❌ |

Hoje fizemos signup público. Risco regulatório imediato:
- CNPD pode investigar (Lei 58/2019, RGPD art. 13)
- Multas RGPD (até €20M / 4%)
- ASAE (Decreto-Lei 24/2014 consumer protection PT)
- Lei 41/2004 ePrivacy (cookies law PT) — não aplica porque só temos cookies essenciais

## 2. Cookies actuais

Inspecção do código:
- `session_token` (HttpOnly auth cookie) → **estritamente necessário**, isento de consent (Art. 5.3 ePrivacy Directive + Lei 41/2004)
- `localStorage.theme` → não é cookie, não conta para ePrivacy
- **Zero analytics** (sem GTM/GA/Plausible/Posthog)
- **Zero tracking** terceiros

Conclusão: **não precisa cookie consent banner**. Só precisa política descritiva.

## 3. Sub-processors / data flow

| Processor | Localização | Dados | Salvaguardas |
|---|---|---|---|
| Hetzner Online GmbH | Alemanha (DE) | Hosting servidor (DB, API, frontend) | Adequado RGPD (EU) |
| Stripe Payments Europe Ltd | Irlanda (IE) | Processamento de pagamentos (Pro) | DPA + EU adequacy |
| Resend, Inc. | USA | Envio de emails transacionais (welcome, password reset, alertas digest) | Standard Contractual Clauses (SCC) |
| DGSI (origem dos acórdãos) | PT | Acórdãos públicos (não são dados pessoais nossos) | N/A — dados públicos por lei |

## 4. Objetivos

- **OBJ-1**: 3 docs legais (Privacy, Terms, Cookies) em /privacidade, /termos, /cookies
- **OBJ-2**: Footer com links visíveis
- **OBJ-3**: Checkbox obrigatório no signup "Li e aceito"
- **OBJ-4**: Conteúdo RGPD-compliant + Lei 58/2019 PT + DL 24/2014 (livre resolução 14d)
- **OBJ-5**: Placeholders para NIF/endereço — Pedro preenche

## 5. Requisitos Funcionais

### 5.1 Pages
- **FR-A1**: `/privacidade` — Política de Privacidade (RGPD art. 13 informação)
- **FR-A2**: `/termos` — Termos e Condições (DL 24/2014 + serviço SaaS)
- **FR-A3**: `/cookies` — Política de Cookies (descritiva, sem banner)

### 5.2 Footer
- **FR-B1**: Footer mostra "Privacidade · Termos · Cookies" entre os existing links

### 5.3 Signup
- **FR-C1**: `/auth/register` — checkbox "Li e aceito os [Termos] e [Política de Privacidade]" (obrigatório, links para os docs)
- **FR-C2**: Submit button desactivado até checkbox marcado

### 5.4 Email digest
- **FR-D1**: Email template do worker `check_alertas.py` adiciona link "Política de Privacidade" no footer (paralelo ao unsubscribe link)
- **FR-D2**: Email welcome também referencia os docs

### 5.5 Identificação
- **FR-E1**: Identificação do responsável (Togga, NIF, endereço, email) em todos os 3 docs
- **FR-E2**: Email DPO/contacto privacidade (mesmo email do operador por enquanto): privacidade@togga.pt OU togga.law@gmail.com (Pedro decide)

## 6. Conteúdo

### Política de Privacidade — secções
1. Quem somos (responsável pelo tratamento)
2. Que dados recolhemos (categorias detalhadas)
3. Para que tratamos (finalidades + bases legais)
4. Com quem partilhamos (sub-processors lista)
5. Transferências internacionais (Resend USA com SCC)
6. Quanto tempo conservamos
7. Os seus direitos (RGPD art. 15-22)
8. Como exercer (canal + prazos)
9. Reclamação à CNPD
10. Decisões automatizadas (não usamos)
11. Alterações à política
12. Contactos

### Termos e Condições — secções
1. Identificação
2. Aceitação
3. Descrição do serviço
4. Registo e conta
5. Conteúdos (acórdãos públicos)
6. Funcionalidades Pro
7. Pagamentos (Stripe)
8. Direito de livre resolução (DL 24/2014 — 14 dias)
9. Cancelamento e renovação
10. Suspensão e cessação
11. Propriedade intelectual
12. Limitação de responsabilidade
13. Privacidade (link)
14. Alterações aos termos
15. Lei aplicável e jurisdição (PT)
16. Contactos

### Política de Cookies — secções
1. O que são cookies
2. Cookies que usamos (apenas session_token essencial)
3. LocalStorage (theme)
4. Sem tracking de terceiros
5. Como gerir no browser
6. Contactos

## 7. Não-objetivos

- Cookie consent banner (não há tracking cookies)
- Multi-idioma (PT only por agora)
- Banner GDPR rights na sidebar
- Versioning histórico das políticas (só "Última atualização: 2026-05-22")
- Tradução das políticas para inglês

## 8. Critérios de aceitação

- [ ] Anonymous user acede `/privacidade`, `/termos`, `/cookies` sem auth
- [ ] Footer mostra os 3 links
- [ ] `/auth/register` tem checkbox obrigatório com links para `/termos` e `/privacidade`
- [ ] Submit register sem checkbox → erro "Aceita os termos para continuar"
- [ ] Email welcome contém link "Política de Privacidade"
- [ ] Email digest alertas tem link "Política de Privacidade" no footer
- [ ] Pedro preenche NIF/endereço (TODO marcado no doc)

## 9. Disclaimer

Conteúdo gerado com base em best practices RGPD + Lei 58/2019 + DL 24/2014 + Lei 41/2004 + orientações CNPD. **Recomendação forte**: revisão por advogado especializado em direito digital antes de remover beta_mode (i.e. antes de marketing público + payments live).
