---
sidebar_position: 3
title: Enquadramento Fiscal
---

# Enquadramento Fiscal — Togga

Documento para partilhar com o contabilista. Resume todas as hipoteses e cenarios fiscais para o lancamento do Togga.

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
- **Preco Estudante:** 1.50€/mes ou 15€/ano (fase futura)
- **Preco Equipa:** 3.50€/user/mes (fase futura)
- **Pagamentos:** via Stripe (cartao de credito/debito)
- **Custos fixos:** ~5-13€/mes (servidor + dominio)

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

## 3. Hipotese B — Sociedade Unipessoal Lda

Empresa separada, com personalidade juridica propria.

### Constituicao

- Custo: ~300€ (Empresa na Hora ou Empresa Online)
- Capital social: 1€ (minimo legal)
- Socia unica e gerente: Mariana
- Objeto social: desenvolvimento e comercializacao de software / servicos informaticos
- TOC/Contabilista: obrigatorio

### Regime de IRC

| Materia coletavel | Taxa IRC |
|---|---|
| Primeiros 25.000€ | 17% (taxa reduzida PME) |
| Acima de 25.000€ | 21% |

### Como a Mariana recebe dinheiro da empresa

**Opcao 1 — Ordenado de gerente:**
- Sujeito a IRS (tabela retencao) + SS (11% trabalhador + 23.75% empresa)
- Pode atribuir ordenado minimo ou ate 0€ se ja desconta SS pela advocacia
- Dedutivel como custo da empresa (reduz IRC)

**Opcao 2 — Distribuicao de lucros:**
- Taxa liberatoria de 28% (nao soma aos restantes rendimentos)
- Sem Seguranca Social
- So possivel quando ha lucros apurados

**Opcao 3 — Mista (recomendada):**
- Ordenado baixo de gerente (ex: 0€ se ja desconta SS, ou minimo 820€ para ter cobertura)
- Resto fica na empresa como lucro
- Distribuir lucros quando necessario a 28%

### Exemplo pratico — 1.000€/mes MRR Togga

**Com recibos verdes (Hipotese A):**

| | Valor |
|---|---|
| Faturacao anual Togga | 12.000€ |
| IVA entregue ao Estado | ~2.244€ |
| Rendimento coletavel (75%) | 7.317€ |
| IRS marginal (~35%) | ~2.561€ |
| SS (~21.4% sobre 70%) | ~1.095€ |
| **Total impostos Togga** | **~5.900€** |
| **Liquido para a Mariana** | **~6.100€/ano** |

**Com Unipessoal (Hipotese B):**

| | Valor |
|---|---|
| Faturacao anual Togga | 12.000€ |
| IVA entregue ao Estado | ~2.244€ |
| Receita sem IVA | 9.756€ |
| Custos (infra + InvoiceXpress + contabilista) | ~1.000€ |
| Lucro tributavel | ~8.756€ |
| IRC (17%) | ~1.489€ |
| Lucro apos IRC | ~7.267€ |
| Se distribuir tudo: taxa liberatoria 28% | ~2.035€ |
| **Total impostos Togga** | **~5.768€** |
| **Liquido para a Mariana** | **~6.232€/ano** |

A diferenca e pequena a 1.000€/mes. Mas cresce significativamente com volume maior.

### Com 2.000€/mes MRR

| | Recibos Verdes | Unipessoal |
|---|---|---|
| Faturacao anual | 24.000€ | 24.000€ |
| Total impostos | ~13.500€ | ~9.300€ |
| **Liquido** | **~10.500€** | **~14.700€** |
| **Diferenca** | | **+4.200€/ano** |

---

## 4. Ponto de viragem — quando criar a Unipessoal

Tendo em conta que a Mariana ja fatura 23.400€/ano como advogada (escalao ~28.5%), e contabilista a ~50-70€/mes:

| MRR Togga | Poupanca anual IRC vs IRS | Custo contabilista anual | **Compensa?** |
|---|---|---|---|
| 200€/mes | ~300€ | ~600-840€ | Nao |
| 400€/mes | ~800€ | ~600-840€ | Marginal |
| 500€/mes | ~1.100€ | ~600-840€ | **Sim** |
| 1.000€/mes | ~2.500€ | ~600-840€ | Claramente |
| 2.000€/mes | ~4.200€ | ~600-840€ | Muito |

**Recomendacao: criar Unipessoal quando o MRR estabilizar acima de 400-500€/mes (~100-130 subscritores).**

---

## 5. Cronograma recomendado

| Fase | Periodo | Acao fiscal |
|---|---|---|
| Beta gratuita | Mes 1-2 | Nada a fazer (sem faturacao) |
| Lancamento | Mes 3 | Mariana adiciona CAE + contrata InvoiceXpress |
| Primeiros subscritores | Mes 3-6 | Recibos verdes + faturas automaticas |
| 100+ subscritores estaveis | Mes 6-9 | Criar Unipessoal Lda com contabilista |
| Crescimento | Mes 9+ | Unipessoal com otimizacao fiscal |

---

## 6. Custos operacionais mensais

Para partilhar com contabilista:

| Custo | Fase 1 (RV) | Fase 2 (Lda) |
|---|---|---|
| Servidor (Hetzner) | 4-7€ | 4-7€ |
| Dominio | ~1.25€ | ~1.25€ |
| InvoiceXpress | ~10€ | ~10€ |
| Stripe (por transacao) | 1.4% + 0.25€ | 1.4% + 0.25€ |
| Contabilista | 0€ | 50-70€ |
| Resend (emails) | 0€ (gratis ate 3K) | 0€ |
| **Total fixo** | **~15€/mes** | **~65-90€/mes** |

---

## 7. Questoes para o contabilista

1. A Mariana pode adicionar um CAE de servicos informaticos mantendo o de advocacia?
2. Qual o melhor CAE para SaaS? (62010, 63110, ou outro?)
3. Sendo que ja ultrapassou o art. 53.o, o preco ao cliente deve ser 3.90€ com IVA incluido ou 3.90€ + IVA?
4. Quando faz sentido passar de recibos verdes para Unipessoal, considerando o rendimento atual dela?
5. Se criar a Unipessoal, deve atribuir-se ordenado de gerente ou so distribuir lucros? (Ja desconta SS pela advocacia)
6. A faturacao via InvoiceXpress integrada com Stripe cumpre os requisitos legais de faturacao certificada?
7. Como declarar rendimentos de clientes internacionais (se houver subscritores fora de Portugal)?
8. Ha alguma implicacao por o Pedro (namorado, trabalhador KPMG) ter desenvolvido o software sem remuneracao?

---

*Documento gerado a 2026-04-14. Partilhar com contabilista antes do lancamento.*
