---
sidebar_position: 2
title: PRD — Requisitos do Produto
---

# PRD — Togga

> Togga — Jurisprudência portuguesa, finalmente legível.

**Versão:** 1.0
**Data:** 2026-04-12
**Autor:** Pedro (Product Owner)
**Estado:** Draft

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

---

## 1. Visão e Objetivos

### Visão
Tornar a jurisprudência portuguesa acessível, pesquisável e legível para qualquer pessoa — desde o advogado sénior ao estudante de primeiro ano.

### Objetivos de negócio
- **OBJ-1:** Atingir 1.000 utilizadores registados nos primeiros 3 meses após lançamento
- **OBJ-2:** Converter 5% dos utilizadores free em Pro (€2/mês) nos primeiros 6 meses
- **OBJ-3:** Atingir break-even (11 subscritores Pro) no primeiro mês
- **OBJ-4:** Atingir 1.260 subscritores Pro (2.3% do mercado) em 12 meses
- **OBJ-5:** Ser referência como a melhor experiência de pesquisa de jurisprudência em Portugal

### Objetivos de produto
- **OBJ-P1:** Indexar 100% dos acórdãos disponíveis na DGSI (~404.643 documentos)
- **OBJ-P2:** Tempo de pesquisa \&lt; 200ms para qualquer query
- **OBJ-P3:** Leitura legível e formatada em qualquer dispositivo
- **OBJ-P4:** Atualização diária automática de novos acórdãos

---

## 2. Personas

### P1 — Ana, Advogada (35 anos)
- **Contexto:** Advogada civilista num escritório de 5 pessoas em Lisboa. Pesquisa jurisprudência diariamente para fundamentar peças processuais.
- **Dor principal:** Perde 30-60 minutos por pesquisa na DGSI. A pesquisa não ordena por relevância, não consegue combinar filtros, e a leitura dos acórdãos é penosa.
- **Necessidades:** Pesquisa rápida e precisa, filtros combinados (tribunal + data + área), exportação formatada para colar em peças, guardar pesquisas recorrentes, alertas para temas que acompanha.
- **Disposição a pagar:** €2/mês é irrelevante — gasta mais em café por dia. Pagaria até €10, mas a €2 nem pensa.
- **Plano:** Pro

### P2 — Ricardo, Magistrado (52 anos)
- **Contexto:** Juiz desembargador no TRP. Precisa de verificar uniformidade de decisões antes de redigir acórdãos.
- **Dor principal:** Não consegue pesquisar eficazmente em vários tribunais simultaneamente. A DGSI obriga a pesquisar base a base.
- **Necessidades:** Pesquisa unificada cross-tribunal, citações cruzadas (que acórdãos citam qual), filtro por relator e secção, comparação de posições.
- **Disposição a pagar:** Institucionalmente complicado. Usaria como utilizador individual a €2/mês.
- **Plano:** Pro

### P3 — Mariana, Estudante de Direito (22 anos)
- **Contexto:** 4.º ano de Direito na UC. Está a escrever a tese de mestrado sobre responsabilidade civil médica.
- **Dor principal:** A DGSI é incompreensível. Não sabe que bases pesquisar, os resultados são aleatórios, não consegue ler acórdãos no telemóvel.
- **Necessidades:** Interface intuitiva, pesquisa que "simplesmente funciona", leitura legível no mobile, descritores como ponto de entrada, preço acessível a estudante.
- **Disposição a pagar:** €2/mês é aceitável. €5 já pensaria duas vezes. €10 pediria à colega para partilhar conta.
- **Plano:** Free → Pro quando precisar de guardar pesquisas

### P4 — Professor Doutor Sousa, Académico (60 anos)
- **Contexto:** Professor catedrático de Direito Penal. Orienta teses e publica regularmente.
- **Dor principal:** Impossível fazer análise jurisprudencial em escala. Não há forma de ver tendências, contar decisões por tema, exportar dados.
- **Necessidades:** Estatísticas por tribunal/relator/área/período, exportação de dados, pesquisa avançada, eventualmente API.
- **Disposição a pagar:** €2/mês sem hesitar. API paga seria ideal para investigação.
- **Plano:** Pro (futuro: API)

### P5 — Cidadão Curioso (qualquer idade)
- **Contexto:** Quer saber como os tribunais decidiram casos semelhantes ao seu (divórcio, acidente, vizinhança).
- **Dor principal:** A DGSI é impenetrável para não-juristas.
- **Necessidades:** Pesquisa simples por palavras-chave, leitura do sumário num português compreensível, interface não intimidante.
- **Disposição a pagar:** Improvável. Utilizador free esporádico, mas gera tráfego e SEO.
- **Plano:** Free

---

## 3. Requisitos Funcionais (FR)

### 3.1 — Ingestão de Dados (Crawler)

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-01** | O sistema deve extrair acórdãos de todas as 15 bases DGSI (STJ, STA, TC, TConf, TRP, TRL, TRC, TRG, TRE, TCAS, TCAN, MPTCAS, JP, CCA) | Must | MVP |
| **FR-02** | Para cada acórdão, o sistema deve extrair: processo, data, relator, descritores, sumário, texto integral, votação, meio processual, decisão, legislação citada, jurisprudência citada | Must | MVP |
| **FR-03** | O sistema deve converter encoding ISO-8859-1 para UTF-8 corretamente (acentos, cedilhas) | Must | MVP |
| **FR-04** | O sistema deve normalizar datas de MM/DD/YYYY para YYYY-MM-DD | Must | MVP |
| **FR-05** | O sistema deve gerar hash SHA-256 do conteúdo para detetar alterações | Must | MVP |
| **FR-06** | O sistema deve fazer upsert (insert ou update se hash diferente, skip se igual) | Must | MVP |
| **FR-07** | O sistema deve respeitar rate limiting (max 1 req/s, obey robots.txt) | Must | MVP |
| **FR-08** | O sistema deve correr um job diário para detetar novos acórdãos (~40/dia) | Must | MVP |
| **FR-09** | O sistema deve normalizar nomes de descritores (maiúsculas, variantes) | Should | MVP |
| **FR-10** | O sistema deve extrair citações cruzadas entre acórdãos (referências a outros processos) | Should | F2 |
| **FR-11** | O sistema deve normalizar nomes de relatores (variantes ortográficas) | Should | F2 |
| **FR-12** | Cada spider deve ter testes de regressão com HTML fixtures reais (mín. 3 acórdãos por tribunal: simples, complexo, edge case) | Must | MVP |
| **FR-13** | Acórdãos sem texto integral devem mostrar o sumário com aviso "Texto integral não disponível" e link para o original na DGSI | Must | MVP |

### 3.2 — Pesquisa

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-20** | O sistema deve permitir pesquisa full-text em todos os acórdãos de todos os tribunais | Must | MVP |
| **FR-21** | A pesquisa deve ser typo-tolerant (tolerar erros ortográficos) | Must | MVP |
| **FR-22** | A pesquisa deve suportar filtros combinados: tribunal, data (range), área temática, relator, meio processual, decisão | Must | MVP |
| **FR-23** | Os resultados devem ser ordenados por relevância (default) ou por data | Must | MVP |
| **FR-24** | Os resultados devem mostrar highlight dos termos pesquisados no sumário | Must | MVP |
| **FR-25** | O sistema deve suportar pesquisa faceted (contagens por tribunal, área, etc. nos resultados) | Should | MVP |
| **FR-26** | O sistema deve suportar autocomplete de descritores na barra de pesquisa | Should | MVP |
| **FR-27** | O sistema deve suportar sinónimos jurídicos portugueses (ex: "STJ" = "Supremo Tribunal de Justiça", "CC" = "Código Civil") | Should | MVP |
| **FR-28** | O sistema deve suportar pesquisa por processo (número exato ou parcial) | Must | MVP |
| **FR-29** | O sistema deve suportar paginação de resultados (20 por página, configurável até 100) | Must | MVP |
| **FR-30** | O sistema deve suportar pesquisa semântica (linguagem natural) | Could | F3 |

### 3.3 — Leitura de Acórdãos

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-40** | Cada acórdão deve ter uma página própria com URL permanente e legível | Must | MVP |
| **FR-41** | O texto do acórdão deve ser apresentado com tipografia legível (font-size, line-height, max-width adequados) | Must | MVP |
| **FR-42** | Os termos pesquisados devem estar destacados no texto integral | Must | MVP |
| **FR-43** | Os descritores devem ser clicáveis (pesquisar por descritor) | Must | MVP |
| **FR-44** | Todos os acórdãos devem ter link visível e proeminente para o original na DGSI. O link deve estar no topo da página (junto aos metadados), não escondido no fundo. Serve como mecanismo de confiança — o utilizador pode verificar a qualquer momento que o conteúdo é fidedigno e inalterado | Must | MVP |
| **FR-45** | O acórdão deve mostrar metadados estruturados: processo, tribunal, data, relator, votação, área temática, meio processual, decisão | Must | MVP |
| **FR-46** | Acórdãos longos devem ter índice interno navegável (se estruturados com numeração romana) | Should | MVP |
| **FR-47** | O sistema deve mostrar legislação citada com links (quando possível) | Should | F2 |
| **FR-48** | O sistema deve mostrar citações cruzadas (outros acórdãos que citam este e que este cita) | Should | F2 |
| **FR-49** | O sistema deve permitir exportação do acórdão em PDF formatado e DOCX | Should | F2 |
| **FR-50** | O sistema deve gerar citação bibliográfica copiável (NP 405, APA) | Could | F2 |

### 3.4 — Navegação e Descoberta

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-60** | O sistema deve ter uma homepage com barra de pesquisa central proeminente | Must | MVP |
| **FR-61** | O sistema deve listar todos os tribunais com contagem de acórdãos | Must | MVP |
| **FR-62** | O sistema deve permitir navegar por tribunal (listagem filtrada) | Must | MVP |
| **FR-63** | O sistema deve mostrar acórdãos recentes (últimos adicionados) | Should | MVP |
| **FR-64** | O sistema deve mostrar estatísticas gerais (total de acórdãos, por tribunal, range de datas) | Should | MVP |
| **FR-65** | O sistema deve listar top descritores (tags mais frequentes) | Should | MVP |
| **FR-66** | O sistema deve mostrar estatísticas por relator/tribunal/área (gráficos) | Could | F2 |

### 3.5 — Contas de Utilizador e Autenticação

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-70** | O sistema deve permitir registo com email + password | Must | MVP |
| **FR-71** | O sistema deve suportar login com sessão única ativa (login noutro dispositivo invalida sessão anterior) | Must | MVP |
| **FR-72** | O sistema deve suportar recuperação de password por email | Must | MVP |
| **FR-73** | Utilizadores free devem estar limitados a 10 pesquisas/dia (reset à meia-noite) | Must | MVP |
| **FR-74** | A pesquisa sem conta deve retornar resultados com sumário truncado (primeiras 2 linhas) + CTA para registo. Sem rate limit por IP (complexidade excessiva com IPs partilhados). Páginas individuais de acórdão acessíveis sem conta para SEO | Should | MVP |
| **FR-75** | O sistema deve mostrar mensagem clara quando o limite é atingido, com CTA para upgrade | Must | MVP |

### 3.6 — Funcionalidades Pro (Subscrição)

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-80** | O sistema deve permitir subscrição Pro a €2/mês ou €20/ano via Stripe | Must | MVP |
| **FR-81** | Stripe deve aceitar cartão (Visa/Mastercard) e MB WAY | Must | MVP |
| **FR-82** | O cancelamento deve manter acesso Pro até ao fim do período pago | Must | MVP |
| **FR-83** | Pro: pesquisas ilimitadas | Must | MVP |
| **FR-84** | Pro: guardar pesquisas com nome e filtros | Must | F2 |
| **FR-85** | Pro: alertas por email quando há novos acórdãos para pesquisas guardadas (diário ou semanal) | Must | F2 |
| **FR-86** | Pro: anotações privadas em acórdãos (texto + cor) | Should | F2 |
| **FR-87** | Pro: coleções/pastas para organizar acórdãos | Should | F2 |
| **FR-88** | Pro: histórico completo de pesquisa | Should | F2 |
| **FR-89** | Pro: exportação de acórdãos em PDF/DOCX formatado | Should | F2 |

### 3.7 — API (Futuro)

| ID | Requisito | Prioridade | Fase |
|---|---|---|---|
| **FR-90** | O sistema deve expor uma REST API documentada (OpenAPI/Swagger) | Must | MVP (interna) |
| **FR-91** | A API pública deve suportar autenticação por API key | Could | F3 |
| **FR-92** | A API pública deve ter rate limiting por plano | Could | F3 |

---

## 4. Requisitos Não-Funcionais (NFR)

### 4.1 — Performance

| ID | Requisito | Métrica |
|---|---|---|
| **NFR-01** | Tempo de resposta da pesquisa | \&lt; 200ms (p95) para qualquer query |
| **NFR-02** | Tempo de carregamento da página de acórdão | \&lt; 1s (com texto integral completo) |
| **NFR-03** | Tempo de carregamento da homepage | \&lt; 500ms (LCP) |
| **NFR-04** | Indexação de novos acórdãos | \&lt; 5 minutos para batch diário (~40 docs) |
| **NFR-05** | Capacidade de crawling | ~1 request/segundo (rate-limited por respeito ao servidor DGSI) |

### 4.2 — Escalabilidade

| ID | Requisito | Métrica |
|---|---|---|
| **NFR-10** | Volume de dados | Suportar 500.000+ acórdãos (margem de crescimento) |
| **NFR-11** | Utilizadores concorrentes | Suportar 500 utilizadores concorrentes num único servidor |
| **NFR-12** | Crescimento | Escalar verticalmente (upgrade de VPS) até 10.000 utilizadores ativos |

### 4.3 — Disponibilidade e Fiabilidade

| ID | Requisito | Métrica |
|---|---|---|
| **NFR-20** | Uptime | 99.5% (máx. ~44h de downtime/ano) |
| **NFR-21** | Backup | Backup diário da BD, retenção de 30 dias |
| **NFR-22** | Recuperação | RTO \&lt; 4h, RPO \&lt; 24h |
| **NFR-23** | Crawler resilience | Retry automático 3x em caso de falha, cache HTTP para recomeçar |

### 4.4 — Segurança

| ID | Requisito |
|---|---|
| **NFR-30** | Passwords armazenadas com bcrypt (cost factor ≥ 12) |
| **NFR-31** | Comunicação HTTPS obrigatória (TLS 1.2+) |
| **NFR-32** | Proteção contra SQL injection (queries parametrizadas) |
| **NFR-33** | Proteção contra XSS (sanitização de output, CSP headers) |
| **NFR-34** | Rate limiting na API (proteção contra abuso) |
| **NFR-35** | Webhooks Stripe validados por assinatura |
| **NFR-36** | Conformidade RGPD para dados de utilizadores |
| **NFR-37** | Não indexar ou destacar dados pessoais que possam ter escapado à anonimização nos acórdãos |

### 4.5 — UX e Acessibilidade

| ID | Requisito |
|---|---|
| **NFR-40** | Design responsivo — mobile-first, funcional em qualquer ecrã ≥ 320px |
| **NFR-41** | Conformidade WCAG 2.1 nível AA |
| **NFR-42** | Suporte a modo escuro (Fase 2) |
| **NFR-43** | Interface em Português de Portugal (pt-PT) |
| **NFR-44** | Tipografia otimizada para leitura longa (acórdãos com milhares de palavras) |

### 4.6 — SEO

| ID | Requisito |
|---|---|
| **NFR-50** | Cada acórdão deve ter URL permanente, semântico e indexável |
| **NFR-51** | Server-side rendering (SSR) para páginas de acórdão |
| **NFR-52** | Meta tags e Open Graph para partilha em redes sociais |
| **NFR-53** | Sitemap XML gerado automaticamente |
| **NFR-54** | Schema.org/LegalCase markup para rich snippets |

### 4.7 — Observabilidade

| ID | Requisito |
|---|---|
| **NFR-60** | Logging estruturado em todos os componentes (crawler, API, frontend) |
| **NFR-61** | Alertas automáticos: crawler falhou (0 novos em 48h), disco > 80%, API > 2s, serviço down |
| **NFR-62** | Métricas de utilização: pesquisas/dia, acórdãos vistos, conversões free→Pro |
| **NFR-63** | Error tracking com Sentry (API e frontend) |

---

## 5. Constraints (CON)

### 5.1 — Técnicas

| ID | Constraint | Razão |
|---|---|---|
| **CON-01** | Stack: Python (Scrapy + FastAPI) + PostgreSQL + Meilisearch + Redis + Next.js/React | Decisão de arquitetura já tomada — equilíbrio entre performance, ecossistema e capacidade do developer |
| **CON-02** | Crawling rate-limited a 1 req/s por tribunal | Respeito pelo servidor DGSI — não queremos ser bloqueados |
| **CON-03** | Scraping inicial demora ~5-7 dias | Consequência do rate limiting. Não há atalho sem arriscar bloqueio |
| **CON-04** | Encoding source é ISO-8859-1 | A DGSI serve Latin-1. Toda a pipeline deve converter para UTF-8 |
| **CON-05** | HTML da DGSI é inconsistente entre tribunais | Tabelas aninhadas, labels com variantes, espaços antes de ":", bold inconsistente |
| **CON-06** | Docker Compose para orchestration local e produção | Simplifica setup e deploy. Sem Kubernetes — overkill para esta escala |
| **CON-07** | Desenvolvimento do crawler segue ordem: STJ primeiro (maior e mais bem estruturado) → generalizar para restantes tribunais | Permite validar parser e pipeline com dados reais antes de escalar. STJ serve como dataset de desenvolvimento para pesquisa e frontend |
| **CON-08** | PostgreSQL usa schemas separados: `public` (acórdãos, descritores, citações) e `app` (users, anotações, pagamentos, sessões) | Facilita backups seletivos, conformidade RGPD (apagar dados de user sem tocar nos acórdãos), e eventual separação de serviços |
| **CON-09** | Redis no MVP usado apenas para rate limiting e sessões. Cache de pesquisa adicionado na Fase 2 quando houver dados de performance reais | Evita complexidade prematura — Meilisearch já é rápido para o volume esperado |

### 5.2 — Negócio

| ID | Constraint | Razão |
|---|---|---|
| **CON-10** | Preço fixo de €2/mês (€20/ano com desconto) | Decisão estratégica — maximizar adoção, minimizar fricção de compra |
| **CON-11** | Sem plano de equipas | Intencionalmente — para não incentivar partilha de contas em escritórios |
| **CON-12** | Sessão única ativa (anti-partilha) | Reforça o modelo de subscrição individual |
| **CON-13** | 10 pesquisas/dia no plano free | Suficiente para demonstrar valor, insuficiente para uso profissional diário |
| **CON-14** | Todos os acórdãos devem ter link proeminente para o original na DGSI — estratégia de confiança | O Togga é novo e desconhecido. Juristas são profissionais exigentes que precisam de confiar que o conteúdo é fidedigno. O link para a DGSI permite verificação imediata e posiciona o Togga como camada de leitura sobre a fonte oficial, não como substituição. À medida que a confiança cresce, o link continua a existir mas perde relevância |

### 5.3 — Legais

| ID | Constraint | Razão |
|---|---|---|
| **CON-20** | Acórdãos são informação pública (art. 206.º CRP) | Base legal para scraping — princípio da publicidade das decisões judiciais |
| **CON-21** | Decisões judiciais sem direitos de autor (art. 7.º CDADC) | Podemos reproduzir e indexar livremente |
| **CON-22** | Respeitar pseudonimização dos acórdãos publicados | Não reverter anonimização feita pelos tribunais |
| **CON-23** | Conformidade RGPD para dados dos utilizadores | Política de privacidade, direito ao apagamento, minimização de dados |
| **CON-24** | Sem robots.txt restritivo na DGSI (verificar periodicamente) | Atualmente sem restrições. Monitorizar mudanças |

### 5.4 — Infraestrutura

| ID | Constraint | Razão |
|---|---|---|
| **CON-30** | Budget máximo de infraestrutura: €30/mês no arranque | Projeto bootstrapped — custos mínimos até haver receita |
| **CON-31** | Hosting em Hetzner (datacenter EU — Falkenstein/Helsinki) | Melhor relação preço/performance na Europa, conformidade RGPD (dados na UE) |
| **CON-32** | Armazenamento estimado: ~35 GB (PostgreSQL + Meilisearch) | Precisa de VPS com mínimo 60 GB SSD e 16 GB RAM para conforto |
| **CON-33** | Single-server architecture (inicialmente) | Escala vertical até ~10.000 utilizadores. Multi-server só se/quando necessário |

---

## 6. User Stories

### Epic 1 — Ingestão de Dados

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-01** | Como sistema, devo extrair todos os acórdãos da DGSI para que os utilizadores possam pesquisar jurisprudência | - Scraping das 15 bases DGSI<br/>- Todos os campos extraídos corretamente<br/>- Encoding UTF-8 correto<br/>- ~404.000 acórdãos na BD |
| **US-02** | Como sistema, devo atualizar a BD diariamente para que os novos acórdãos estejam disponíveis | - Job cron às 06:00<br/>- Deteta novos acórdãos (hash comparison)<br/>- Upsert sem duplicados<br/>- Indexa automaticamente no Meilisearch |
| **US-03** | Como administrador, quero ver estatísticas do crawling para monitorizar a saúde da ingestão | - Total por tribunal<br/>- Novos/dia<br/>- Erros/falhas<br/>- Último run com sucesso |

### Epic 2 — Pesquisa

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-10** | Como utilizador, quero pesquisar por palavras-chave em todos os tribunais para encontrar jurisprudência relevante | - Pesquisa full-text com typo-tolerance<br/>- Resultados ordenados por relevância<br/>- \&lt; 200ms de resposta<br/>- Highlight nos termos |
| **US-11** | Como utilizador, quero filtrar resultados por tribunal, data, área e relator para refinar a pesquisa | - Filtros combináveis<br/>- Contagem de resultados por filtro (facets)<br/>- Filtros preservados na URL (shareable) |
| **US-12** | Como utilizador, quero pesquisar por número de processo para encontrar um acórdão específico | - Match exato ou parcial<br/>- Resultado direto se match único |
| **US-13** | Como utilizador, quero ver sugestões de descritores enquanto escrevo para descobrir termos jurídicos relevantes | - Autocomplete a partir de 2 caracteres<br/>- Descritores ordenados por frequência |

### Epic 3 — Leitura

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-20** | Como utilizador, quero ler um acórdão de forma legível e bem formatada | - Tipografia legível (serif/sans-serif, 18px+, 1.6+ line-height)<br/>- Max-width ~700px para leitura confortável<br/>- Metadados estruturados no topo |
| **US-21** | Como utilizador, quero ver os termos da minha pesquisa destacados no texto para encontrar rapidamente o que procuro | - `<mark>` nos termos pesquisados<br/>- Botão "seguinte ocorrência" para navegar |
| **US-22** | Como utilizador, quero clicar num descritor para ver todos os acórdãos com esse descritor | - Descritores como badges clicáveis<br/>- Redireciona para pesquisa filtrada |
| **US-23** | Como utilizador, quero aceder ao acórdão original na DGSI para referência | - Link visível para URL original<br/>- Abre em nova tab |
| **US-24** | Como utilizador mobile, quero ler acórdãos confortavelmente no telemóvel | - Layout responsivo<br/>- Texto legível sem zoom<br/>- Filtros colapsáveis em mobile |

### Epic 4 — Navegação e Descoberta

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-30** | Como utilizador, quero ver a homepage com uma barra de pesquisa central para começar imediatamente | - Pesquisa centrada e proeminente<br/>- Sugestões de pesquisas populares<br/>- Stats resumidas |
| **US-31** | Como utilizador, quero navegar por tribunal para explorar jurisprudência de um tribunal específico | - Lista de tribunais com contagem<br/>- Página por tribunal com listagem e filtros |
| **US-32** | Como utilizador, quero ver os acórdãos mais recentes para estar atualizado | - Lista dos últimos 20 adicionados<br/>- Filtráveis por tribunal |

### Epic 5 — Contas e Autenticação

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-40** | Como visitante, quero criar uma conta para aceder a funcionalidades personalizadas | - Registo com email + password<br/>- Validação de email<br/>- Password com min. 8 caracteres |
| **US-41** | Como utilizador, quero fazer login para aceder à minha conta | - Login com email + password<br/>- Sessão persistente (30 dias)<br/>- Sessão única (login noutro dispositivo invalida anterior) |
| **US-42** | Como utilizador, quero recuperar a password caso a esqueça | - Email com link de reset<br/>- Link expira em 1h<br/>- Confirmação de alteração |
| **US-43** | Como utilizador free, quero ser informado quando atingir o limite de pesquisas | - Mensagem clara ao atingir 10/dia<br/>- Contador visível de pesquisas restantes<br/>- CTA para upgrade Pro com benefícios |

### Epic 6 — Funcionalidades Pro

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-50** | Como utilizador, quero subscrever o plano Pro para ter acesso ilimitado | - Checkout Stripe (cartão + MB WAY)<br/>- Ativação imediata após pagamento<br/>- Confirmação por email |
| **US-51** | Como utilizador Pro, quero guardar pesquisas para as repetir facilmente | - Guardar com nome + filtros<br/>- Lista de pesquisas guardadas<br/>- Re-executar com um clique |
| **US-52** | Como utilizador Pro, quero receber alertas quando há novos acórdãos para as minhas pesquisas guardadas | - Alerta diário ou semanal (configurável)<br/>- Email com top 5 novos resultados<br/>- Link direto para cada acórdão |
| **US-53** | Como utilizador Pro, quero anotar acórdãos para guardar as minhas notas | - Anotação de texto livre por acórdão<br/>- Cor da anotação (amarelo, azul, verde, vermelho)<br/>- Lista de "meus acórdãos anotados" |
| **US-54** | Como utilizador Pro, quero organizar acórdãos em coleções/pastas | - Criar coleções com nome e descrição<br/>- Adicionar/remover acórdãos<br/>- Ver todos os acórdãos de uma coleção |
| **US-55** | Como utilizador Pro, quero exportar acórdãos formatados para usar em peças processuais | - Exportação PDF com formatação profissional<br/>- Exportação DOCX editável<br/>- Incluir metadados e citação bibliográfica |
| **US-56** | Como utilizador Pro, quero cancelar a minha subscrição a qualquer momento | - Cancelamento self-service<br/>- Acesso mantido até fim do período pago<br/>- Confirmação por email |

### Epic 7 — SEO e Partilha

| ID | Story | Critérios de Aceitação |
|---|---|---|
| **US-60** | Como motor de pesquisa, devo poder indexar cada acórdão individualmente | - SSR em páginas de acórdão<br/>- URL semântico (ex: /acordao/stj/253-21)<br/>- Meta tags (title, description)<br/>- Schema.org markup |
| **US-61** | Como utilizador, quero partilhar um acórdão nas redes sociais | - Open Graph tags (título, sumário, imagem)<br/>- URL copiável com um clique |

---

## 7. Fora de Âmbito (MVP)

Os seguintes itens estão **explicitamente fora de âmbito** para o MVP. São candidatos para Fase 2/3:

- Resumos automáticos com IA (Fase 3)
- Pesquisa semântica / linguagem natural (Fase 3)
- Análise de tendências jurisprudenciais (Fase 3)
- API pública paga (Fase 3)
- Comparação de posições entre tribunais (Fase 3)
- Sugestão automática de jurisprudência para um caso (Fase 3)
- Plano de equipas / escritórios
- Aplicação mobile nativa (o web responsivo é suficiente)
- Integração com software de gestão de escritórios
- Multi-idioma (apenas pt-PT)

---

## 8. Métricas de Sucesso

### 8.1 — Métricas de Produto

| Métrica | Alvo (3 meses) | Alvo (12 meses) |
|---|---|---|
| Utilizadores registados | 1.000 | 5.000 |
| Subscritores Pro | 50 (5%) | 1.260 (25%) |
| Pesquisas/dia | 500 | 5.000 |
| Acórdãos indexados | 404.000 (100%) | 410.000+ |
| Tempo médio de pesquisa | \&lt; 200ms | \&lt; 150ms |
| Bounce rate (homepage) | \&lt; 40% | \&lt; 30% |

### 8.2 — Métricas de Negócio

| Métrica | Alvo (3 meses) | Alvo (12 meses) |
|---|---|---|
| MRR (Monthly Recurring Revenue) | €100 | €2.520 |
| Churn mensal | \&lt; 5% | \&lt; 3% |
| Conversão free → Pro | 5% | 10% |
| CAC (Cost of Acquisition) | €0 (orgânico/SEO) | < €5 |

### 8.3 — Métricas Técnicas

| Métrica | Alvo |
|---|---|
| Uptime | > 99.5% |
| Crawler success rate | > 99% |
| API p95 latency | \&lt; 200ms |
| Lighthouse score (mobile) | > 90 |
| Meilisearch indexing lag | \&lt; 5 min |

---

## 9. Riscos e Mitigações

| ID | Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|---|
| **R-01** | DGSI bloqueia o crawler (IP ban, rate limit) | Média | Alto | Rate limiting respeitoso (1 req/s), user-agent identificável, contacto disponível. Fallback: IPs rotativos ou contacto direto com DGSI |
| **R-02** | DGSI muda a estrutura HTML | Média | Médio | Parser modular por tribunal, testes de regressão no HTML, alertas de falha no crawling |
| **R-03** | Questões legais (DGSI/Estado contesta o scraping) | Baixa | Alto | Base legal sólida (art. 206.º CRP, art. 7.º CDADC), precedentes (juris.stj.pt). Preparar resposta jurídica fundamentada |
| **R-04** | Baixa adoção / dificuldade em atingir massa crítica | Média | Alto | Plano free generoso para criar hábito, SEO agressivo (cada acórdão indexável), marketing em comunidades jurídicas |
| **R-05** | Stripe rejeita conta (negócio de alto risco / baixo volume) | Baixa | Médio | Stripe aceita SaaS. Alternativa: Paddle, Lemon Squeezy, ou pagamento direto por MB Ref |
| **R-06** | Performance degradada com volume completo (~400k docs) | Baixa | Médio | Meilisearch otimizado para este volume. PostgreSQL com índices adequados. Monitorização desde dia 1 |
| **R-07** | Dados pessoais não anonimizados nos acórdãos | Média | Médio | Não destacar nem indexar padrões de dados pessoais (NIF, morada). Mecanismo de report para utilizadores sinalizarem |
| **R-08** | Developer burnout (projeto solo) | Média | Alto | Fases bem definidas, MVP focado, automatização máxima. Cada fase entrega valor independente |

---

## 10. Roadmap de Fases

### Fase 1 — MVP (Semanas 1-8)

```
Semanas 1-2: Crawler + Base de Dados
  - Setup PostgreSQL com schemas separados (public + app)
  - Docker Compose (PostgreSQL, Meilisearch, Redis)
  - Spider base + spider STJ (primeiro tribunal)
  - Parser de acórdãos com normalização + testes com HTML fixtures reais
  - Pipeline de armazenamento (upsert)
  - Scrape rápido de ~1.000 acórdãos STJ (dataset de desenvolvimento)
  - Início do scraping completo em background (~5-7 dias)
  - Generalizar spiders para restantes tribunais progressivamente

Semanas 3-4: Motor de Pesquisa + API
  - Setup Meilisearch com configuração otimizada (sinónimos, filtros, ranking)
  - Indexação dos dados disponíveis
  - API FastAPI: endpoints de pesquisa, acórdão, tribunais, descritores, stats
  - Redis para rate limiting e sessões

Semanas 5-6: Frontend
  - Setup Next.js 14+ (App Router) + Tailwind
  - Homepage com pesquisa central
  - Página de resultados com filtros e facets
  - Página de acórdão com leitura formatada
  - Tratamento de acórdãos sem texto integral (sumário + aviso + link DGSI)
  - Responsivo mobile-first

Semanas 7-8: Auth + Pagamentos + Deploy
  - Contas de utilizador (registo/login/recuperação)
  - Sessão única ativa (anti-partilha)
  - Rate limiting (free: 10 pesquisas/dia)
  - Stripe checkout (Pro €2/mês, €20/ano)
  - Pesquisa anónima com sumário truncado + CTA registo
  - SEO (SSR, meta tags, sitemap, Schema.org)
  - Deploy em Hetzner (Docker Compose com health checks)
  - Monitoring (Sentry, UptimeRobot)
  - Domínio + SSL + Cloudflare
```

### Fase 2 — Pro (Meses 3-4)

```
  - Pesquisas guardadas + alertas email (diário/semanal)
  - Anotações privadas em acórdãos (texto + cor)
  - Coleções/pastas de acórdãos
  - Histórico de pesquisa completo
  - Exportação PDF/DOCX formatado + citação bibliográfica
  - Citações cruzadas entre acórdãos
  - Cache de pesquisa com Redis (com dados de performance reais)
  - Modo escuro
```

### Fase 3 — Diferenciação (Meses 5-6+)

```
  - Resumos automáticos com IA
  - Pesquisa semântica
  - Tendências jurisprudenciais
  - API pública paga
  - Comparação cross-tribunal
  - Sugestão de jurisprudência
```

---

## Apêndice A — Tribunais e Bases DGSI

| Código | Tribunal | Base NSF | Docs estimados |
|---|---|---|---|
| STJ | Supremo Tribunal de Justiça | jstj.nsf | ~72.850 |
| STA | Supremo Tribunal Administrativo | jsta.nsf | ~89.508 |
| TC | Tribunal Constitucional (até 1998) | atco1.nsf | ~6.107 |
| TCONF | Tribunal de Conflitos | jcon.nsf | ~1.232 |
| TRP | Tribunal da Relação do Porto | jtrp.nsf | ~63.320 |
| TRL | Tribunal da Relação de Lisboa | jtrl.nsf | ~59.848 |
| TRC | Tribunal da Relação de Coimbra | jtrc.nsf | ~16.288 |
| TRG | Tribunal da Relação de Guimarães | jtrg.nsf | ~15.335 |
| TRE | Tribunal da Relação de Évora | jtre.nsf | ~17.763 |
| TCAS | Tribunal Central Administrativo Sul | jtca.nsf | ~30.059 |
| TCAN | Tribunal Central Administrativo Norte | jtcn.nsf | ~20.312 |
| MPTCAS | Ministério Público (TCA Sul) | mptcasul.nsf | ~4.307 |
| JP | Julgados de Paz | cajp.nsf | ~7.322 |
| CCA | Cláusulas Contratuais Abusivas | jdgpj.nsf | ~392 |
| **Total** | | | **~404.643** |

## Apêndice B — Campos por Acórdão

| Campo | Obrigatório | Tipo | Exemplo |
|---|---|---|---|
| tribunal | Sim | VARCHAR(10) | "STJ" |
| processo | Sim | VARCHAR(100) | "253/21.0T9FND.C1.S2" |
| data_sessao | Sim | DATE | 2026-03-25 |
| relator | Sim | VARCHAR(200) | "LOPES DA MOTA" |
| descritores | Sim | TEXT[] | ["RECURSO", "ABSOLVIÇÃO"] |
| sumario | Sim | TEXT | "I. O recurso tem por objeto..." |
| texto_integral | Não | TEXT | (texto completo, pode ter 50.000+ chars) |
| votacao | Não | VARCHAR(200) | "UNANIMIDADE" |
| meio_processual | Não | VARCHAR(200) | "RECURSO PENAL" |
| decisao_resumo | Não | VARCHAR(500) | "NEGADO PROVIMENTO" |
| area_tematica | Não | VARCHAR(100) | "Civil" |
| seccao | Não | VARCHAR(100) | "3.ª SECÇÃO" |
| n_convencional | Não | VARCHAR(100) | "JTRP000" |
| n_documento | Não | VARCHAR(200) | "RP202604091594/25.3T9..." |
| legislacao_nacional | Não | TEXT | "Art. 483.º do Código Civil" |
| jurisprudencia_nacional | Não | TEXT | Referências a outros acórdãos |
| legislacao_comunitaria | Não | TEXT | Legislação europeia citada |
| url_original | Sim | VARCHAR(500) | "https://www.dgsi.pt/jstj.nsf/..." |
