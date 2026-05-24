# Togga — Launch Readiness Checklist

> Tudo o que falta para sair de beta privado e começar a cobrar.
> Documento para discussão Pedro + Mariana, decisão antes de implementação.

**Data:** 2026-05-22
**Estado:** Beta privado, 12 users, 411k acórdãos
**Decisões pendentes:** marcado com 🟡

---

## Resumo executivo

| Bloco | Estado |
|---|---|
| Produto técnico | ✅ Pronto |
| Email + verificação | ✅ Pronto |
| Compliance RGPD (drafts) | ⚠️ NIF/endereço falta + advogado |
| Pricing | ❌ Não decidido |
| Stripe production | ❌ Config falta |
| Estatuto fiscal | ❌ Não decidido |
| Banking | ❌ Não setup |
| Landing page Pro | ⚠️ Existe sem pricing real |
| Welcome flow Pro | ❌ Não existe |

**Realistic timeline para 1ª venda**: ~2-4 semanas dependendo de
estatuto fiscal e advogado.

---

## 1. Bloqueantes hard (não vende sem isto)

### 1.1 🟡 Pricing — DECIDIR

Sem isto nada avança. Comparação de mercado PT:

| Plataforma | Mensal | Anual | Notas |
|---|---:|---:|---|
| jurisprudencia.pt | €19.99 | €179 (€14.92/mês) | Concorrente direto |
| Acórdãos+ (juris.stj.pt) | gratuito | gratuito | Mas UX pior |
| Lexlink Pro | €350-700/mês | — | Enterprise, não comparable |

**Recomendação inicial** (debater com Mariana):
- **Mensal: €9.90 - €12.90**
- **Anual: €99 - €129** (desconto ~17%)

Considerações:
- Lowball para acelerar adopção em beta-launch (€9.90 mensal, €99 anual)
- Premium para sinalizar quality (€14.90 / €149)
- Free trial 7 dias vs pago direto

**Action**: Mariana + Pedro decidem entre 2 opções de pricing.

### 1.2 🟡 Estatuto fiscal — DECIDIR + REGISTAR

Vendes como:

**A) Particular com recibos verdes (mais simples)**
- Sem registo empresa
- Isento IVA até €15k/ano (regime art. 53.º)
- Acima de €15k: regista IVA → 23% sobre PT, intra-UE com reverse charge
- Facturas via Portal AT
- Pago como rendimento da categoria B no IRS
- Custo: 0 setup, ~1h/mês admin

**B) ENI (Empresário em Nome Individual)**
- Registo simples mas distingue de pessoa singular
- Mesma fiscalidade da A inicialmente
- Mais credibilidade B2B

**C) Sociedade Lda**
- Capital social mínimo €1 + registo
- IVA + IES anual + contabilista certificado obrigatório
- IRC sobre lucros (21% PT)
- Custo: ~€500 setup + €100-150/mês contabilista
- Recomendado se planeas captar investimento ou separação total

**Recomendação inicial** para Togga:
- **Começar como (A) particular recibos verdes** — Lean, mínimo overhead.
- Migrar para (C) Lda quando atingir ~€1k MRR ou quando captar 1º investimento.

**Action**: decidir A/B/C. Se A ou B, registar IRS categoria B (ou actualizar registo existente) + activar regime IVA correcto.

### 1.3 🟡 NIF + endereço sede — PREENCHER

Substituir `[TODO — preencher]` em:
- `frontend/app/privacidade/page.tsx`
- `frontend/app/termos/page.tsx`

Precisa:
- NIF (do estatuto escolhido em 1.2)
- Endereço fiscal

### 1.4 🟡 Banking — IBAN para Stripe

Stripe paga subscriptions para IBAN PT. Precisa:
- Conta bancária PT (já tens provavelmente)
- IBAN
- Verificação de identidade no Stripe (KYC)

### 1.5 ⚠️ Revisão termos por advogado

Drafts feitos hoje baseados em best practices + RGPD/PT laws, mas:
- **Recomendação forte** revisão antes de cobrar — protecção legal
- Custo típico: €200-500 revisão pontual
- Foco: limitação de responsabilidade, livre resolução, propriedade
  intelectual, GDPR sub-processors, foro

**Alternativa low-cost**: aceitar risco no pré-launch (drafts são
RGPD-correctos), validar depois com advogado quando atingir scale.

### 1.6 ⚠️ Stripe production setup

Já temos o código (`api/routers/payments.py` + `services/payment_service.py`),
falta config:

- [ ] `STRIPE_SECRET_KEY` em produção (key `sk_live_...`, não `sk_test_...`)
- [ ] `STRIPE_PRICE_MENSAL` (id do price mensal criado no Stripe dashboard)
- [ ] `STRIPE_PRICE_ANUAL` (id do price anual)
- [ ] `STRIPE_WEBHOOK_SECRET` (do endpoint webhook em produção)
- [ ] Stripe Tax — activar para IVA automático PT (opcional mas recomendado)
- [ ] Customer Portal — activar no Stripe dashboard (gestão self-service de subscrições)
- [ ] Remover `BETA_MODE=1` ou mudar para 0 quando ready

---

## 2. Importantes mas not bloqueantes (lança e adiciona depois)

### 2.1 Welcome email pós-Pro
Quando webhook `checkout.session.completed` dispara → enviar email
"Bem-vindo ao Pro". Vale ouro retention. ~1h work.

### 2.2 Customer portal link no `/pro/settings`
Botão "Gerir subscrição" abre Stripe Customer Portal URL (~30min).

### 2.3 `/pro` landing actualizada
Adicionar:
- Pricing visível (após decisão 1.1)
- Tabela comparativa Free vs Pro
- FAQ "Como cancelo?" (1 click portal)
- Social proof / testemunhos (quando tiver)

### 2.4 FAQs Pro actualizadas
`/faqs` adicionar secções:
- Quanto custa?
- Como cancelo?
- Posso voltar a Free? (sim, downgrade automático no fim do período)
- Recibos / faturas?
- Pagamento mensal vs anual?

### 2.5 Pre-renewal warning email
7 dias antes da renovação → "A tua subscrição renova em X dias por €Y".
Reduz churn por surpresa.

### 2.6 "Subscrição cancelada" email
Confirma + retém: "Pena vermos-te ir. Acesso Pro até DD/MM/AAAA. Razão?"

---

## 3. Quick wins (1h cada)

- [ ] Welcome email pós-Pro (com onboarding tip: "Cria o teu 1º alerta")
- [ ] Help mailto visível em `/pro`
- [ ] Tooltip "Pesquisas ilimitadas com Pro" nos search rate limits
- [ ] Banner "Apoia o desenvolvimento" no footer (CTA Pro discreto)

---

## 4. Decisões a tomar com Mariana

### 4.1 Pricing
- [ ] Mensal: €______
- [ ] Anual: €______
- [ ] Free trial: sim / não. Se sim: quantos dias?

### 4.2 Estatuto fiscal
- [ ] Particular recibos verdes / ENI / Sociedade Lda
- [ ] Quem trata fiscal? Pedro / Mariana / contabilista externo
- [ ] Já tens NIF empresa ou usar NIF pessoal?

### 4.3 Limites Pro
Actualmente código diz:
- 10 alertas / Pro user
- Pesquisas ilimitadas para Pro

- [ ] Aceitar estes limites ou mudar?
- [ ] Outros limites a impor? (notas, coleções, exports/dia)

### 4.4 Refund policy
Decreto-Lei 24/2014 já dá direito de livre resolução 14 dias.

- [ ] Aceitar este mínimo legal?
- [ ] Política mais generosa (e.g. 30 dias money-back guarantee)?

### 4.5 Suporte
- [ ] Email principal: `togga.law@gmail.com`? Outro? `suporte@togga.pt`?
- [ ] SLA de resposta? (e.g. 24h business days)
- [ ] Knowledge base / FAQs estendidas como deflection?

### 4.6 Branding pós-launch
- [ ] Logo definitivo (actual é texto)?
- [ ] Tagline para marketing?
- [ ] Cores ajustadas (actual é minimal greyscale)?

### 4.7 Marketing / canal de aquisição
- [ ] LinkedIn (advogados PT)?
- [ ] Anúncios Google Ads (queries "jurisprudência STJ")?
- [ ] Parceria com faculdades / ordens?
- [ ] Email outreach a escritórios?

---

## 5. Timeline realista

**Semana 1** (decisão + setup técnico):
- Dia 1-2: Pedro + Mariana decidem secção 4 toda
- Dia 3: registo fiscal + IBAN no Stripe
- Dia 4: Stripe price IDs + customer portal + tax config
- Dia 5: NIF+endereço nos termos, remove BETA_MODE em staging

**Semana 2** (smoke test + revisão legal):
- Dia 1-3: revisão por advogado (paralelo)
- Dia 4-5: smoke test full flow (criar conta → comprar → cancelar)

**Semana 3** (launch interno):
- Convidar 10-20 advogados conhecidos para testar com pagamento real
- Iterar com feedback

**Semana 4** (launch público):
- Anúncio em canais escolhidos
- Monitorizar admin dashboard / Stripe Sigma

---

## 6. Métricas para acompanhar pós-launch

Já estão no admin dashboard (built hoje):
- Total users · % active 7d · Pro features count
- Funnel: signups → verified → 1ª acção → paid
- Users table com last login + uso

**Adicionar pós-launch**:
- MRR (já existe, será real)
- Churn rate mensal
- Conversion rate signup → Pro
- Cost per acquisition (CAC)

---

## 7. Riscos identificados

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| Multa CNPD por privacy gap | Baixa-média | Alto | Revisão advogado + manter Cookie Policy actual |
| Stripe rejeita PT account | Baixa | Médio | KYC limpo, registo fiscal valid |
| 0 sales primeiro mês | Média | Médio | Beta convites pré-launch + iterar pricing |
| DGSI bloqueia crawler | Baixa | Alto | Atualmente OK, monitorar rate limits |
| User reclama RGPD | Baixa | Médio | Drafts compliant, advogado valida |
| Email deliverability (spam) | Baixa | Médio | DKIM/SPF OK, monitorar Resend metrics |

---

## 8. Próximos passos concretos

**Esta semana**:
1. Marcar reunião Pedro + Mariana para decidir secção 4 inteira
2. Pedro investiga estatuto fiscal recibos verdes vs Lda
3. Pedro abre conta Stripe em modo live + KYC
4. Claude espera input pricing para implementar config + UX

**Próxima semana**:
1. Implementar Stripe config (~half day)
2. Welcome email pós-Pro (~1h)
3. /pro landing com pricing real (~1h)
4. Revisão advogado em paralelo

**Semana 3**:
1. Smoke test e2e
2. Beta launch convidando network
3. Iterate

---

## Apêndice — Status hoje 22/05

### O que já está ✅
- Crawler funcional (411k acórdãos, 100% coverage DGSI)
- Search funcional
- Auth completo (login, register, forgot, reset, verify email, welcome email)
- Pro features scaffolded (alertas funcionais, notas, coleções, histórico)
- Stripe payments **código** completo (só falta config)
- Compliance RGPD draft (políticas published, falta NIF + advogado)
- Admin dashboard com métricas accionáveis
- Cron jobs operacionais (overnight, daily-update, alertas digest, etc)

### O que falta operacional (não-launch)
- Decreto-Lei 25/2025 ou novidades regulatórias (revisitar regularmente)
- **Backup off-site** (actualmente só local — risco se VPS morrer):
  - Opção recomendada: Hetzner Storage Box €4/mês 1TB
  - Tools: rclone sync `/var/backups/togga` → storage box nightly
  - Alternativas: AWS S3 Glacier ($0.004/GB), Backblaze B2 ($0.005/GB)
  - **Status (2026-05-24)**: deferred por Pedro. Revisitar quando crescer (>50 users ou pré-launch público)
- Disaster recovery plan documentado
- Tier retention (daily 7d + weekly 4w + monthly 12m) — adia para >50 users

---

**Documento gerado por Claude para Pedro Leite, 2026-05-22.**
**Para impressão e discussão com Mariana antes de avançar.**
