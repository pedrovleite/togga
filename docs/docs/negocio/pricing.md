---
sidebar_position: 1
title: Estrategia de Pricing
---

# Estratégia de Pricing — Togga

> Motor de pesquisa de jurisprudência portuguesa para advogados, magistrados, estudantes e investigadores.

**Data:** 2026-04-13
**Versão:** 1.0
**Autor:** Pedro (Product Owner)

---

## Índice

1. [Análise de Concorrência](#1-análise-de-concorrência)
2. [Sensibilidade ao Preço no Mercado Português](#2-sensibilidade-ao-preço-no-mercado-português)
3. [Tiers de Pricing Recomendados](#3-tiers-de-pricing-recomendados)
4. [Análise de Maximização de Receita](#4-análise-de-maximização-de-receita)
5. [Estratégia Freemium vs Paywall](#5-estratégia-freemium-vs-paywall)
6. [Validação de Pricing Estudante](#6-validação-de-pricing-estudante)
7. [Desconto Anual vs Mensal](#7-desconto-anual-vs-mensal)
8. [Pricing de Lançamento vs Pricing Maduro](#8-pricing-de-lançamento-vs-pricing-maduro)
9. [Projeções de Receita](#9-projeções-de-receita)
10. [Recomendações Finais](#10-recomendações-finais)

---

## 1. Análise de Concorrência

### 1.1 Panorama do Mercado Português de Legal Tech

O mercado português de ferramentas de pesquisa jurisprudencial é peculiar: a maior parte da informação é gratuita (DGSI), mas a experiência de uso é tão má que existe espaço para uma alternativa paga que ofereça UX moderna e funcionalidades profissionais.

### 1.2 Concorrentes Diretos — Portugal

| Plataforma | Tipo | Cobertura | Preço | Público-alvo | Notas |
|---|---|---|---|---|---|
| **DGSI.pt** | Gratuito / Público | Todos os 11+ tribunais (~404K acórdãos) | Gratuito | Todos | Interface Lotus Notes dos anos 90. Pesquisa primitiva, sem filtros combinados, encoding partido. O "incumbente" que ninguém gosta mas todos usam. |
| **juris.stj.pt** | Gratuito / Público | Apenas STJ | Gratuito | Advogados, magistrados | ElasticSearch, UX razoável. Prova de que o modelo funciona, mas só cobre 1 tribunal. |
| **jurisprudencia.csm.org.pt** | Gratuito / Público | Todos (via ECLI) | Gratuito | Profissionais | Portal ECLI do CSM. Pesquisa básica, UX mediana. Projeto institucional. |
| **jurisprudencia.pt** | Gratuito | Agregação parcial | Gratuito | Geral | Agregador com cobertura incompleta. UX aceitável mas funcionalidades limitadas. |
| **DataJuris** | Comercial | Jurisprudência + Legislação + Doutrina | ~60-120€/mês (estimativa) | Escritórios, grandes firmas | Base de dados jurídica integrada. Foco em legislação e doutrina além de jurisprudência. Produto legacy, preço elevado. |
| **JusNet / Net-Iuris** | Comercial | Jurisprudência + Legislação | ~50-100€/mês (estimativa) | Escritórios | Semelhante a DataJuris. Produto legacy com base de clientes estabelecida mas estagnada. |
| **Lex.pt (Porto Editora)** | Comercial | Legislação + alguma jurisprudência | ~30-80€/mês | Profissionais | Foco principal em legislação consolidada. Jurisprudência é secundária. |

### 1.3 Concorrentes Europeus e Internacionais (Referência)

| Plataforma | Mercado | Preço | Notas |
|---|---|---|---|
| **vLex** | Espanha / Global | ~49-99€/mês (individual), 200-500€/mês (firma) | Cobertura multi-jurisdição. Presença em Portugal limitada. |
| **Aranzadi (Thomson Reuters)** | Espanha | ~80-150€/mês | Equivalente espanhol ao Westlaw. Preço premium. |
| **Dalloz** | França | ~50-120€/mês | Referência francesa. Modelo de subscrição institucional. |
| **Juris (Alemanha)** | Alemanha | ~30-80€/mês | Mais acessível que equivalentes anglo-saxónicos. |
| **Westlaw / LexisNexis** | EUA/UK | ~150-400$/mês | Preço inacessível para mercado PT. Referência de funcionalidades. |
| **Casetext (agora Thomson Reuters)** | EUA | ~65-180$/mês | Disruptor com IA. Adquirido por $650M em 2023. |
| **ROSS Intelligence** (descontinuado) | EUA | ~100$/mês | IA aplicada a jurisprudência. Encerrou após litígio com Thomson Reuters. |

### 1.4 Conclusões da Análise Competitiva

**O mercado português tem um gap enorme:**

1. **As alternativas gratuitas** (DGSI, juris.stj.pt) têm UX terrível e funcionalidades mínimas.
2. **As alternativas comerciais** (DataJuris, JusNet) cobram 50-120€/mês — preço de produto legacy para grandes escritórios, inacessível para advogados individuais e estudantes.
3. **Não existe nada no segmento 2-10€/mês** — um produto moderno, acessível, focado em jurisprudência.

**Posicionamento do Togga:** Ocupar o espaço entre "gratuito mas horrível" e "caro e legacy". Preço acessível, UX moderna, foco exclusivo em jurisprudência.

---

## 2. Sensibilidade ao Preço no Mercado Português

### 2.1 Contexto Económico

| Indicador | Valor (2025/2026) |
|---|---|
| Salário mínimo nacional | ~870€/mês |
| Salário médio bruto | ~1.550€/mês |
| Salário médio advogado (início carreira) | ~1.200-1.500€/mês |
| Salário médio advogado (5-10 anos) | ~1.800-2.500€/mês |
| Salário médio advogado (sénior/sócio) | ~3.000-8.000€/mês |
| Bolsa de estudo média (estudante) | ~300-500€/mês |
| Salário magistrado (início) | ~2.500-3.000€/mês |
| IVA (taxa normal) | 23% |

### 2.2 Segmentação por Sensibilidade ao Preço

| Segmento | Dimensão | Sensibilidade | Preço máximo tolerável | Notas |
|---|---|---|---|---|
| **Estudantes de Direito** | ~15.000-20.000 | Muito alta | 2-3€/mês | Orçamento limitado. Habituados a apps gratuitas. Partilham contas acima de 5€. |
| **Advogados em início de carreira** | ~8.000-10.000 | Alta | 5-10€/mês | Salários baixos para o nível de qualificação. Muitos a recibos verdes. |
| **Advogados individuais / pequenos escritórios** | ~12.000-15.000 | Média | 10-20€/mês | Deduzem como despesa profissional. Comparam com custo/hora do seu tempo. |
| **Escritórios médios (5-20 advogados)** | ~2.000-3.000 (firmas) | Média-baixa | 15-30€/utilizador/mês | Decisão de compra empresarial. Volume discount esperado. |
| **Grandes escritórios (20+ advogados)** | ~200-500 (firmas) | Baixa | 30-80€/utilizador/mês | Já pagam DataJuris/JusNet. Querem faturação centralizada e suporte. |
| **Magistrados** | ~3.600 | Alta (burocrática) | 3-5€/mês (individual) | Aquisição institucional é lenta/impossível. Pagam do bolso se barato. |
| **Académicos / Investigadores** | ~2.000 | Alta | 5-10€/mês | Podem ter acesso via universidade se houver licença institucional. |

### 2.3 Fatores Críticos de Sensibilidade

**A favor de preço baixo (2-3€):**
- DGSI é gratuito — qualquer preço tem de justificar valor vs alternativa free
- Portugal tem rendimentos 30-40% abaixo da média europeia
- Cultura de "desenrascar" — muitos profissionais usam DGSI apesar das limitações
- Estudantes não pagam quase nada por ferramentas digitais
- A €2-3, a decisão é impulsiva e individual (não precisa de aprovação)

**A favor de preço mais alto (5-10€):**
- Advogados cobram 50-150€/hora — se a ferramenta poupa 1h/semana, paga-se sozinha
- É despesa profissional dedutível em IRS/IRC
- Produtos legacy cobram 50-120€/mês — há espaço para preço intermédio
- Preço demasiado baixo pode sinalizar baixa qualidade ("se é tão barato, será bom?")
- Receita por utilizador baixa exige base muito grande para ser sustentável

### 2.4 Análise de Referência — Preços de SaaS em Portugal

Ferramentas SaaS que profissionais portugueses pagam individualmente:

| Produto | Preço | Categoria |
|---|---|---|
| Spotify Premium | 7.99€/mês | Entretenimento |
| ChatGPT Plus | 20€/mês | Produtividade |
| Notion Plus | 8€/mês | Produtividade |
| Canva Pro | 11.99€/mês | Design |
| LinkedIn Premium | 29.99€/mês | Profissional |
| Grammarly Premium | ~12€/mês | Escrita |
| Medium | 5€/mês | Conteúdo |

**Conclusão:** O mercado português aceita pagar 5-10€/mês por ferramentas de produtividade individual que demonstrem valor claro. Um preço de 3-5€/mês para uma ferramenta profissional de nicho é realista e não assusta.

---

## 3. Tiers de Pricing Recomendados

### 3.1 Estrutura Recomendada

#### Tier 0 — Gratuito (Free)
**Preço:** 0€
**Objetivo:** Aquisição, demonstração de valor, SEO, criação de hábito

| Funcionalidade | Incluído |
|---|---|
| Pesquisas por dia | 5 |
| Pesquisa full-text em todos os tribunais | Sim |
| Filtros (tribunal, data, área, relator) | Sim |
| Leitura de acórdãos (texto integral) | Sim |
| Link para original na DGSI | Sim |
| Descritores clicáveis | Sim |
| Mobile responsive | Sim |
| Registo obrigatório | Não (pesquisa anónima permitida) |
| Alertas | Não |
| Guardar pesquisas | Não |
| Coleções / pastas | Não |
| Exportação (PDF/DOCX) | Não |
| Histórico de pesquisa | Últimas 10 |

**Racional:** 5 pesquisas/dia é suficiente para uso esporádico (cidadão curioso, estudante a fazer um trabalho pontual). Demonstra o valor do produto sem satisfazer as necessidades de um profissional que pesquisa diariamente. A barreira de registo é removida para maximizar tráfego orgânico e SEO.

---

#### Tier 1 — Estudante
**Preço:** 1.50€/mês | 15€/ano (2 meses grátis)
**Objetivo:** Capturar estudantes de Direito com preço irrecusável, criar hábito para conversão futura a Pro

| Funcionalidade | Incluído |
|---|---|
| Pesquisas por dia | Ilimitadas |
| Tudo do Free | Sim |
| Guardar pesquisas | Até 25 |
| Coleções / pastas | Até 5 |
| Histórico completo | Sim |
| Exportação básica (PDF) | Sim |
| Alertas | Não |
| Anotações | Não |
| Exportação DOCX | Não |

**Requisito:** Validação de estatuto de estudante (ver secção 6).

**Racional:** 1.50€/mês remove a barreira psicológica para estudantes. Custa menos de dois cafes por mes (~0.80€/cafe). Funcionalidades suficientes para trabalhos académicos e teses. Limitações em guardar pesquisas e coleções incentivam upgrade quando entram no mercado de trabalho. Receita líquida esperada: ~0.90€/mês após Stripe + IVA — marginal, mas o valor está no lifetime value (estudante de hoje = advogado de amanhã).

---

#### Tier 2 — Pro (Individual)
**Preço:** 3.90€/mês | 39€/ano (2 meses grátis)
**Objetivo:** Core revenue — advogados individuais, magistrados, académicos

| Funcionalidade | Incluído |
|---|---|
| Pesquisas por dia | Ilimitadas |
| Tudo do Estudante | Sim |
| Guardar pesquisas | Ilimitadas |
| Coleções / pastas | Ilimitadas |
| Alertas de jurisprudência | Até 10 alertas |
| Anotações privadas em acórdãos | Sim |
| Exportação completa (PDF + DOCX + citação) | Sim |
| Citações cruzadas | Sim |
| Estatísticas por tribunal/relator | Sim |
| Suporte prioritário (email) | Sim |

**Racional:** 3.90€/mês (arredondamento psicológico de 3€ para 3.90€ — perceção de "menos de 4€") é o sweet spot para o mercado português:
- **vs 2€/mês (plano original):** +95% de receita por utilizador com perda marginal de conversão. A 2€, precisas de 1.260 subs para um ordenado bom; a 3.90€, precisas de ~650.
- **vs 5€/mês:** 3.90€ sao ~5 cafes por mes — um custo trivial para qualquer profissional. Nao exige justificacao interna em escritorios.
- **Receita líquida:** ~2.70€/mês após Stripe (1.4% + 0.25€) e antes de IVA.

---

#### Tier 3 — Equipa (Team)
**Preço:** 3.50€/utilizador/mês (mínimo 3 utilizadores) | 35€/utilizador/ano
**Objetivo:** Escritórios pequenos e médios (3-20 advogados)

| Funcionalidade | Incluído |
|---|---|
| Tudo do Pro | Sim |
| Gestão centralizada de utilizadores | Sim |
| Faturação única / centralizada | Sim |
| Coleções partilhadas (equipa) | Sim |
| Alertas partilhados | Sim |
| Dashboard de uso da equipa | Sim |
| NIF da empresa na fatura | Sim |
| Alertas | Até 25 por equipa |
| Suporte prioritário | Sim (email + resposta 24h) |

**Racional:** O desconto vs Pro individual é de ~10%. O verdadeiro valor não é o desconto — é a faturação centralizada (essencial para escritórios que querem deduzir a despesa) e as funcionalidades colaborativas. Muitos escritórios em Portugal têm 2-10 advogados; a 3.50€/utilizador, uma equipa de 5 paga 17.50€/mês — trivial para um escritório.

---

#### Tier 4 — Enterprise / Institucional
**Preço:** Sob consulta (baseline: 3€/utilizador/mês para 20+ utilizadores)
**Objetivo:** Grandes escritórios, universidades, tribunais, Ministério Público

| Funcionalidade | Incluído |
|---|---|
| Tudo do Team | Sim |
| SSO (Single Sign-On) | Sim |
| API de acesso (quando disponível) | Sim |
| Onboarding dedicado | Sim |
| SLA de uptime (99.5%) | Sim |
| Faturação anual com PO/contrato | Sim |
| Customizações (branding, integrações) | Negociável |
| Account manager dedicado | Sim |
| Suporte telefónico | Sim |

**Racional:** Não publicar preço — cada negociação é diferente. Universidades podem querer licença campus (500+ alunos a 1€/aluno/mês). Grandes escritórios podem querer integrações. O Ministério Público pode querer contrato plurianual. Este tier existe para não perder oportunidades de alto valor e para vender contratos anuais com pagamento antecipado.

### 3.2 Tabela Resumo de Pricing

| Tier | Mensal | Anual | Desconto anual | Receita líquida/mês* |
|---|---|---|---|---|
| **Free** | 0€ | — | — | 0€ |
| **Estudante** | 1.50€ | 15€ (1.25€/mês) | 17% | ~0.90€ |
| **Pro** | 3.90€ | 39€ (3.25€/mês) | 17% | ~2.70€ |
| **Equipa** | 3.50€/user | 35€/user/ano (2.92€/mês) | 17% | ~2.40€/user |
| **Enterprise** | Sob consulta | Contrato anual | — | Variável |

*Receita líquida = após Stripe (1.4% + 0.25€), antes de IVA. IVA de 23% é cobrado ao cliente e entregue ao Estado.

---

## 4. Análise de Maximização de Receita

### 4.1 O Dilema: Preço Baixo (Alto Volume) vs Preço Alto (Menor Volume)

O mercado total endereçável (TAM) é de ~56.000 pessoas. A questão central é: qual preço maximiza receita dado o tamanho e sensibilidade deste mercado?

### 4.2 Modelo de Conversão Estimado

Assumindo diferentes cenários de penetração de mercado e taxas de conversão:

| Preço Pro | Taxa de conversão Free→Paid (estimada) | Subscritores (5% penetração TAM) | Subscritores (10% penetração) | Subscritores (20% penetração) |
|---|---|---|---|---|
| 2€/mês | 8-10% | 224-280 | 448-560 | 896-1.120 |
| 3€/mês | 6-8% | 168-224 | 336-448 | 672-896 |
| 3.90€/mês | 5-7% | 140-196 | 280-392 | 560-784 |
| 5€/mês | 4-5% | 112-140 | 224-280 | 448-560 |
| 10€/mês | 2-3% | 56-84 | 112-168 | 224-336 |

### 4.3 Receita Mensal Projetada por Preço (10% penetração TAM = 5.600 registados)

| Preço Pro | Subs estimados | Receita bruta/mês | Receita líquida/mês* |
|---|---|---|---|
| **2.00€** | 504 (9%) | 1.008€ | ~760€ |
| **3.00€** | 392 (7%) | 1.176€ | ~910€ |
| **3.90€** | 336 (6%) | 1.310€ | ~1.030€ |
| **5.00€** | 252 (4.5%) | 1.260€ | ~1.000€ |
| **10.00€** | 140 (2.5%) | 1.400€ | ~1.120€ |

*Receita líquida = após custos Stripe. IVA excluído (passthrough).

### 4.4 Análise

1. **A 2€/mês** a conversão é altíssima mas a receita por utilizador é tão baixa que mesmo com mais utilizadores a receita total é inferior.
2. **A 3.90€/mês** é o ponto de inflexão: receita bruta comparável a 5€ e 10€ mas com base de utilizadores muito maior (mais dados, mais word-of-mouth, mais defensibilidade).
3. **A 10€/mês** a receita bruta é marginalmente superior mas a base é pequena, frágil, e dependente de cada cancelamento.
4. **A 3.90€/mês** maximiza o produto de (receita por utilizador) x (volume de utilizadores) x (resiliência/defensibilidade).

### 4.5 Recomendação

**Preço Pro recomendado: 3.90€/mês (39€/ano)**

Razões:
- Maximiza receita total dado o tamanho do mercado
- Mantém a perceção de "barato" (menos de 1€/semana)
- Base de utilizadores grande o suficiente para efeitos de rede e defensibilidade
- Permite upgrade futuro de preço com grandfathering (early adopters mantêm preço)
- Margem para criar tier Estudante abaixo e tier Equipa acima

---

## 5. Estratégia Freemium vs Paywall

### 5.1 Princípio Fundamental

**O free tier deve ser suficientemente útil para criar hábito e demonstrar valor, mas suficientemente limitado para que profissionais que usam a ferramenta regularmente sintam a fricção.**

### 5.2 O Que Fica Gratuito (e Porquê)

| Feature | Gratuita? | Racional |
|---|---|---|
| **Pesquisa full-text** | Sim (5/dia) | Core value prop — tem de ser experimentada para converter |
| **Filtros (tribunal, data, área)** | Sim | Parte da pesquisa básica. Demonstra superioridade vs DGSI |
| **Leitura de acórdãos** | Sim (ilimitada) | Sem isto, não há SEO nem valor percebido. Nunca limitar leitura. |
| **Descritores clicáveis** | Sim | Navegação natural. Gera page views e engagement |
| **Mobile responsive** | Sim | Diferenciador vs DGSI. Demonstra qualidade |
| **Link original DGSI** | Sim | Transparência. Confiança. |

### 5.3 O Que Fica Pago (e Porquê)

| Feature | Paga? | Racional |
|---|---|---|
| **Pesquisas ilimitadas** | Pro | A limitação de 5/dia é a principal alavanca de conversão. Um advogado faz 5-15 pesquisas/dia. |
| **Guardar pesquisas** | Pro | Workflow profissional. Sem isto, repete pesquisas (irritante). |
| **Coleções/pastas** | Pro | Organização profissional. Funcionalidade pessoal que perde valor se partilhada. |
| **Alertas de jurisprudência** | Pro | Alta retenção — o utilizador recebe valor passivamente. |
| **Anotações em acórdãos** | Pro | Funcionalidade profissional clara. Pessoal por natureza. |
| **Exportação (PDF/DOCX)** | Pro | Profissionais precisam de colar em peças. Barreira clara. |
| **Citações cruzadas** | Pro | Feature de alto valor para profissionais. |
| **Estatísticas** | Pro | Feature de diferenciação. |
| **Histórico completo** | Pro | Free tem últimas 10. Pro tem tudo. |

### 5.4 Limite de Pesquisas Gratuitas: 5/dia

**Porquê 5 e não 3?**
- 3 pesquisas/dia (o valor atual) é demasiado restritivo. O utilizador bate no limite antes de ter uma boa experiência. Frustra antes de converter.
- 5 pesquisas permite ao estudante fazer um trabalho pontual, ao cidadão curioso encontrar o que quer, e ao advogado em avaliação ter uma sessão satisfatória.
- A conversão acontece quando o utilizador volta no dia seguinte e percebe que precisa de mais. Não na primeira visita.

**Porquê não 10?**
- 10 pesquisas/dia cobre as necessidades de muitos advogados no dia-a-dia. Reduz drasticamente o incentivo de conversão.
- O sweet spot é: "suficiente para uma sessão, insuficiente para uso profissional diário contínuo."

### 5.5 Nudges de Conversão

1. **Contador visível:** "Usaste 3 de 5 pesquisas hoje. [Upgrade para ilimitadas →]"
2. **Soft paywall em features:** Ao tentar guardar uma pesquisa, mostrar modal "Esta funcionalidade requer Togga Pro" com CTA.
3. **Exportação watermarked:** Permitir exportar 1 acórdão/dia em PDF gratuito com marca de água "Gerado por Togga — togga.pt". Acima disso, Pro.
4. **Alertas como teaser:** Após pesquisa, sugerir "Queres receber novos acórdãos sobre este tema? [Ativa alertas com Pro →]"
5. **Onboarding email drip:** Após registo, sequência de 5 emails ao longo de 2 semanas demonstrando valor das features Pro.

---

## 6. Validação de Pricing Estudante

### 6.1 Métodos de Validação

| Método | Complexidade | Fiabilidade | Custo | Recomendação |
|---|---|---|---|---|
| **Email académico (.edu.pt / universidade)** | Baixa | Alta | 0€ | **Recomendado (primário)** |
| **SheerID / UNiDAYS** | Média | Muito alta | 1-2€/verificação | Só se fraude for problema |
| **Upload de comprovativo** | Média | Média | Tempo de revisão manual | Backup para quem não tem email |
| **Cartão de estudante (foto)** | Média | Média | Tempo de revisão manual | Alternativa |
| **Autodeclaração** | Mínima | Baixa | 0€ | Não recomendado |

### 6.2 Implementação Recomendada

**Fase 1 (MVP):** Validação por email académico
- Aceitar domínios: `*.edu.pt`, `alunos.*.pt`, `student.*.pt`, domínios específicos das universidades portuguesas
- Lista de domínios válidos conhecidos:
  - `alunos.ul.pt`, `alunos.uc.pt`, `alunos.uminho.pt`, `alunos.up.pt`
  - `student.uc.pt`, `alunos.fdul.ul.pt`
  - `iscte-iul.pt`, `novaims.unl.pt`, `campus.fcsh.unl.pt`
  - `ua.pt`, `ubi.pt`, `utad.pt`, `uevora.pt`, `ualg.pt`
  - E outros (manter lista atualizável)
- Enviar email de confirmação para o endereço académico
- Revalidação anual (enviar novo email de confirmação em cada aniversário)

**Fase 2 (se necessário):** Formulário manual
- Upload de comprovativo de matrícula (PDF ou foto)
- Revisão manual (aceitável com volume baixo)
- Aprovação em 24-48h

### 6.3 Duração e Renovação

- Subscrição Estudante válida por 12 meses
- Revalidação obrigatória no aniversário (novo email académico ou comprovativo)
- Se não revalidar, upgrade automático para Pro ao preço normal (com aviso prévio de 30 dias)
- Estudantes que terminam o curso são convertidos automaticamente para Pro — é a monetização do investimento em aquisição

### 6.4 Proteção Contra Abuso

- Limitar 1 conta Estudante por email académico
- Não permitir downgrade de Pro para Estudante
- Se o email académico deixar de funcionar (bounce), notificar e pedir revalidação
- O diferencial de preço (1.50€ vs 3.90€) é pequeno o suficiente para não justificar esforço de fraude

---

## 7. Desconto Anual vs Mensal

### 7.1 Estratégia de Desconto

| Plano | Mensal | Anual | Desconto | Equivalente mensal |
|---|---|---|---|---|
| Estudante | 1.50€ | 15€ | 17% (~2 meses grátis) | 1.25€ |
| Pro | 3.90€ | 39€ | 17% (~2 meses grátis) | 3.25€ |
| Equipa | 3.50€/user | 35€/user | 17% (~2 meses grátis) | 2.92€/user |

### 7.2 Porquê 17% (2 meses grátis) e Não 20% ou Mais

- **"2 meses grátis"** é a mensagem mais simples e apelativa. Fácil de comunicar.
- 17% é suficiente para incentivar compromisso anual sem destruir receita.
- O valor psicológico de "grátis" supera qualquer percentagem. "Poupa 17%" < "2 meses grátis".
- Planos anuais reduzem churn involuntário (cartão expirado) e voluntário (reavaliar mensalmente).

### 7.3 Vantagens do Plano Anual para o Negócio

1. **Cash flow antecipado:** 39€ upfront vs 3.90€/mês durante 12 meses
2. **Churn reduzido:** Clientes anuais têm taxa de churn ~50% inferior a mensais
3. **Custos de transação reduzidos:** 1 transação Stripe vs 12 (poupa ~2.75€/ano em fees fixos)
4. **Previsibilidade:** Receita garantida para 12 meses

### 7.4 Apresentação na UI

- **Default selecionado:** Anual (sempre pré-selecionado)
- **Destaque visual:** Badge "2 meses grátis" / "Mais popular"
- **Preço apresentado como mensal:** "3.25€/mês (faturado anualmente)"
- **Toggle mensal/anual** claro mas com nudge para anual

---

## 8. Pricing de Lançamento vs Pricing Maduro

### 8.1 Estratégia de Fases

#### Fase 0 — Beta Privada (primeiros 2-3 meses)
**Pricing: Gratuito para todos**
- Objetivo: feedback, bugs, validação de produto
- 100-500 utilizadores convidados (advogados, estudantes, académicos)
- Sem monetização. Foco total em qualidade e retenção.
- Recolher dados: quantas pesquisas/dia, que features pedem, NPS

#### Fase 1 — Lançamento Público (meses 3-6)
**Pricing: Preço de lançamento com desconto de early adopter**

| Plano | Preço de lançamento | Preço futuro | Garantia |
|---|---|---|---|
| Estudante | 1€/mês | 1.50€/mês | Price lock 24 meses |
| Pro | 2.50€/mês | 3.90€/mês | Price lock enquanto subscrição ativa |
| Equipa | 2.50€/user/mês | 3.50€/user/mês | Price lock 12 meses |

**Mensagem:** "Preço de fundador — mantém este preço para sempre enquanto a tua subscrição estiver ativa."

**Racional:**
- O price lock é um incentivo poderoso para subscrever cedo
- Cria urgência ("este preço não vai durar")
- Early adopters sentem-se valorizados e tornam-se evangelistas
- A diferença entre 2.50€ e 3.90€ é pequena em termos absolutos mas grande em perceção
- Custo de oportunidade baixo: se conseguires 200 early adopters a 2.50€, perdes ~280€/mês vs preço cheio — vale pelo word-of-mouth

#### Fase 2 — Crescimento (meses 6-12)
**Pricing: Preço standard**
- Pro a 3.90€/mês / 39€/ano
- Estudante a 1.50€/mês / 15€/ano
- Equipa a 3.50€/user/mês
- Early adopters mantêm preço de fundador (grandfathered)
- Monitorizar métricas: conversão, churn, ARPU, NPS

#### Fase 3 — Maturidade (12+ meses)
**Pricing: Possível aumento gradual**
- Se NPS > 50 e churn \&lt; 5%/mês: considerar aumento para 4.90€ ou 5.90€
- Novo preço aplica-se apenas a novos subscritores
- Aumento comunicado com 60 dias de antecedência para existentes
- Justificar com novas funcionalidades (IA, pesquisa semântica, API)
- **Nunca** aumentar preço sem adicionar valor tangível

### 8.2 Datas Estratégicas para Lançamento em Portugal

| Mês | Razão |
|---|---|
| **Setembro** | Início do ano letivo — estudantes a inscrever-se. Advogados voltam de férias, novos processos. |
| **Janeiro** | Novos propósitos, início do ano judicial, renovação de ferramentas. |
| **Evitar:** Julho-Agosto | Férias judiciais. Atividade mínima nos tribunais. |
| **Evitar:** Dezembro | Natal. Ninguém subscreve ferramentas profissionais. |

---

## 9. Projeções de Receita

### 9.1 Pressupostos

- **Custos fixos:** 5.25€/mês (VPS Hetzner) → escala para ~21€ a 1.000 users → ~60€ a 3.000 users
- **Stripe:** 1.4% + 0.25€ por transação (Europa)
- **IVA:** 23% cobrado ao cliente, neutro para a empresa (passthrough)
- **Mix de planos:** 60% Pro, 25% Estudante, 15% Equipa (em % de subscritores pagantes)
- **Mix mensal/anual:** 40% mensal / 60% anual
- **ARPU ponderado:** ~3.20€/mês (média entre Estudante, Pro e Equipa)
- **Churn mensal médio:** 5% (mensais) / 0.8% (anuais) → efetivo ~2.5%/mês

### 9.2 Cenários de Receita

#### Cenário A — 100 subscritores pagantes (Arranque)
*~0.2% do TAM. Realista nos primeiros 3-6 meses.*

| Métrica | Valor |
|---|---|
| Subscritores pagantes | 100 |
| ARPU | 3.20€/mês |
| Receita bruta mensal | 320€ |
| Custos Stripe (~8.5%) | -27€ |
| Custos infra | -13€ |
| **Receita líquida mensal** | **~280€** |
| **Receita líquida anual** | **~3.360€** |

**Avaliação:** Paga a infraestrutura e gera um rendimento extra modesto. Não sustentável como negócio principal mas valida o modelo.

---

#### Cenário B — 500 subscritores pagantes (Tração)
*~0.9% do TAM. Expectável em 6-12 meses com boa execução.*

| Métrica | Valor |
|---|---|
| Subscritores pagantes | 500 |
| ARPU | 3.20€/mês |
| Receita bruta mensal | 1.600€ |
| Custos Stripe (~8.5%) | -136€ |
| Custos infra | -21€ |
| **Receita líquida mensal** | **~1.443€** |
| **Receita líquida anual** | **~17.316€** |

**Avaliação:** Equivalente a um salário mínimo + complemento. O produto é autossustentável. Viável como side business.

---

#### Cenário C — 1.000 subscritores pagantes (Crescimento)
*~1.8% do TAM. Expectável em 12-18 meses.*

| Métrica | Valor |
|---|---|
| Subscritores pagantes | 1.000 |
| ARPU | 3.20€/mês |
| Receita bruta mensal | 3.200€ |
| Custos Stripe (~8.5%) | -272€ |
| Custos infra | -40€ |
| **Receita líquida mensal** | **~2.888€** |
| **Receita líquida anual** | **~34.656€** |

**Avaliação:** Rendimento equivalente a um bom salário de advogado. Viável como negócio principal para 1 pessoa. Ponto de inflexão onde faz sentido dedicar-se a tempo inteiro.

---

#### Cenário D — 2.500 subscritores pagantes (Escala)
*~4.5% do TAM. Expectável em 18-30 meses com marketing ativo.*

| Métrica | Valor |
|---|---|
| Subscritores pagantes | 2.500 |
| ARPU | 3.40€/mês (mix com mais Equipa) |
| Receita bruta mensal | 8.500€ |
| Custos Stripe (~8.5%) | -723€ |
| Custos infra | -60€ |
| **Receita líquida mensal** | **~7.717€** |
| **Receita líquida anual** | **~92.604€** |

**Avaliação:** Negócio sólido. Possibilidade de contratar 1-2 pessoas. Investir em funcionalidades premium e IA.

---

#### Cenário E — 5.000 subscritores pagantes (Maturidade)
*~9% do TAM. Cenário otimista para 24-36 meses.*

| Métrica | Valor |
|---|---|
| Subscritores pagantes | 5.000 |
| ARPU | 3.60€/mês (mais Equipa + Enterprise) |
| Receita bruta mensal | 18.000€ |
| Custos Stripe (~8.5%) | -1.530€ |
| Custos infra | -95€ |
| Custos pessoal (1 dev part-time) | -1.500€ |
| Marketing | -500€ |
| **Receita líquida mensal** | **~14.375€** |
| **Receita líquida anual** | **~172.500€** |

**Avaliação:** Negócio lucrativo com margens excelentes (~80%). Potencial para expandir para outros mercados lusófonos (Brasil, Angola, Moçambique) ou verticais (legislação, doutrina).

---

### 9.3 Cenário Hipotético: Enterprise / Universidades

Se conseguir 3 contratos enterprise (ex: universidades ou grandes escritórios):

| Contrato | Utilizadores | Preço/user/mês | Receita mensal |
|---|---|---|---|
| Universidade de Lisboa (Direito) | 300 alunos | 1€ | 300€ |
| Escritório PLMJ | 50 advogados | 4€ | 200€ |
| Universidade de Coimbra (Direito) | 250 alunos | 1€ | 250€ |
| **Total Enterprise** | | | **750€/mês** |

Enterprise é low-volume, high-touch, mas pode representar 10-20% da receita com poucos contratos.

### 9.4 Projeção Mensal — Primeiro Ano (Cenário Realista)

| Mês | Free Users | Pagantes | MRR | Custos | Lucro |
|---|---|---|---|---|---|
| 1 (Beta) | 200 | 0 | 0€ | 13€ | -13€ |
| 2 (Beta) | 400 | 0 | 0€ | 13€ | -13€ |
| 3 (Lançamento) | 800 | 30 | 96€ | 21€ | 75€ |
| 4 | 1.200 | 60 | 192€ | 21€ | 155€ |
| 5 | 1.600 | 100 | 320€ | 21€ | 272€ |
| 6 | 2.000 | 150 | 480€ | 21€ | 418€ |
| 7 | 2.400 | 210 | 672€ | 21€ | 594€ |
| 8 | 2.800 | 280 | 896€ | 21€ | 799€ |
| 9 | 3.200 | 350 | 1.120€ | 40€ | 988€ |
| 10 | 3.500 | 430 | 1.376€ | 40€ | 1.219€ |
| 11 | 3.800 | 510 | 1.632€ | 40€ | 1.452€ |
| 12 | 4.000 | 600 | 1.920€ | 40€ | 1.716€ |
| **Total Ano 1** | | | **8.704€** | **272€** | **~7.675€** |

**Notas:** MRR = Monthly Recurring Revenue. Custos incluem apenas infra (Stripe fees já deduzidos do MRR líquido). Projeção conservadora baseada em:
- Taxa de conversão free→paid de ~7% (acumulada)
- Crescimento orgânico de 400 free users/mês (SEO + word-of-mouth)
- Churn líquido de ~3%/mês nos primeiros meses (estabiliza para ~2%)

---

## 10. Recomendações Finais

### 10.1 Decisões Imediatas

| Decisão | Recomendação | Prioridade |
|---|---|---|
| **Preço Pro** | Aumentar de 3€ para 3.90€/mês (39€/ano) | Alta |
| **Pesquisas gratuitas** | Aumentar de 3 para 5 por dia | Alta |
| **Tier Estudante** | Criar a 1.50€/mês com validação por email académico | Média |
| **Tier Equipa** | Criar a 3.50€/user/mês (mín. 3 users) | Baixa (Fase 2) |
| **Tier Enterprise** | "Contacte-nos" sem preço público | Baixa (Fase 3) |
| **Preço de fundador** | Lançar a 2.50€/mês Pro com price lock | Alta |

### 10.2 O Que Mudar no Produto Atual

1. **Ajustar o limite de pesquisas free de 3 para 5/dia** — melhora a experiência de avaliação sem reduzir conversão significativamente
2. **Adicionar contador de pesquisas visível** com CTA de upgrade quando se aproxima do limite
3. **Alterar preço de 3€ para 3.90€/mês** (ou 2.50€ como preço de fundador)
4. **Alterar preço anual de 30€ para 39€** (ou 25€ como preço de fundador)
5. **Preparar a landing page para múltiplos tiers** (Free vs Pro inicialmente, Estudante e Equipa depois)

### 10.3 Métricas a Monitorizar

| Métrica | Target (6 meses) | Target (12 meses) |
|---|---|---|
| Utilizadores registados | 2.000 | 4.000 |
| Conversão free→paid | 5-8% | 8-12% |
| MRR (Monthly Recurring Revenue) | 500€ | 1.500-2.000€ |
| Churn mensal | \&lt; 5% | \&lt; 3% |
| ARPU (Average Revenue Per User) | 3.20€ | 3.50€ |
| NPS (Net Promoter Score) | > 40 | > 50 |
| CAC (Customer Acquisition Cost) | \&lt; 3€ | \&lt; 5€ |
| LTV (Lifetime Value) | > 30€ | > 50€ |
| LTV:CAC ratio | > 10:1 | > 10:1 |

### 10.4 Estratégia de Go-to-Market (Pricing-Related)

1. **Beta gratuita** com 200-500 profissionais selecionados (contactar via LinkedIn, Ordem dos Advogados, faculdades de Direito)
2. **Preço de fundador** no lançamento público (2.50€ Pro, 1€ Estudante) — price lock vitalício
3. **Referral program:** "Convida um colega → ambos ganham 1 mês grátis" — custo: 3.90€/referral, valor: 2 utilizadores
4. **Parcerias com faculdades:** Oferecer 3 meses gratuitos a todos os alunos de Direito de 1 universidade piloto. Medir conversão após trial.
5. **Artigo/post viral:** "Como a DGSI está 25 anos atrasada — e o que construímos para resolver isso" — posicionar Togga como a alternativa moderna
6. **Presença na Ordem dos Advogados:** Newsletter, eventos, patrocínios modestos. CAC baixo, confiança alta.

### 10.5 Riscos e Mitigações

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| DGSI melhora significativamente | Baixa | Alto | Diferenciar com features (alertas, IA, exportação). DGSI é gerida pelo IGFEJ — improvável mudança rápida. |
| Concorrente com mais funding entra no mercado | Média | Alto | First-mover advantage. Preço baixo dificulta competição. Construir base de utilizadores rápido. |
| Advogados resistem a pagar (DGSI é grátis) | Alta | Médio | Freemium generoso. Demonstrar ROI (tempo poupado). Preço tão baixo que a resistência é mínima. |
| Baixa conversão free→paid | Média | Alto | A/B test limites de pesquisa (3 vs 5 vs 10). Otimizar onboarding. Email drip campaigns. |
| Regulador bloqueia scraping da DGSI | Muito baixa | Muito alto | Dados públicos por lei. Precedentes existem (juris.stj.pt). Contactar IGFEJ proativamente para parceria. |
| Stripe fees corroem margens a preço baixo | Baixa | Baixo | A 3.90€, Stripe leva ~8.5% (0.30€). Aceitável. Planos anuais reduzem fees por transação. |

### 10.6 Conclusão

O Togga deve posicionar-se como a alternativa moderna, acessível e profissional à DGSI — não como um produto premium para grandes escritórios (esse mercado já está ocupado por DataJuris/JusNet), mas como a ferramenta individual que qualquer profissional ou estudante de Direito em Portugal pode pagar sem pensar duas vezes.

**O pricing recomendado de 3.90€/mês (Pro) e 1.50€/mês (Estudante):**
- Maximiza receita total para o tamanho do mercado português
- Mantém a barreira de entrada tão baixa que a decisão de compra é individual e impulsiva
- Gera margens superiores a 90% graças a custos fixos mínimos
- Permite crescimento sustentável com break-even de ~15 subscritores
- Posiciona o Togga num espaço de mercado vazio (entre gratuito e premium legacy)

Com 1.000 subscritores (1.8% do mercado), o Togga gera ~35.000€/ano de lucro líquido. Com 2.500 (4.5%), gera ~93.000€. São números realistas para um produto que resolve um problema real e doloroso num mercado bem definido.

A jurisprudência portuguesa merece ser pesquisável no século XXI. E a um preço que qualquer jurista pode pagar.

---

*Documento gerado a 2026-04-13. Revisão recomendada a cada trimestre com base em dados reais de conversão e churn.*
