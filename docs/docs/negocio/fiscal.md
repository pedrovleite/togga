---
sidebar_position: 3
title: Enquadramento Fiscal
---

# Enquadramento Fiscal — Togga

Documento para partilhar com o contabilista. Resume todas as hipoteses, cenarios fiscais e decisoes para o lancamento do Togga.

**Data:** 2026-04-14
**Situacao atual da titular (Mariana):**
- Advogada em nome individual (recibos verdes)
- Faturacao: 1.950€/mes + IVA (~23.400€/ano brutos)
- Ja ultrapassou o limite do artigo 53.o CIVA — cobra IVA 23%
- Ja desconta Seguranca Social

**Situacao do Pedro:**
- Trabalhador na KPMG — nao pode ser titular de negocio
- Nao aparece em nenhum registo oficial do Togga
- Desenvolve o produto no tempo pessoal, sem remuneracao

---

## 1. O que e o Togga

SaaS (Software as a Service) de pesquisa de jurisprudencia portuguesa. Subscricao mensal/anual via Stripe.

- **Preco Pro:** 3.90€/mes ou 39€/ano
- **Preco Fundador (lancamento):** 29€/ano (price lock vitalicio, cap 100 pessoas)
- **Preco Estudante:** 1.50€/mes ou 15€/ano (fase futura)
- **Preco Equipa:** 3.50€/user/mes (fase futura)
- **Pagamentos:** via Stripe (cartao de credito/debito)
- **Custos fixos:** ~5-13€/mes (servidor + dominio)
- **40 subscritores garantidos no dia 1** (escritorio da Mariana + rede proxima)

---

## 2. Hipotese A — Recibos Verdes (nome individual da Mariana)

A forma mais simples de comecar. Sem custos de constituicao.

### Como funciona

- Mariana adiciona CAE secundario (62010 ou 63110) a atividade existente
- Emite faturas via software certificado (InvoiceXpress ~10€/mes) ligado ao Stripe
- Faturas emitidas automaticamente a cada pagamento
- Rendimento do Togga soma ao rendimento de advocacia na categoria B

### Regime de IVA

Mariana ja cobra IVA (ultrapassou art. 53.o). O Togga fica no mesmo regime:
- Preco ao cliente: 3.90€ (IVA incluido) = 3.17€ + 0.73€ IVA
- IVA entregue ao Estado trimestralmente

### Tributacao IRS

Rendimento coletavel = 75% do faturado (coeficiente 0.75 para servicos, sem contabilidade organizada)

| Rendimento total anual | Escalao marginal IRS |
|---|---|
| 23.400€ (so advocacia) | ~28.5% |
| 29.400€ (+500€/mes Togga) | ~35% |
| 35.400€ (+1.000€/mes Togga) | ~37% |
| 47.400€ (+2.000€/mes Togga) | ~45% |

### Seguranca Social

- Ja desconta pela advocacia
- Rendimento do Togga entra no calculo do proximo ano
- Taxa: 21.4% sobre 70% do rendimento relevante
- Incide sobre o total (advocacia + Togga)

### Vantagens

- Zero custos de constituicao
- Sem contabilista obrigatorio
- InvoiceXpress automatiza faturas (~10€/mes)
- Simples de gerir

### Desvantagens

- Rendimento do Togga e tributado a taxa marginal alta (35-45%)
- Seguranca Social sobe proporcionalmente
- Sem separacao entre patrimonio pessoal e da empresa

---

## 3. Hipotese B — Sociedade Unipessoal Lda (RECOMENDADA)

Empresa separada, com personalidade juridica propria. **Decisao: abrir no dia 0, com 40 subscritores garantidos no lancamento.**

### Constituicao

- Custo: ~300€ (Empresa na Hora ou Empresa Online)
- Capital social: 1€ (minimo legal)
- Socia unica e gerente: Mariana
- Objeto social: desenvolvimento e comercializacao de software / servicos informaticos
- TOC/Contabilista: obrigatorio (~50-70€/mes)

### Regime de IRC

| Materia coletavel | Taxa IRC |
|---|---|
| Primeiros 25.000€ | 17% (taxa reduzida PME) |
| Acima de 25.000€ | 21% |

### Impacto na vida fiscal da Mariana: ZERO

**A Unipessoal e uma entidade separada da Mariana.** Tem NIF proprio, contas proprias.

| Situacao | Efeito no IRS da Mariana |
|---|---|
| Dinheiro entra na empresa | 0€ — nao aparece no IRS dela |
| Empresa paga IRC 17% | E a empresa que paga, nao ela |
| Empresa compra portatil | 0€ — e custo da empresa |
| Empresa paga servidor | 0€ — e custo da empresa |
| Mariana nao tira salario | 0€ — nada muda na vida fiscal dela |
| **Advocacia dela** | **Continua exactamente igual** |

**A advocacia da Mariana continua como esta.** Fatura 1.950€+IVA/mes, declara IRS normalmente, paga SS normalmente. O Togga e um "cofre" separado.

### Como a Mariana recebe dinheiro da empresa

**So quando quiser. Nao e obrigada a tirar salario.**

Como ja desconta SS pela advocacia, pode atribuir-se 0€ de remuneracao como gerente.

| Forma de retirar | Imposto | Soma ao IRS? | SS? |
|---|---|---|---|
| **Distribuicao de lucros** | 28% taxa liberatoria | **Nao** | **Nao** |
| Salario de gerente | IRS progressivo (35-45%) | Sim | Sim (dupla) |

**Recomendacao: nunca atribuir salario. So distribuir lucros quando precisar a 28% taxa liberatoria.**

### Fluxo do dinheiro

```
Clientes pagam 3.90€
       ↓
Empresa Togga Lda (NIF proprio)
       ↓
Paga IVA 23% ao Estado
Paga Stripe 1.4% + 0.25€
Paga custos (servidor, contabilista, software)
       ↓
Lucro → IRC 17%
       ↓
Dinheiro fica na empresa
(reinveste, compra coisas, acumula)
       ↓
Quando a Mariana quiser retirar:
→ Distribuicao de lucros → 28% taxa liberatoria
→ NAO soma ao IRS da advocacia
→ NAO paga SS
```

### Pior cenario

A empresa da prejuizo (mais custos que receita). O que acontece a Mariana? **Nada.** O prejuizo e da empresa, nao dela. A responsabilidade e limitada ao capital social (1€). Por isso se chama sociedade de responsabilidade **limitada**.

---

## 4. Despesas dedutiveis na Unipessoal

Tudo o que for custo da empresa reduz o lucro e portanto reduz o IRC. Comprar pela empresa tem ~17% de "desconto" fiscal.

### 100% dedutivel (sem questoes)

| Custo | Exemplo |
|---|---|
| Servidor/hosting | Hetzner, AWS |
| Dominio | togga.pt |
| Software | InvoiceXpress, Stripe fees, Resend, GitHub |
| Ferramentas dev | JetBrains, Cursor, Claude Pro |
| Formacao | Cursos, conferencias, livros tecnicos |
| Contabilista | Honorarios mensais |
| Marketing | Ads, design, conferencias juridicas |
| Material informatico | Portatil, monitor, teclado, rato |

### Parcialmente dedutivel (com justificacao)

| Custo | Regra |
|---|---|
| Refeicoes | 50% dedutivel, em contexto profissional |
| Combustivel/viagens | Se justificado (reunioes, conferencias) |
| Telemovel | % de uso profissional (ex: 50%) |
| Internet de casa | % de uso profissional (ex: 50%) |
| Eletricidade | % se trabalha a partir de casa |

### Exemplo pratico

Portatil de 1.200€ comprado pela empresa:

| | Sem empresa | Com empresa |
|---|---|---|
| Custo real | 1.200€ do bolso | 1.200€ da empresa |
| Efeito fiscal | Zero | -204€ de IRC (17%) |
| **Custo efetivo** | **1.200€** | **~996€** |

A empresa pode tambem reembolsar custos ja existentes (internet, telemovel) como despesa profissional, desde que justificados.

---

## 5. Cenario de lancamento — dia 0 com Unipessoal

Com 40 subscritores anuais a 29€ (preco fundador) no mes 1:

| | Valor |
|---|---|
| 40 x 29€ | 1.160€ receita imediata |
| Stripe fees (~8.5%) | -99€ |
| IVA 23% | -217€ |
| **Liquido dia 1** | **~844€** |
| Constituicao Lda | -301€ |
| Abertura conta CGD (saldo minimo, nao e custo) | -500€ |
| Contabilista (1o mes) | -60€ |
| Infra + banco (1o mes) | -23€ |
| **Saldo apos mes 1** | **-40€** |

Nota: os 500€ de abertura CGD ficam na conta como saldo — servem para pagar os custos dos meses seguintes.

### Projecao primeiros 6 meses

Custos fixos mensais: ~83€ (contabilista 60€ + CGD 8.32€ + servidor 4€ + dominio 1.25€ + InvoiceXpress 10€)

| Mes | Subs | MRR | Liquido (s/ IVA + Stripe) | Custos Lda | Resultado | Acumulado |
|---|---|---|---|---|---|---|
| 0 (constituicao) | — | — | — | 801€ | -801€ | -801€ |
| 1 | 40 | 156€ | 115€ | 83€ | +32€ | -769€ |
| 2 | 60 | 234€ | 172€ | 83€ | +89€ | -680€ |
| 3 | 90 | 351€ | 258€ | 83€ | +175€ | -505€ |
| 4 | 130 | 507€ | 373€ | 83€ | +290€ | -215€ |
| 5 | 170 | 663€ | 488€ | 83€ | +405€ | +190€ |
| 6 | 220 | 858€ | 631€ | 83€ | +548€ | +738€ |

**Break-even do investimento total (constituicao + abertura conta): mes 5.** Investimento total: ~801€ (301€ constituicao + 500€ saldo CGD). Os 500€ do saldo CGD continuam disponiveis na conta.

---

## 6. Comparacao fiscal — Recibos Verdes vs Unipessoal

### Com 1.000€/mes MRR

**Recibos Verdes:**

| | Valor |
|---|---|
| Faturacao anual Togga | 12.000€ |
| IVA entregue ao Estado | ~2.244€ |
| Rendimento coletavel (75%) | 7.317€ |
| IRS marginal (~35%) | ~2.561€ |
| SS (~21.4% sobre 70%) | ~1.095€ |
| **Total impostos Togga** | **~5.900€** |
| **Liquido para a Mariana** | **~6.100€/ano** |

**Unipessoal (sem salario, so distribuicao lucros):**

| | Valor |
|---|---|
| Faturacao anual Togga | 12.000€ |
| IVA entregue ao Estado | ~2.244€ |
| Receita sem IVA | 9.756€ |
| Custos (infra + software + contabilista) | ~1.000€ |
| Lucro tributavel | ~8.756€ |
| IRC (17%) | ~1.489€ |
| Lucro apos IRC | ~7.267€ |
| Distribuicao lucros: taxa liberatoria 28% | ~2.035€ |
| **Total impostos** | **~5.768€** |
| **Liquido para a Mariana** | **~6.232€/ano** |

### Com 2.000€/mes MRR

| | Recibos Verdes | Unipessoal |
|---|---|---|
| Faturacao anual | 24.000€ | 24.000€ |
| Total impostos | ~13.500€ | ~9.300€ |
| **Liquido** | **~10.500€** | **~14.700€** |
| **Diferenca** | | **+4.200€/ano** |

### Vantagem adicional da Unipessoal

Na Unipessoal, a Mariana so paga os 28% quando **retirar** o dinheiro. Se deixar na empresa para reinvestir (comprar equipamento, pagar marketing, contratar servicos), nao paga os 28%. Em recibos verdes, paga IRS sobre tudo independentemente de gastar ou poupar.

---

## 7. Ponto de viragem — quando criar a Unipessoal

**Decisao tomada: abrir no dia 0.** Com 40 subscritores garantidos e contabilista a ~50-70€/mes, o break-even e no mes 3.

Mesmo sem os 40 garantidos, a tabela de referencia:

| MRR Togga | Poupanca anual IRC vs IRS | Custo contabilista anual | Compensa? |
|---|---|---|---|
| 200€/mes | ~300€ | ~600-840€ | Nao |
| 400€/mes | ~800€ | ~600-840€ | Marginal |
| 500€/mes | ~1.100€ | ~600-840€ | Sim |
| 1.000€/mes | ~2.500€ | ~600-840€ | Claramente |
| 2.000€/mes | ~4.200€ | ~600-840€ | Muito |

---

## 8. Custos operacionais mensais

| Custo | Valor |
|---|---|
| Conta CGD Caixa Business (IBAN PT) | 8.32€ |
| Servidor (Hetzner CX22) | ~4€ |
| Dominio .pt (rateado) | ~1.25€ |
| InvoiceXpress (faturacao automatica) | ~10€ |
| Stripe (por transacao) | 1.4% + 0.25€ |
| Contabilista | ~50-70€ |
| Resend (emails) | 0€ (gratis ate 3K/mes) |
| **Total fixo** | **~74-94€/mes** |

A conta CGD Business inclui: transferencias SEPA online gratis e ilimitadas, debitos diretos (para AT cobrar IRC/IVA), cartao de debito, Caixadirecta Empresas. Montante minimo de abertura: 500€ (fica como saldo, nao e custo).

---

## 9. Cronograma recomendado

| Fase | Periodo | Acao fiscal |
|---|---|---|
| Constituicao Lda | Agora | Empresa na Hora (~300€), contratar contabilista |
| Configuracao | Semana 1-2 | Conta bancaria empresa, InvoiceXpress, Stripe |
| Soft launch (40 fundadores) | Semana 3-4 | Primeiras faturas automaticas |
| Lancamento publico | Mes 2 | Preco standard 3.90€/mes ou 39€/ano |
| Crescimento | Mes 3+ | Reinvestir lucro na empresa |

---

## 10. Questoes para o contabilista

### Prioritarias (antes de abrir a empresa)

1. **Confirmar que a Mariana pode ser socia/gerente da Unipessoal mantendo a atividade de advocacia em nome individual (recibos verdes)?**
2. **Confirmar que tendo SS coberta pela advocacia, pode atribuir-se 0€ de remuneracao como gerente da Unipessoal?**
3. **Confirmar que a distribuicao de lucros a 28% taxa liberatoria NAO soma ao IRS da advocacia?**
4. Qual o melhor CAE para SaaS? (62010 — programacao informatica, 63110 — portais web, outro?)
5. O preco ao cliente deve ser 3.90€ com IVA incluido ou 3.90€ + IVA?
6. A empresa pode deduzir custos de internet, telemovel e eletricidade (% uso profissional)?

### Secundarias (apos lancamento)

7. A faturacao via InvoiceXpress integrada com Stripe cumpre os requisitos legais de faturacao certificada?
8. Como declarar rendimentos de clientes internacionais (se houver subscritores fora de Portugal)?
9. Ha alguma implicacao por o Pedro (namorado, trabalhador KPMG) ter desenvolvido o software sem remuneracao?
10. Quando faz sentido a Mariana comecar a distribuir lucros vs deixar o dinheiro na empresa?

---

*Documento gerado a 2026-04-14. Partilhar com contabilista antes de constituir a empresa.*
