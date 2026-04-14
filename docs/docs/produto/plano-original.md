---
sidebar_position: 3
title: Plano Original
---

# JurisPortugal — Jurisprudência Portuguesa, Finalmente Legível

> **Uma plataforma moderna de pesquisa e consulta de jurisprudência portuguesa, construída para advogados, juristas, académicos e cidadãos que merecem melhor do que um site de 1998.**

---

## O Problema

A DGSI (dgsi.pt) é a principal base de dados de jurisprudência em Portugal. Contém mais de **400.000 acórdãos** de todos os tribunais superiores — STJ, STA, Tribunal Constitucional, Relações, Tribunais Centrais Administrativos e Julgados de Paz.

É também um dos piores sites da administração pública portuguesa.

### O que está mal

- **Interface dos anos 90** — tabelas HTML aninhadas, sem responsividade, ilegível em mobile
- **Pesquisa primitiva** — baseada em Lotus Notes/Domino, sem relevância, sem filtros combinados, sem sugestões
- **Leitura penosa** — acórdãos com milhares de palavras em blocos de texto sem formatação, sem destaque de termos pesquisados, sem índice interno
- **Navegação confusa** — dezenas de links para bases de dados separadas, sem forma unificada de pesquisar em todas
- **Sem funcionalidades modernas** — sem guardar pesquisas, sem alertas, sem citações cruzadas, sem anotações, sem partilha fácil
- **Encoding partido** — caracteres portugueses aparecem corrompidos (acentos, cedilhas)
- **Zero acessibilidade** — não cumpre standards WCAG, penaliza utilizadores com necessidades especiais

### Quem sofre com isto

- **Advogados** — perdem horas a pesquisar jurisprudência relevante para os seus casos
- **Magistrados** — dificuldade em verificar uniformidade de decisões
- **Académicos e investigadores** — impossível fazer análise jurisprudencial em escala
- **Estudantes de Direito** — barreira desnecessária à aprendizagem
- **Cidadãos** — que têm direito a compreender como funciona a justiça

---

## A Oportunidade de Mercado

### Portugal em números

- **~33.000 advogados** inscritos na Ordem dos Advogados
- **~2.000 magistrados** judiciais e do Ministério Público
- **~11.000 estudantes** de Direito em universidades portuguesas
- **~800 sociedades de advogados** registadas
- Mercado de legal tech em Portugal praticamente inexistente para jurisprudência

### Concorrência atual

| Plataforma | Cobertura | Pesquisa | UX | Preço |
|---|---|---|---|---|
| **DGSI.pt** | Todos os tribunais | Primitiva | Péssima | Gratuito |
| **juris.stj.pt** | Só STJ | Boa (ElasticSearch) | Razoável | Gratuito |
| **jurisprudencia.csm.org.pt** | Todos (ECLI) | Básica | Mediana | Gratuito |
| **jurisprudencia.pt** | Agregação parcial | Mediana | Aceitável | Gratuito |
| **Bases comerciais (Lex, VLex)** | Variável | Boa | Boa | €50-200/mês |

**Gap claro no mercado:** não existe uma plataforma que combine cobertura total, pesquisa moderna, UX excelente e funcionalidades profissionais a um preço acessível (ou gratuito com freemium).

### Modelo de negócio — €2/mês

**Princípio de pricing:** o preço tem de ser tão baixo que seja um no-brainer absoluto para qualquer pessoa ligada ao Direito. A €2/mês, é menos que um café por semana. Nenhum advogado, juiz ou estudante de Direito vai sequer pensar duas vezes. E a este preço, partilhar contas é absurdo — o incómodo de pedir a password a alguém vale mais que €2.

**Porque €2 e não €5 ou €10:**
A €2/mês, o mercado endereçável explode. Não são só advogados — são também estudantes, magistrados, solicitadores, juristas de empresa, académicos. A decisão de compra é impulsiva e individual: não precisa de aprovação de ninguém, é como uma app no telemóvel. A €10-15/mês, muitos partilhariam contas e estudantes não pagariam. A €2, toda a gente paga.

### Mercado endereçável total

| Segmento | Número | Fonte |
|---|---|---|
| Advogados com inscrição ativa | ~36.268 | OA / DGPJ (2024) |
| Magistrados judiciais | ~2.000 | CSM |
| Magistrados do Ministério Público | ~1.600 | CSMP |
| Estudantes de Direito (lic. + mestrado) | ~15.000 | DGES (estimativa via vagas anuais × duração) |
| Solicitadores, juristas de empresa, académicos | ~2.000 | Estimativa conservadora |
| **Total** | **~56.000** | |

57% dos advogados são mulheres. A tendência é de crescimento do número total de profissionais do Direito.

### Planos

**Plano Gratuito:**
Pesquisa e leitura de acórdãos, filtros básicos, 10 pesquisas/dia. Suficiente para uso esporádico. O objectivo é criar hábito e demonstrar valor.

**Plano Pro — €2/mês:**
Pesquisas ilimitadas, alertas de nova jurisprudência por área/descritor, pesquisas guardadas, anotações privadas em acórdãos, exportação formatada (PDF/DOCX para peças processuais), citações cruzadas, histórico completo de pesquisa. Funcionalidades pessoais que perdem valor se partilhadas.

**API (futuro) — por consumo:**
Acesso programático para legal tech, investigação académica, compliance.

### Defesas naturais contra partilha de contas

O preço é tão baixo (€2) que o esforço de partilhar não compensa. Sessão única ativa — login noutro dispositivo expira a anterior. Pesquisas guardadas, anotações e alertas são pessoais — misturar com as de outra pessoa destrói o valor. Sem plano de equipas, para não incentivar contas partilhadas em escritórios.

### Sweet spot e marcos financeiros

| Marco | Subscritores | Receita/mês | Lucro/mês | Lucro/ano | % do mercado |
|---|---|---|---|---|---|
| **Break-even** | 11 | €22 | ~€0 | ~€0 | 0.02% |
| **Salário mínimo (~€870)** | 445 | €890 | ~€870 | ~€10.400 | 0.8% |
| **Ordenado bom (~€2.500)** | 1.260 | €2.520 | ~€2.500 | ~€30.000 | 2.3% |
| **Dois ordenados (~€5.000)** | 2.530 | €5.060 | ~€5.000 | ~€60.000 | 4.5% |
| **Negócio a sério (~€10.000)** | 5.030 | €10.060 | ~€10.000 | ~€120.000 | 9.0% |
| **€20.000/mês** | 10.000 | €20.000 | ~€19.860 | ~€238.000 | 17.9% |

**Notas sobre os marcos:**
O break-even é de 11 clientes pagantes. Onze. A margem é >95% em qualquer cenário porque o custo de infra é fixo e mínimo (~€21/mês com Hetzner CX42). Para atingir um ordenado bom precisas de 1.260 subscritores — 2.3% de um mercado de 56.000 pessoas. A partir de ~5.000 subscritores (9% do mercado) tens um negócio que gera €120.000/ano de lucro líquido. E se chegares a 10.000 (18% do mercado), são quase €240.000/ano.

A grande vantagem do pricing a €2 é que precisas do dobro dos utilizadores para o mesmo revenue, mas o mercado endereçável é muito maior porque estudantes e magistrados entram na equação. E a conversão free→paid é muito mais fácil quando o preço é de €2.

### Custos de infraestrutura

| Cenário | Servidor | Custo total/mês |
|---|---|---|
| Arranque (0-200 users) | Hetzner CX32 (4 vCPU, 8 GB, 80 GB) | ~€13 |
| Crescimento (200-1.000 users) | Hetzner CX42 (8 vCPU, 16 GB, 160 GB) | ~€21 |
| Escala (1.000-3.000 users) | Hetzner CX52 (16 vCPU, 32 GB, 320 GB) | ~€60 |
| Escala+ (3.000-6.000 users) | Dedicado | ~€95 |
| Alto volume (6.000+ users) | Multi-server | ~€140+ |

Cloudflare free tier (CDN, DNS, DDoS, SSL), Let's Encrypt (SSL), Resend free tier (email transacional até 3.000/mês), Sentry e UptimeRobot free tiers (monitoring). O único custo real é o servidor.

**Receita adicional (futuro):**
Relatórios de análise jurisprudencial por área de prática. Integrações com software de gestão de escritórios (Lexis, JPSoft). Parcerias com universidades e centros de formação. API paga para developers e investigadores.

---

## Solução Técnica

### Fonte dos Dados

A DGSI não tem API pública. O site corre em IBM Lotus Notes/Domino e gera HTML estático sem proteções (sem CAPTCHAs, sem JavaScript dinâmico, sem login).

**Viabilidade do scraping: ALTA**
- URLs previsíveis e consistentes por tribunal
- Campos estruturados e repetitivos em todos os acórdãos
- Conteúdo público por obrigação legal (princípio da publicidade das decisões judiciais)
- Precedente: o juris.stj.pt já faz isto para o STJ com sucesso

### Arquitetura Proposta

```
┌─────────────────────────────────────────────────────────────┐
│                        FRONTEND                             │
│  React/Next.js · Pesquisa · Leitura · Dashboard · Mobile   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                    ┌──────▼──────┐
                    │   REST API  │
                    │  (FastAPI)  │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────────┐
              │            │                │
     ┌────────▼───┐  ┌─────▼──────┐  ┌─────▼──────┐
     │ PostgreSQL │  │ Meilisearch│  │   Redis     │
     │  (dados)   │  │ (pesquisa) │  │  (cache)    │
     └────────────┘  └────────────┘  └────────────┘
              ▲
              │
     ┌────────┴────────┐
     │    CRAWLER       │
     │  (Scrapy/Python) │
     │  Job diário      │
     └────────┬────────┘
              │
              ▼
        ┌──────────┐
        │  DGSI.pt │
        └──────────┘
```

### Stack Tecnológica

| Camada | Tecnologia | Justificação |
|---|---|---|
| **Crawler** | Python + Scrapy | Robusto, async, respeita robots.txt, retry automático |
| **Base de dados** | PostgreSQL | Full-text search nativo em PT, JSONB para metadados flexíveis |
| **Motor de pesquisa** | Meilisearch | Typo-tolerant, faceted search, mais simples que ElasticSearch, excelente para PT |
| **API** | FastAPI (Python) | Async, auto-documentação OpenAPI, validação com Pydantic |
| **Frontend** | Next.js + React | SSR para SEO, excelente performance, ecossistema rico |
| **Cache** | Redis | Pesquisas frequentes, sessões, rate limiting |
| **Infraestrutura** | VPS (Hetzner/OVH) | €20-40/mês para começar, escala verticalmente |

### Modelo de Dados

```sql
-- Tabela principal
CREATE TABLE acordaos (
    id              SERIAL PRIMARY KEY,
    tribunal        VARCHAR(10) NOT NULL,    -- STJ, STA, TRP, TRL, etc.
    processo        VARCHAR(100) NOT NULL,   -- Número do processo
    data_sessao     DATE,                    -- Data do acórdão
    relator         VARCHAR(200),            -- Nome do relator
    area_direito    VARCHAR(50),             -- Civil, Penal, Fiscal, etc.
    sumario         TEXT,                    -- Sumário do acórdão
    texto_integral  TEXT,                    -- Texto completo
    decisao         TEXT,                    -- Dispositivo/decisão
    votacao         VARCHAR(500),            -- Unanimidade, vencidos, etc.
    
    -- Metadados de ingestão
    url_original    VARCHAR(500) NOT NULL,   -- Link na DGSI
    hash_conteudo   VARCHAR(64),             -- Para detetar alterações
    data_scraping   TIMESTAMP DEFAULT NOW(),
    
    -- Pesquisa full-text
    search_vector   TSVECTOR,               -- Gerado automaticamente
    
    UNIQUE(tribunal, processo)
);

-- Descritores (tags jurídicas)
CREATE TABLE descritores (
    id          SERIAL PRIMARY KEY,
    nome        VARCHAR(300) UNIQUE NOT NULL
);

-- Relação N:N
CREATE TABLE acordao_descritores (
    acordao_id   INT REFERENCES acordaos(id),
    descritor_id INT REFERENCES descritores(id),
    PRIMARY KEY (acordao_id, descritor_id)
);

-- Legislação citada
CREATE TABLE legislacao_citada (
    id          SERIAL PRIMARY KEY,
    acordao_id  INT REFERENCES acordaos(id),
    referencia  VARCHAR(500),   -- Ex: "Art. 483.º do Código Civil"
    diploma     VARCHAR(300)    -- Ex: "Código Civil"
);

-- Citações cruzadas entre acórdãos
CREATE TABLE citacoes (
    acordao_id      INT REFERENCES acordaos(id),
    citado_id       INT REFERENCES acordaos(id),
    PRIMARY KEY (acordao_id, citado_id)
);

-- Índice de pesquisa
CREATE INDEX idx_acordaos_search ON acordaos USING GIN(search_vector);
CREATE INDEX idx_acordaos_tribunal ON acordaos(tribunal);
CREATE INDEX idx_acordaos_data ON acordaos(data_sessao DESC);
CREATE INDEX idx_acordaos_relator ON acordaos(relator);
```

### Pipeline de Scraping

```
1. DESCOBERTA
   Para cada tribunal (STJ, STA, TRP, TRL, TRC, TRG, TRE, TCAS, TCAN, TC, JP):
   ├── Listar todas as páginas de índice (paginação)
   └── Extrair URLs individuais de cada acórdão

2. EXTRAÇÃO
   Para cada URL de acórdão:
   ├── Download da página HTML
   ├── Parse dos campos (BeautifulSoup/lxml)
   │   ├── Processo, Data, Relator
   │   ├── Descritores
   │   ├── Sumário
   │   ├── Texto integral
   │   ├── Votação
   │   └── Legislação citada
   ├── Limpeza de encoding (ISO-8859-1 → UTF-8)
   └── Hash do conteúdo (para updates)

3. NORMALIZAÇÃO
   ├── Uniformizar nomes de relatores
   ├── Normalizar descritores (maiúsculas, variantes)
   ├── Extrair referências cruzadas a outros acórdãos
   ├── Classificar área do direito (regras + ML)
   └── Gerar search vectors (português)

4. ARMAZENAMENTO
   ├── Upsert em PostgreSQL
   ├── Indexar em Meilisearch
   └── Invalidar cache Redis

5. MANUTENÇÃO (job diário)
   ├── Verificar novos acórdãos nas páginas de índice
   ├── Re-scrape apenas novos/alterados (via hash)
   └── ~20-50 novos acórdãos/dia no total
```

### Estimativa de Volume

| Tribunal | Acórdãos | Tamanho estimado |
|---|---|---|
| STJ | ~73.000 | ~2 GB texto |
| STA | ~90.000 | ~2.5 GB texto |
| Relações (5) | ~172.000 | ~5 GB texto |
| TCA Sul/Norte | ~50.000 | ~1.5 GB texto |
| TC + TConf + JP | ~15.000 | ~0.5 GB texto |
| **Total** | **~400.000** | **~12 GB texto** |

Perfeitamente gerível. Um VPS com 32GB RAM e 200GB SSD aguenta tudo — base de dados, motor de pesquisa e API — sem stress.

---

## Funcionalidades do Produto

### MVP (Fase 1) — 6-8 semanas

- Pesquisa unificada em todos os tribunais
- Filtros por tribunal, data, área do direito, relator
- Página de leitura limpa e formatada com tipografia legível
- Destaque de termos pesquisados no texto
- Descritores clicáveis (pesquisa por tag)
- Design responsivo (mobile-first)
- Link para o original na DGSI

### Fase 2 — Funcionalidades Pro

- Pesquisas guardadas com alertas por email
- Anotações privadas em acórdãos
- Pastas/coleções de acórdãos
- Histórico de pesquisa
- Exportação (PDF formatado, DOCX, citação bibliográfica)
- Citações cruzadas entre acórdãos (grafo de referências)
- Estatísticas por relator/tribunal/área

### Fase 3 — Diferenciação

- Resumos automáticos com IA (sumário em linguagem simples)
- Pesquisa semântica ("acórdãos sobre responsabilidade de administradores por dívidas fiscais da sociedade")
- Análise de tendências jurisprudenciais por tema
- API pública para developers e investigadores
- Comparação de posições entre tribunais sobre o mesmo tema
- Sugestão de jurisprudência relevante para um caso descrito pelo utilizador

---

## Considerações Legais

### Licitude do scraping

- Os acórdãos são **informação pública** por imposição constitucional e legal (princípio da publicidade das decisões judiciais — art. 206.º CRP)
- O CSM tem uma **política de publicação universal** das decisões judiciais
- Portugal implementou o **ECLI** (European Case Law Identifier) precisamente para facilitar o acesso e reutilização da jurisprudência
- Não há termos de serviço na DGSI que proíbam scraping
- Precedente claro: juris.stj.pt e jurisprudencia.pt já fazem isto

### Proteção de dados

- Respeitar a pseudonimização/anonimização já feita nos acórdãos publicados
- Não indexar ou destacar dados pessoais que possam ter escapado à anonimização
- Cumprir RGPD no que toca a dados de utilizadores da plataforma

### Propriedade intelectual

- Decisões judiciais não estão protegidas por direitos de autor (art. 7.º, n.º 1, al. a) do Código do Direito de Autor)
- A base de dados em si (organização, índices, funcionalidades) é obra original protegida

---

## Roadmap

| Fase | Prazo | Entregável |
|---|---|---|
| **Semana 1-2** | Crawler + BD | Scripts de scraping para todos os tribunais, base PostgreSQL preenchida |
| **Semana 3-4** | Motor de pesquisa | Meilisearch configurado, API básica com FastAPI |
| **Semana 5-6** | Frontend MVP | Interface de pesquisa e leitura, responsive |
| **Semana 7-8** | Polishing + Deploy | Performance, SEO, analytics, deploy em produção |
| **Mês 3-4** | Funcionalidades Pro | Contas, alertas, anotações, exportação |
| **Mês 5-6** | IA + Analytics | Resumos automáticos, pesquisa semântica, estatísticas |

---

## Custos Estimados (Arranque)

| Item | Custo mensal |
|---|---|
| VPS (Hetzner CX32 → CX42) | €7-17 |
| Domínio .pt | ~€0.83 (€10/ano) |
| Backups (20% do servidor) | €1-3 |
| Cloudflare, SSL, email, monitoring | €0 (free tiers) |
| **Total infraestrutura** | **~€13-21/mês** |

Break-even: **11 clientes Pro** a €2/mês. A maior parte do investimento é tempo de desenvolvimento, não infraestrutura.

---

## Porquê agora?

1. **O CSM está a investir em digitalização** — o Projeto Iris e o portal ECLI mostram que há vontade institucional de melhorar o acesso à jurisprudência
2. **Legal tech está a crescer em Portugal** — mas focada em gestão processual, não em pesquisa jurisprudencial
3. **IA generativa muda o jogo** — resumos automáticos e pesquisa semântica são agora possíveis a custo marginal
4. **O incumbente é fraquíssimo** — a DGSI não vai melhorar tão cedo (corre em Lotus Notes desde os anos 90)
5. **Obrigação europeia** — a Diretiva Open Data (2019/1024) empurra para a abertura de dados do sector público, incluindo jurisprudência

---

## Resumo Executivo

**JurisPortugal** é uma plataforma de pesquisa de jurisprudência portuguesa que resolve um problema real e doloroso: a DGSI é inutilizável. Com ~400.000 acórdãos extraídos e indexados com tecnologia moderna, oferecemos pesquisa rápida, leitura legível e funcionalidades que os profissionais do Direito precisam no dia-a-dia.

O mercado endereçável é de ~56.000 pessoas: 36.268 advogados ativos, ~3.600 magistrados, ~15.000 estudantes de Direito e ~2.000 outros profissionais jurídicos. A €2/mês, o preço é um no-brainer absoluto — menos que um café por semana. É tão barato que ninguém partilha contas, a decisão de compra é individual e instantânea, e estudantes e magistrados também pagam. Com margem >95%, precisamos de apenas 11 clientes para o break-even, 1.260 (2.3% do mercado) para um ordenado bom, e 5.000 (9% do mercado) para um negócio de €120.000/ano.

**Custo de arranque:** ~€13-21/mês de infraestrutura + 6-8 semanas de desenvolvimento.
**Break-even:** 11 clientes pagantes.
**Mercado:** ~56.000 profissionais e estudantes de Direito em Portugal.

A justiça portuguesa merece ser consultável no século XXI.
