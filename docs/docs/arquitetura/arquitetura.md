---
sidebar_position: 1
title: Arquitetura Tecnica
---

# Arquitetura — Togga

> Documento de arquitetura técnica para a plataforma Togga.

**Versão:** 1.0
**Data:** 2026-04-13
**Autor:** Pedro (Architect / Full-stack Developer)
**Estado:** Draft
**Baseado em:** PRD v1.0

---

## Índice

1. [Visão Geral do Sistema](#1-visão-geral-do-sistema)
2. [Stack Tecnológica e Trade-offs](#2-stack-tecnológica-e-trade-offs)
3. [Arquitetura de Componentes](#3-arquitetura-de-componentes)
4. [Modelo de Dados](#4-modelo-de-dados)
5. [Contratos da API](#5-contratos-da-api)
6. [Crawler e Pipeline de Ingestão](#6-crawler-e-pipeline-de-ingestão)
7. [Motor de Pesquisa](#7-motor-de-pesquisa)
8. [Autenticação e Sessões](#8-autenticação-e-sessões)
9. [Pagamentos (Stripe)](#9-pagamentos-stripe)
10. [Infraestrutura e Deploy](#10-infraestrutura-e-deploy)
11. [Segurança](#11-segurança)
12. [Escalabilidade](#12-escalabilidade)
13. [Observabilidade](#13-observabilidade)
14. [Estrutura de Pastas do Projeto](#14-estrutura-de-pastas-do-projeto)
15. [Architecture Decision Records (ADRs)](#15-architecture-decision-records-adrs)

---

## 1. Visão Geral do Sistema

O Togga é composto por 4 subsistemas independentes que comunicam entre si:

```
                          ┌─────────────────────────────────┐
                          │          UTILIZADORES            │
                          │   (browser / mobile browser)     │
                          └──────────────┬──────────────────┘
                                         │ HTTPS
                                         ▼
                          ┌──────────────────────────────────┐
                          │        CLOUDFLARE (CDN/WAF)       │
                          │   DNS · SSL · DDoS · Cache        │
                          └──────────────┬──────────────────┘
                                         │
                                         ▼
┌────────────────────────────────────────────────────────────────────────┐
│                         VPS (Hetzner)                                  │
│                                                                        │
│  ┌─────────────┐     ┌─────────────┐     ┌───────────────────────┐    │
│  │  FRONTEND   │────▶│   REST API  │────▶│  PostgreSQL           │    │
│  │  Next.js    │     │   FastAPI   │     │  schema: public       │    │
│  │  (SSR)      │     │             │     │  schema: app          │    │
│  └─────────────┘     └──────┬──────┘     └───────────────────────┘    │
│                             │                                          │
│                    ┌────────┼─────────┐                                │
│                    │        │         │                                 │
│              ┌─────▼────┐ ┌─▼──────┐ ┌▼──────────┐                    │
│              │Meilisearch│ │ Redis  │ │  Stripe   │                    │
│              │(pesquisa) │ │(cache) │ │(externo)  │                    │
│              └──────────┘ └────────┘ └───────────┘                    │
│                                                                        │
│  ┌─────────────────────┐                                               │
│  │     CRAWLER          │                                               │
│  │  Scrapy (cron job)   │──── rate-limited ───▶ DGSI.pt               │
│  │  daily_update.py     │                                               │
│  │  send_alerts.py      │                                               │
│  └─────────────────────┘                                               │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

### Fluxos de dados principais

```
1. INGESTÃO (async, cron)
   DGSI.pt → Scrapy Spider → Parser → PostgreSQL (public) → Meilisearch

2. PESQUISA (sync, user request)
   Browser → Next.js (SSR) → FastAPI → Meilisearch → Response com highlights

3. LEITURA (sync, user request)
   Browser → Next.js (SSR) → FastAPI → PostgreSQL (public) → Acórdão completo

4. AUTH (sync)
   Browser → Next.js → FastAPI → PostgreSQL (app) → Session token

5. PAGAMENTO (async, webhook)
   Browser → Stripe Checkout → Stripe Webhook → FastAPI → PostgreSQL (app)

6. ALERTAS (async, cron)
   Cron → Pesquisas guardadas → Meilisearch → Email (Resend)
```

---

## 2. Stack Tecnológica e Trade-offs

### Stack selecionada

| Camada | Tecnologia | Versão | Justificação |
|---|---|---|---|
| **Crawler** | Python + Scrapy | 3.12+ / 2.11+ | Melhor framework de scraping: async, retry, robots.txt, cache HTTP, pipelines |
| **Base de dados** | PostgreSQL | 16+ | FTS nativo em português, JSONB, pg_trgm para fuzzy, GENERATED ALWAYS tsvector |
| **Motor de pesquisa** | Meilisearch | 1.6+ | Typo-tolerant, faceted search, mais simples que Elasticsearch, excelente com português |
| **API** | FastAPI | 0.109+ | Async, auto-documentação OpenAPI, validação Pydantic, performance excelente |
| **Frontend** | Next.js 14+ (App Router) | 14+ | SSR para SEO, React Server Components, excelente DX |
| **Styling** | Tailwind CSS | 3+ | Utility-first, rápido para prototipar, boa tipografia |
| **Cache/Sessions** | Redis | 7+ | Rate limiting atómico, sessões, futuro cache de pesquisa |
| **Pagamentos** | Stripe | API v2024+ | Subscrições, cartão + MB WAY, webhooks, hosted checkout |
| **Email** | Resend | - | API simples, free tier 3.000/mês, bom para alertas |
| **Containers** | Docker Compose | - | Orquestração simples, suficiente para single-server |

### Alternativas consideradas e rejeitadas

| Decisão | Alternativa | Razão da rejeição |
|---|---|---|
| Meilisearch vs **Elasticsearch** | ES mais poderoso mas 10x mais complexo de operar. Para ~400k docs, Meilisearch é mais que suficiente e consome menos recursos (RAM, disco) |
| FastAPI vs **Django** | Django tem ORM e admin, mas FastAPI é mais leve, async-first, e melhor para API pura. O ORM não compensa — queries SQL diretas são mais claras para este schema |
| Next.js vs **Remix/Astro** | Next.js tem o maior ecossistema, melhor SSR, e App Router é production-ready. Remix seria viável mas menor ecossistema |
| PostgreSQL vs **SQLite** | SQLite não suporta FTS em português, não tem concorrência de escrita (crawler + API), e não escala para multi-processo |
| Scrapy vs **requests + BeautifulSoup** | Scrapy dá rate limiting, retry, cache HTTP, pipelines, e concorrência out-of-the-box. Reinventar isto com requests seria desperdício |
| Redis vs **sem cache** | Necessário para rate limiting atómico (INCR + EXPIRE). Sem Redis, rate limiting na BD tem race conditions |
| Docker Compose vs **Kubernetes** | K8s é overkill para single-server. Docker Compose é suficiente até ~10.000 utilizadores |
| Stripe vs **Paddle/LemonSqueezy** | Stripe tem melhor suporte para Portugal (cartão + MB WAY), API mais flexível, e é o standard da indústria |

---

## 3. Arquitetura de Componentes

### 3.1 — Frontend (Next.js)

```
Responsabilidades:
  - SSR de páginas de acórdão (SEO)
  - Interface de pesquisa com filtros
  - Páginas de conta (registo, login, perfil, Pro)
  - Proxy de API (Next.js API routes → FastAPI)

Não faz:
  - Lógica de negócio
  - Acesso direto a BD
  - Server Actions para mutações (toda a lógica no FastAPI)
```

O Next.js funciona como **pure frontend + SSR layer**. Toda a lógica de negócio vive no FastAPI. O Next.js comunica com o FastAPI via HTTP interno (server-side) ou via API routes como proxy (client-side).

```
Browser
  │
  ├── Server Components (SSR)
  │     └── fetch interno → http://api:8000/...
  │
  └── Client Components (interatividade)
        └── fetch → /api/... (Next.js API route)
              └── proxy → http://api:8000/...
```

### 3.2 — API (FastAPI)

```
Responsabilidades:
  - Toda a lógica de negócio
  - Pesquisa (Meilisearch + PostgreSQL fallback)
  - CRUD de acórdãos (leitura)
  - Auth (registo, login, sessões)
  - Pagamentos (Stripe checkout, webhooks)
  - Rate limiting (Redis)
  - Funcionalidades Pro (pesquisas guardadas, anotações, coleções)

Estrutura interna:
  api/
  ├── main.py              # App FastAPI, middleware, CORS
  ├── config.py            # Settings (env vars)
  ├── dependencies.py      # Deps injetáveis (db, redis, meili, current_user)
  ├── routers/
  │   ├── search.py        # GET /search
  │   ├── acordaos.py      # GET /acordaos/{id}
  │   ├── tribunais.py     # GET /tribunais, GET /tribunais/{codigo}
  │   ├── descritores.py   # GET /descritores
  │   ├── auth.py          # POST /auth/register, /auth/login, /auth/logout
  │   ├── users.py         # GET /users/me, PATCH /users/me
  │   ├── payments.py      # POST /payments/checkout, /payments/webhook
  │   ├── pro/
  │   │   ├── saved.py     # CRUD /pro/saved-searches
  │   │   ├── notes.py     # CRUD /pro/notes
  │   │   └── collections.py # CRUD /pro/collections
  │   └── stats.py         # GET /stats
  ├── services/
  │   ├── search_service.py
  │   ├── acordao_service.py
  │   ├── auth_service.py
  │   ├── payment_service.py
  │   └── alert_service.py
  ├── models/
  │   ├── acordao.py       # Pydantic models (response schemas)
  │   ├── user.py
  │   ├── search.py
  │   └── payment.py
  └── db/
      ├── connection.py    # Pool de conexões (asyncpg)
      ├── queries/         # SQL puro em ficheiros .sql
      │   ├── acordaos.sql
      │   ├── search.sql
      │   ├── users.sql
      │   └── payments.sql
      └── redis.py         # Cliente Redis
```

**Decisão de design:** SQL puro em ficheiros `.sql` em vez de ORM. Para este schema, queries explícitas são mais claras, mais performantes, e mais fáceis de debugar. O `asyncpg` dá connection pooling e async nativo.

### 3.3 — Crawler (Scrapy)

```
Responsabilidades:
  - Scraping de todas as bases DGSI
  - Parsing e normalização de acórdãos
  - Upsert em PostgreSQL
  - Indexação em Meilisearch
  - Job diário de atualização

Não faz:
  - Servir dados a utilizadores
  - Autenticação
  - Qualquer lógica de negócio além de ingestão
```

### 3.4 — Limites entre componentes

```
┌──────────┐      HTTP (interno)      ┌──────────┐
│ Frontend │◄────────────────────────►│   API    │
│ Next.js  │     localhost:8000       │ FastAPI  │
└──────────┘                          └────┬─────┘
                                           │
                          ┌────────────────┼────────────────┐
                          │                │                │
                    ┌─────▼─────┐   ┌─────▼─────┐   ┌─────▼─────┐
                    │ PostgreSQL│   │Meilisearch │   │   Redis   │
                    │ :5432     │   │ :7700      │   │ :6379     │
                    └───────────┘   └────────────┘   └───────────┘
                          ▲
                          │ TCP direto
                    ┌─────┴─────┐
                    │  Crawler  │ (processo separado, cron)
                    │  Scrapy   │
                    └───────────┘
```

**Regra:** O Crawler e a API nunca comunicam diretamente. Comunicam via PostgreSQL e Meilisearch (shared data stores). Isto permite que o crawler corra independentemente sem afetar a API.

---

## 4. Modelo de Dados

### 4.1 — Schema `public` (acórdãos — dados públicos)

```sql
-- Extensões
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Tabela principal
CREATE TABLE public.acordaos (
    id              SERIAL PRIMARY KEY,
    tribunal        VARCHAR(10) NOT NULL,
    processo        VARCHAR(100) NOT NULL,
    data_sessao     DATE,
    relator         VARCHAR(200),
    votacao         VARCHAR(200),
    meio_processual VARCHAR(200),
    decisao_resumo  VARCHAR(500),
    area_tematica   VARCHAR(100),
    seccao          VARCHAR(100),
    n_convencional  VARCHAR(100),
    n_documento     VARCHAR(200),
    privacidade     SMALLINT DEFAULT 1,

    -- Campos de texto
    sumario         TEXT,
    texto_integral  TEXT,

    -- Metadados de scraping
    url_original    VARCHAR(500) NOT NULL UNIQUE,
    doc_id          VARCHAR(64),
    hash_conteudo   VARCHAR(64),
    criado_em       TIMESTAMP DEFAULT NOW(),
    atualizado_em   TIMESTAMP DEFAULT NOW(),

    -- Full-text search (gerado automaticamente)
    search_vector   TSVECTOR GENERATED ALWAYS AS (
        setweight(to_tsvector('portuguese', coalesce(processo, '')), 'A') ||
        setweight(to_tsvector('portuguese', coalesce(sumario, '')), 'B') ||
        setweight(to_tsvector('portuguese', coalesce(texto_integral, '')), 'C')
    ) STORED,

    UNIQUE(tribunal, processo)
);

CREATE TABLE public.descritores (
    id               SERIAL PRIMARY KEY,
    nome             VARCHAR(300) NOT NULL,
    nome_normalizado VARCHAR(300) NOT NULL,
    UNIQUE(nome_normalizado)
);

CREATE TABLE public.acordao_descritores (
    acordao_id   INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    descritor_id INT REFERENCES public.descritores(id) ON DELETE CASCADE,
    posicao      SMALLINT DEFAULT 0,
    PRIMARY KEY (acordao_id, descritor_id)
);

CREATE TABLE public.legislacao_citada (
    id          SERIAL PRIMARY KEY,
    acordao_id  INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    tipo        VARCHAR(20) DEFAULT 'nacional',
    referencia  TEXT NOT NULL,
    diploma     VARCHAR(300)
);

CREATE TABLE public.citacoes (
    id              SERIAL PRIMARY KEY,
    acordao_id      INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    citado_id       INT REFERENCES public.acordaos(id) ON DELETE SET NULL,
    referencia_raw  TEXT NOT NULL,
    UNIQUE(acordao_id, referencia_raw)
);

CREATE TABLE public.relatores (
    id               SERIAL PRIMARY KEY,
    nome             VARCHAR(200) NOT NULL,
    nome_normalizado VARCHAR(200) NOT NULL,
    tribunal         VARCHAR(10),
    total_acordaos   INT DEFAULT 0,
    UNIQUE(nome_normalizado, tribunal)
);

-- Índices schema public
CREATE INDEX idx_acordaos_search ON public.acordaos USING GIN(search_vector);
CREATE INDEX idx_acordaos_tribunal ON public.acordaos(tribunal);
CREATE INDEX idx_acordaos_data ON public.acordaos(data_sessao DESC);
CREATE INDEX idx_acordaos_relator ON public.acordaos(relator);
CREATE INDEX idx_acordaos_area ON public.acordaos(area_tematica);
CREATE INDEX idx_acordaos_processo ON public.acordaos(processo);
CREATE INDEX idx_acordaos_relator_trgm ON public.acordaos USING GIN(relator gin_trgm_ops);
CREATE INDEX idx_acordaos_processo_trgm ON public.acordaos USING GIN(processo gin_trgm_ops);
CREATE INDEX idx_acordaos_hash ON public.acordaos(hash_conteudo);
CREATE INDEX idx_descritores_nome ON public.descritores(nome_normalizado);
CREATE INDEX idx_acordao_descritores_desc ON public.acordao_descritores(descritor_id);
CREATE INDEX idx_legislacao_acordao ON public.legislacao_citada(acordao_id);
CREATE INDEX idx_citacoes_acordao ON public.citacoes(acordao_id);
CREATE INDEX idx_citacoes_citado ON public.citacoes(citado_id);
```

### 4.2 — Schema `app` (utilizadores — dados privados, RGPD)

```sql
CREATE SCHEMA IF NOT EXISTS app;

CREATE TABLE app.users (
    id                  SERIAL PRIMARY KEY,
    email               VARCHAR(255) UNIQUE NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    nome                VARCHAR(200),

    -- Plano
    plano               VARCHAR(20) DEFAULT 'free',
    stripe_customer_id  VARCHAR(100),
    stripe_sub_id       VARCHAR(100),
    plano_ativo_ate     DATE,
    ciclo_pagamento     VARCHAR(10),

    -- Rate limiting
    pesquisas_hoje      INT DEFAULT 0,
    pesquisas_reset     DATE DEFAULT CURRENT_DATE,

    -- Sessão única
    session_token       VARCHAR(255),
    session_criada_em   TIMESTAMP,

    -- Metadados
    ultimo_login        TIMESTAMP,
    criado_em           TIMESTAMP DEFAULT NOW(),
    ativo               BOOLEAN DEFAULT TRUE
);

CREATE TABLE app.pesquisas_guardadas (
    id              SERIAL PRIMARY KEY,
    user_id         INT REFERENCES app.users(id) ON DELETE CASCADE,
    nome            VARCHAR(200) NOT NULL,
    query           TEXT NOT NULL,
    filtros         JSONB DEFAULT '{}',
    alerta_ativo    BOOLEAN DEFAULT FALSE,
    alerta_frequencia VARCHAR(20) DEFAULT 'diario',
    ultimo_alerta   TIMESTAMP,
    criado_em       TIMESTAMP DEFAULT NOW()
);

CREATE TABLE app.anotacoes (
    id            SERIAL PRIMARY KEY,
    user_id       INT REFERENCES app.users(id) ON DELETE CASCADE,
    acordao_id    INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    texto         TEXT NOT NULL,
    cor           VARCHAR(20) DEFAULT 'amarelo',
    criado_em     TIMESTAMP DEFAULT NOW(),
    atualizado_em TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, acordao_id)
);

CREATE TABLE app.colecoes (
    id          SERIAL PRIMARY KEY,
    user_id     INT REFERENCES app.users(id) ON DELETE CASCADE,
    nome        VARCHAR(200) NOT NULL,
    descricao   TEXT,
    criado_em   TIMESTAMP DEFAULT NOW()
);

CREATE TABLE app.colecao_acordaos (
    colecao_id    INT REFERENCES app.colecoes(id) ON DELETE CASCADE,
    acordao_id    INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    adicionado_em TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (colecao_id, acordao_id)
);

CREATE TABLE app.historico_pesquisas (
    id               SERIAL PRIMARY KEY,
    user_id          INT REFERENCES app.users(id) ON DELETE CASCADE,
    query            TEXT NOT NULL,
    filtros          JSONB DEFAULT '{}',
    total_resultados INT,
    criado_em        TIMESTAMP DEFAULT NOW()
);

CREATE TABLE app.pagamentos (
    id                  SERIAL PRIMARY KEY,
    user_id             INT REFERENCES app.users(id),
    stripe_payment_id   VARCHAR(100),
    stripe_invoice_id   VARCHAR(100),
    valor_cents         INT NOT NULL,
    moeda               VARCHAR(3) DEFAULT 'eur',
    estado              VARCHAR(20) NOT NULL,
    tipo                VARCHAR(20),
    periodo_inicio      DATE,
    periodo_fim         DATE,
    criado_em           TIMESTAMP DEFAULT NOW()
);

-- Índices schema app
CREATE INDEX idx_users_email ON app.users(email);
CREATE INDEX idx_users_stripe ON app.users(stripe_customer_id);
CREATE INDEX idx_users_plano ON app.users(plano);
CREATE INDEX idx_pesquisas_user ON app.pesquisas_guardadas(user_id);
CREATE INDEX idx_pesquisas_alerta ON app.pesquisas_guardadas(alerta_ativo) WHERE alerta_ativo = TRUE;
CREATE INDEX idx_anotacoes_user ON app.anotacoes(user_id);
CREATE INDEX idx_anotacoes_acordao ON app.anotacoes(acordao_id);
CREATE INDEX idx_historico_user ON app.historico_pesquisas(user_id);
CREATE INDEX idx_pagamentos_user ON app.pagamentos(user_id);
```

### 4.3 — Diagrama ER (relações)

```
┌─── SCHEMA PUBLIC ──────────────────────────────────────────────┐
│                                                                 │
│  acordaos ──1:N──▶ acordao_descritores ◀──N:1── descritores   │
│     │                                                           │
│     ├──1:N──▶ legislacao_citada                                │
│     │                                                           │
│     ├──1:N──▶ citacoes (acordao_id)                            │
│     └──1:N◀── citacoes (citado_id)                             │
│                                                                 │
│  relatores (tabela auxiliar, sem FK)                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

┌─── SCHEMA APP ──────────────────────────────────────────────────┐
│                                                                  │
│  users ──1:N──▶ pesquisas_guardadas                             │
│    │                                                             │
│    ├──1:N──▶ anotacoes ──────────▶ public.acordaos (FK)        │
│    │                                                             │
│    ├──1:N──▶ colecoes ──1:N──▶ colecao_acordaos                │
│    │                              └──▶ public.acordaos (FK)     │
│    │                                                             │
│    ├──1:N──▶ historico_pesquisas                                │
│    │                                                             │
│    └──1:N──▶ pagamentos                                         │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

### 4.4 — Views úteis

```sql
-- Stats por tribunal
CREATE VIEW public.stats_tribunais AS
SELECT tribunal, COUNT(*) as total,
       MIN(data_sessao) as primeiro, MAX(data_sessao) as ultimo,
       COUNT(DISTINCT relator) as relatores
FROM public.acordaos GROUP BY tribunal ORDER BY total DESC;

-- Top descritores
CREATE VIEW public.top_descritores AS
SELECT d.nome, COUNT(*) as total
FROM public.descritores d
JOIN public.acordao_descritores ad ON d.id = ad.descritor_id
GROUP BY d.id, d.nome ORDER BY total DESC;

-- Acórdãos recentes com descritores
CREATE VIEW public.acordaos_recentes AS
SELECT a.id, a.tribunal, a.processo, a.data_sessao, a.relator,
       a.sumario, a.decisao_resumo, a.area_tematica, a.url_original,
       array_agg(d.nome ORDER BY ad.posicao) FILTER (WHERE d.nome IS NOT NULL) as descritores
FROM public.acordaos a
LEFT JOIN public.acordao_descritores ad ON a.id = ad.acordao_id
LEFT JOIN public.descritores d ON ad.descritor_id = d.id
GROUP BY a.id ORDER BY a.data_sessao DESC;
```

---

## 5. Contratos da API

### 5.1 — Endpoints públicos (sem auth)

```
GET  /search?q=...&tribunal=...&area=...&data_de=...&data_ate=...&relator=...&page=1&per_page=20&sort=relevance
GET  /acordaos/{id}
GET  /tribunais
GET  /tribunais/{codigo}
GET  /descritores?q=...&limit=20
GET  /relatores?tribunal=...&q=...
GET  /stats
```

### 5.2 — Endpoints de auth

```
POST /auth/register        { email, password, nome }
POST /auth/login           { email, password }
POST /auth/logout
POST /auth/forgot-password { email }
POST /auth/reset-password  { token, new_password }
GET  /auth/me
```

### 5.3 — Endpoints Pro (requer auth + plano Pro)

```
GET    /pro/saved-searches
POST   /pro/saved-searches     { nome, query, filtros, alerta_ativo, alerta_frequencia }
DELETE /pro/saved-searches/{id}
PATCH  /pro/saved-searches/{id}

GET    /pro/notes
GET    /pro/notes/{acordao_id}
PUT    /pro/notes/{acordao_id} { texto, cor }
DELETE /pro/notes/{acordao_id}

GET    /pro/collections
POST   /pro/collections        { nome, descricao }
DELETE /pro/collections/{id}
POST   /pro/collections/{id}/acordaos    { acordao_id }
DELETE /pro/collections/{id}/acordaos/{acordao_id}

GET    /pro/history?page=1&per_page=50
```

### 5.4 — Endpoints de pagamento

```
POST /payments/checkout    { ciclo: "mensal" | "anual" }  → { checkout_url }
POST /payments/webhook     (Stripe webhook, signature validation)
POST /payments/cancel
GET  /payments/portal      → { portal_url }  (Stripe Customer Portal)
```

### 5.5 — Schemas de resposta (exemplos)

```jsonc
// GET /search?q=responsabilidade civil
{
  "total": 15432,
  "page": 1,
  "per_page": 20,
  "query": "responsabilidade civil",
  "facets": {
    "tribunal": { "STJ": 3201, "TRL": 2847, "TRP": 2103, ... },
    "area_tematica": { "Civil": 8932, "Penal": 1204, ... }
  },
  "results": [
    {
      "id": 12345,
      "tribunal": "STJ",
      "processo": "253/21.0T9FND.C1.S2",
      "data_sessao": "2026-03-25",
      "relator": "LOPES DA MOTA",
      "area_tematica": "Civil",
      "decisao_resumo": "NEGADO PROVIMENTO",
      "descritores": ["RESPONSABILIDADE CIVIL", "DANO MORAL", ...],
      "sumario_highlight": "I. A <mark>responsabilidade</mark> <mark>civil</mark> pressupõe...",
      "texto_highlight": "...no âmbito da <mark>responsabilidade</mark> <mark>civil</mark> extracontratual...",
      "url_original": "https://www.dgsi.pt/jstj.nsf/..."
    }
  ]
}

// GET /acordaos/12345
{
  "id": 12345,
  "tribunal": "STJ",
  "tribunal_nome": "Supremo Tribunal de Justiça",
  "processo": "253/21.0T9FND.C1.S2",
  "data_sessao": "2026-03-25",
  "relator": "LOPES DA MOTA",
  "votacao": "UNANIMIDADE",
  "meio_processual": "REVISTA",
  "decisao_resumo": "NEGADO PROVIMENTO",
  "area_tematica": "Civil",
  "seccao": "1.ª SECÇÃO",
  "sumario": "I. O recurso tem por objeto...",
  "texto_integral": "Proc n.º 253/21.0T9FND.C1.S2...",  // texto completo
  "tem_texto_integral": true,
  "descritores": ["RESPONSABILIDADE CIVIL", "DANO MORAL"],
  "legislacao_citada": [
    { "referencia": "Art. 483.º do Código Civil", "diploma": "Código Civil" }
  ],
  "url_original": "https://www.dgsi.pt/jstj.nsf/954f0ce6.../49cc80d3...?OpenDocument"
}

// GET /stats
{
  "total_acordaos": 404643,
  "total_tribunais": 14,
  "total_descritores": 28450,
  "total_relatores": 3200,
  "ultimo_acordao": "2026-04-12",
  "por_tribunal": [
    { "codigo": "STA", "nome": "Supremo Tribunal Administrativo", "total": 89508 },
    { "codigo": "STJ", "nome": "Supremo Tribunal de Justiça", "total": 72850 },
    ...
  ]
}
```

### 5.6 — Códigos de erro standard

```jsonc
// 400 Bad Request
{ "detail": "Parâmetros inválidos", "errors": [...] }

// 401 Unauthorized
{ "detail": "Sessão expirada. Faça login novamente." }

// 403 Forbidden
{ "detail": "Funcionalidade exclusiva do plano Pro." }

// 429 Too Many Requests
{
  "detail": "Limite de 10 pesquisas diárias atingido.",
  "upgrade_url": "/pro",
  "reset_at": "2026-04-14T00:00:00Z"
}

// 404 Not Found
{ "detail": "Acórdão não encontrado." }
```

---

## 6. Crawler e Pipeline de Ingestão

### 6.1 — Arquitetura do crawler

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Scheduler  │────▶│    Spider    │────▶│    Parser    │
│ (Scrapy)     │     │  (por base)  │     │ (HTML→dict)  │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                                           ┌──────▼───────┐
                                           │  Normalizer  │
                                           │  (encoding,  │
                                           │  datas, nomes)│
                                           └──────┬───────┘
                                                  │
                                    ┌─────────────┼─────────────┐
                                    │             │             │
                              ┌─────▼─────┐ ┌────▼─────┐ ┌────▼─────┐
                              │ PostgreSQL│ │Meilisearch│ │  JSONL   │
                              │ (upsert)  │ │ (index)  │ │ (backup) │
                              └───────────┘ └──────────┘ └──────────┘
```

### 6.2 — Ordem de scraping (CON-07)

```
Fase 1 (semana 1): STJ
  - Validar parser, pipeline, normalização
  - ~72.850 docs, ~20h
  - Dataset de desenvolvimento para pesquisa e frontend

Fase 2 (semana 1-2): STA + Relações
  - Generalizar parser para variações entre tribunais
  - ~246.000 docs adicionais

Fase 3 (semana 2): TCAs + restantes
  - Tribunais menores, edge cases
  - ~85.000 docs adicionais

Total: ~5-7 dias de scraping contínuo (1 req/s)
```

### 6.3 — Estratégia de resiliência

```
- Cache HTTP local (Scrapy HTTPCACHE): permite recomeçar sem re-download
- Upsert por hash: acórdão já existente e inalterado → SKIP
- Retry 3x em 500/502/503/504/408/429
- DOWNLOAD_DELAY=1.0 com RANDOMIZE_DOWNLOAD_DELAY=True
- CONCURRENT_REQUESTS=1 por spider
- ROBOTSTXT_OBEY=True
- User-Agent identificável com contacto
- JSONL backup local de tudo o que é scraped (disaster recovery)
```

### 6.4 — Job diário

```
06:00 — daily_update.py
  Para cada tribunal:
    1. Fetch primeira página de índice
    2. Extrair URLs de acórdãos
    3. Comparar com BD (por url_original)
    4. Scrape apenas novos
    5. Upsert PostgreSQL
    6. Atualizar índice Meilisearch

07:00 — send_alerts.py
  Para cada pesquisa guardada com alerta ativo:
    1. Re-executar pesquisa no Meilisearch
    2. Filtrar resultados com data > ultimo_alerta
    3. Se houver novos → enviar email (Resend)
    4. Atualizar timestamp

Tempo esperado: ~1-2 minutos (daily_update) + ~1-5 minutos (alerts)
```

---

## 7. Motor de Pesquisa

### 7.1 — Dual-engine strategy

```
MEILISEARCH (primary)
  - Pesquisa full-text typo-tolerant
  - Faceted search (contagens por tribunal, área, etc.)
  - Resultados com highlight
  - \&lt; 50ms para qualquer query
  - Limitação: texto_integral truncado a 5.000 chars

POSTGRESQL FTS (fallback / complementar)
  - Pesquisa exata por processo (trgm)
  - Pesquisa quando o match está além dos 5.000 chars
  - Queries analíticas (stats, contagens, agregações)
  - Pesquisa fuzzy de nomes de relatores (pg_trgm)
```

### 7.2 — Fluxo de pesquisa

```
User query
  │
  ├── É número de processo? (regex: \d+/\d+)
  │     └── SIM → PostgreSQL (idx_acordaos_processo_trgm)
  │
  └── NÃO → Meilisearch
        ├── Filtros → Meilisearch filter syntax
        ├── Sort → data_sessao:desc ou relevância
        ├── Highlight → sumario + texto_integral
        ├── Facets → tribunal, area_tematica
        └── Resultados → resposta ao utilizador
```

### 7.3 — Configuração Meilisearch

```
Searchable attributes (por prioridade):
  1. processo
  2. descritores
  3. sumario
  4. relator
  5. texto_integral (truncado a 5.000 chars)

Filterable:
  - tribunal, data_sessao, relator, area_tematica
  - descritores, meio_processual, decisao_resumo

Sortable:
  - data_sessao

Sinónimos:
  - stj ↔ supremo tribunal justiça
  - cc ↔ código civil
  - cpc ↔ código processo civil
  - (+ ~20 sinónimos jurídicos comuns)

Typo tolerance:
  - 1 typo a partir de 4 chars
  - 2 typos a partir de 8 chars
```

---

## 8. Autenticação e Sessões

### 8.1 — Modelo de sessão

```
Escolha: Session tokens (não JWT)

Razão: Sessão única ativa é um requisito (CON-12). Com JWT stateless,
invalidar uma sessão anterior requer blacklist (volta a ser stateful).
Session tokens na BD são mais simples e atendem ao requisito.

Fluxo:
  1. Login → gerar token aleatório (secrets.token_urlsafe(32))
  2. Guardar token + timestamp em app.users
  3. Retornar token ao cliente (cookie httpOnly + secure)
  4. Cada request: verificar token contra BD
  5. Login noutro dispositivo: gera novo token → token anterior inválido
  6. Expiração: 30 dias sem atividade

Performance:
  - Verificação de sessão: 1 query (SELECT por session_token, indexado)
  - Alternativa futura: cache do token em Redis (TTL 5min) para evitar
    hit na BD a cada request
```

### 8.2 — Rate limiting

```
Implementação: Redis INCR + EXPIRE

Chave: rate:{user_id}:{date}
TTL: 86400 (24h, expira à meia-noite seguinte)

Fluxo:
  1. INCR rate:{user_id}:{date}
  2. Se resultado == 1 → EXPIRE rate:{user_id}:{date} 86400
  3. Se resultado > 10 e plano == 'free' → 429
  4. Se plano == 'pro' → sem limite

Atómico, sem race conditions, sem necessidade de locks.

Pesquisa anónima (sem conta):
  - Resultados com sumário truncado (2 linhas) + CTA registo
  - Sem rate limit por IP (evitar problemas com IPs partilhados)
  - Página de acórdão acessível sem conta (SEO)
```

---

## 9. Pagamentos (Stripe)

### 9.1 — Fluxo

```
┌──────────┐     POST /payments/checkout     ┌──────────┐
│  Browser │────────────────────────────────▶│   API    │
└────┬─────┘                                 └────┬─────┘
     │                                            │
     │     { checkout_url }                       │ stripe.checkout.Session.create()
     │◀───────────────────────────────────────────┘
     │
     │  redirect
     ▼
┌──────────┐     pagamento     ┌──────────┐
│  Stripe  │◀─────────────────│  User    │
│ Checkout │   (cartão/MBWAY) │          │
└────┬─────┘                   └──────────┘
     │
     │  webhook (async)
     ▼
┌──────────┐     POST /payments/webhook     ┌──────────┐
│  Stripe  │───────────────────────────────▶│   API    │
└──────────┘                                └────┬─────┘
                                                  │
                                           UPDATE app.users
                                           SET plano='pro'
```

### 9.2 — Eventos Stripe relevantes

```
checkout.session.completed    → Ativar plano Pro
invoice.paid                  → Renovar período
invoice.payment_failed        → Email aviso (Stripe retenta 3x)
customer.subscription.deleted → Downgrade para free
```

### 9.3 — Preços

```
Pro mensal:  €2.00/mês   (price_mensal)
Pro anual:   €20.00/ano  (price_anual) — desconto de €4

Taxas Stripe:
  Mensal: €0.28/tx → receita líquida €1.72
  Anual:  €0.55/tx → receita líquida €19.45

Incentivar anual: menos churn, cash upfront, taxa efetiva menor.
```

---

## 10. Infraestrutura e Deploy

### 10.1 — Ambiente de desenvolvimento

```yaml
# docker-compose.yml (dev)
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: togga
      POSTGRES_PASSWORD: dev
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]

  meilisearch:
    image: getmeili/meilisearch:v1.6
    environment:
      MEILI_MASTER_KEY: dev-key
    ports: ["7700:7700"]
    volumes: [meilidata:/meili_data]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

volumes:
  pgdata:
  meilidata:
```

API e frontend correm localmente (hot reload) durante desenvolvimento.

### 10.2 — Ambiente de produção

```yaml
# docker-compose.prod.yml
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: togga
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5
    deploy:
      resources:
        limits: { memory: 4G }

  meilisearch:
    image: getmeili/meilisearch:v1.6
    restart: unless-stopped
    environment:
      MEILI_MASTER_KEY: ${MEILI_KEY}
      MEILI_ENV: production
    volumes: [meilidata:/meili_data]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:7700/health"]
      interval: 10s
      timeout: 5s
      retries: 5
    deploy:
      resources:
        limits: { memory: 4G }

  redis:
    image: redis:7-alpine
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    deploy:
      resources:
        limits: { memory: 512M }

  api:
    build:
      context: ./api
      dockerfile: Dockerfile
    restart: unless-stopped
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@db:5432/togga
      MEILISEARCH_URL: http://meilisearch:7700
      MEILISEARCH_KEY: ${MEILI_KEY}
      REDIS_URL: redis://redis:6379
      STRIPE_SECRET_KEY: ${STRIPE_SECRET_KEY}
      STRIPE_WEBHOOK_SECRET: ${STRIPE_WEBHOOK_SECRET}
      RESEND_API_KEY: ${RESEND_API_KEY}
    depends_on:
      db: { condition: service_healthy }
      meilisearch: { condition: service_healthy }
      redis: { condition: service_healthy }
    deploy:
      resources:
        limits: { memory: 1G }

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    restart: unless-stopped
    environment:
      API_URL: http://api:8000
    ports: ["3000:3000"]
    depends_on: [api]
    deploy:
      resources:
        limits: { memory: 1G }

  nginx:
    image: nginx:alpine
    restart: unless-stopped
    ports: ["80:80", "443:443"]
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/certs:/etc/nginx/certs:ro
    depends_on: [frontend, api]

volumes:
  pgdata:
  meilidata:
```

### 10.3 — Servidor de produção

```
Hetzner CX32 (arranque):
  - 4 vCPU (AMD EPYC)
  - 8 GB RAM
  - 80 GB SSD NVMe
  - ~€7-13/mês
  - Suficiente para 0-500 utilizadores

Upgrade path:
  CX32 → CX42 (8 vCPU, 16 GB, 160 GB) → ~€21/mês
  CX42 → CX52 (16 vCPU, 32 GB, 320 GB) → ~€60/mês
```

### 10.4 — Rede e DNS

```
Cloudflare (free tier):
  - DNS management
  - SSL/TLS (Full Strict)
  - DDoS protection
  - CDN para assets estáticos
  - Page Rules para cache

Domínio: togga.pt (ou togga.app / togga.legal)
SSL: Cloudflare Origin Certificate + Let's Encrypt fallback
```

### 10.5 — Backups

```
Diário (03:00):
  pg_dump togga | gzip > /backups/togga_$(date +%Y%m%d).sql.gz

Retenção: 30 dias local + upload semanal para object storage (Hetzner Storage Box, ~€0.01/GB)

Meilisearch: reconstruível a partir do PostgreSQL (não precisa de backup próprio)
Redis: efémero, não precisa de persistência (rate limits resetam, sessões re-login)
```

### 10.6 — Crontab de produção

```cron
# Atualização de acórdãos (06:00)
0 6 * * * cd /app && docker compose exec api python scripts/daily_update.py >> /var/log/togga_update.log 2>&1

# Envio de alertas (07:00)
0 7 * * * cd /app && docker compose exec api python scripts/send_alerts.py >> /var/log/togga_alerts.log 2>&1

# Backup BD (03:00)
0 3 * * * docker compose exec db pg_dump -U postgres togga | gzip > /backups/togga_$(date +\%Y\%m\%d).sql.gz

# Limpeza backups >30 dias (04:00)
0 4 * * * find /backups -name "togga_*.sql.gz" -mtime +30 -delete

# Upload semanal para storage box (domingo 05:00)
0 5 * * 0 rsync -az /backups/ u123456@u123456.your-storagebox.de:backups/
```

---

## 11. Segurança

### 11.1 — Checklist de segurança

```
[x] Passwords: bcrypt, cost factor 12
[x] HTTPS: obrigatório (Cloudflare + nginx redirect)
[x] SQL injection: asyncpg com queries parametrizadas ($1, $2)
[x] XSS: React escapa output por default + CSP headers
[x] CSRF: cookie SameSite=Lax + verificação de Origin header
[x] Rate limiting: Redis (atómico)
[x] Stripe webhooks: validação por signature (whsec_...)
[x] CORS: restrito a domínio de produção
[x] Headers de segurança: X-Frame-Options, X-Content-Type-Options,
    Strict-Transport-Security, Content-Security-Policy
[x] Secrets: variáveis de ambiente, nunca em código
[x] Dependências: auditar com pip-audit e npm audit
```

### 11.2 — RGPD

```
Schema app (dados pessoais):
  - Direito ao apagamento: DELETE FROM app.users WHERE id = X (CASCADE)
  - Minimização: só recolher email, nome (opcional), password hash
  - Portabilidade: endpoint GET /auth/me/export (JSON com todos os dados)
  - Consentimento: checkbox no registo
  - Política de privacidade: página pública obrigatória

Schema public (acórdãos):
  - Dados já publicados e anonimizados pela DGSI
  - Não indexar padrões de dados pessoais (NIF, morada, telefone)
  - Mecanismo de report: botão "reportar dados pessoais neste acórdão"
```

---

## 12. Escalabilidade

### 12.1 — Gargalos previstos e mitigações

```
┌─────────────────┬───────────────┬────────────────────────────┐
│ Gargalo         │ Threshold     │ Mitigação                  │
├─────────────────┼───────────────┼────────────────────────────┤
│ Meilisearch RAM │ ~400k docs    │ ~4 GB RAM. Upgrade VPS     │
│                 │               │ antes de 500k docs         │
├─────────────────┼───────────────┼────────────────────────────┤
│ PostgreSQL      │ ~1000 queries │ Connection pooling          │
│ connections     │ /s            │ (asyncpg pool, max 20)     │
├─────────────────┼───────────────┼────────────────────────────┤
│ Disco           │ ~35 GB        │ Monitorizar. Upgrade SSD   │
│                 │ (PG + Meili)  │ quando > 60% utilização    │
├─────────────────┼───────────────┼────────────────────────────┤
│ API throughput  │ ~500 req/s    │ Gunicorn + N uvicorn       │
│                 │               │ workers (N = 2*CPU + 1)    │
├─────────────────┼───────────────┼────────────────────────────┤
│ Frontend SSR    │ ~200 req/s    │ Cloudflare cache + ISR     │
│                 │               │ (stale-while-revalidate)   │
└─────────────────┴───────────────┴────────────────────────────┘
```

### 12.2 — Estratégia de crescimento

```
Fase 1 (0-500 users):    Single server, CX32, tudo junto
Fase 2 (500-3.000):      Upgrade para CX42/CX52, mesma arquitetura
Fase 3 (3.000-10.000):   Separar BD para servidor dedicado
Fase 4 (10.000+):        Load balancer + múltiplos API servers
                          (mas a este ponto tens €20k+/mês de receita)
```

---

## 13. Observabilidade

### 13.1 — Logging

```
Formato: JSON estruturado (para facilitar parsing)

Campos obrigatórios:
  { timestamp, level, component, message, request_id }

Componentes:
  - crawler: spider, tribunal, docs_processed, errors
  - api: endpoint, method, status_code, latency_ms, user_id
  - frontend: page, render_time, errors (client-side)

Destino: stdout → Docker logs → rotação com logrotate
```

### 13.2 — Alertas

```
UptimeRobot (free):
  - Health check: GET /stats (200 = OK)
  - Intervalo: 5 minutos
  - Alerta: email + push notification

Sentry (free tier):
  - API: erros não tratados, slow transactions
  - Frontend: JavaScript errors, Core Web Vitals

Custom (script diário):
  - Crawler: 0 novos acórdãos em 48h → alerta
  - Disco: > 80% → alerta
  - BD: queries > 2s → log warning
```

### 13.3 — Métricas de negócio

```
Implementar tracking básico na API:

- pesquisas/dia (total e por user)
- acórdãos vistos/dia
- registos/dia
- conversões free→Pro/dia
- churn mensal
- pesquisas mais populares (para informar sinónimos e UX)
- tribunais mais pesquisados
- descritores mais clicados

Storage: tabela app.analytics_events ou serviço externo (Plausible/Umami self-hosted)
```

---

## 14. Estrutura de Pastas do Projeto

```
togga/
├── docker-compose.yml            # Dev environment
├── docker-compose.prod.yml       # Production environment
├── .env.example                  # Template de variáveis de ambiente
├── .gitignore
├── README.md
│
├── crawler/                      # Subsistema de scraping
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── scrapy.cfg
│   ├── togga_crawler/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── items.py
│   │   ├── pipelines.py
│   │   ├── middlewares.py
│   │   └── spiders/
│   │       ├── __init__.py
│   │       ├── base_spider.py
│   │       ├── stj_spider.py
│   │       ├── sta_spider.py
│   │       ├── relacoes_spider.py
│   │       ├── tca_spider.py
│   │       └── outros_spider.py
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── acordao_parser.py
│   │   ├── index_parser.py
│   │   ├── encoding_utils.py
│   │   └── normalizers.py
│   ├── scripts/
│   │   ├── daily_update.py
│   │   ├── send_alerts.py
│   │   ├── index_meilisearch.py
│   │   ├── crawl_all.py
│   │   └── stats.py
│   ├── fixtures/                 # HTML fixtures para testes
│   │   ├── stj/
│   │   │   ├── acordao_simples.html
│   │   │   ├── acordao_complexo.html
│   │   │   └── acordao_edge_case.html
│   │   ├── sta/
│   │   ├── trp/
│   │   └── ...
│   └── tests/
│       ├── test_parser.py
│       ├── test_normalizers.py
│       ├── test_encoding.py
│       └── test_pipeline.py
│
├── api/                          # Subsistema de API
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── search.py
│   │   ├── acordaos.py
│   │   ├── tribunais.py
│   │   ├── descritores.py
│   │   ├── relatores.py
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── payments.py
│   │   ├── stats.py
│   │   └── pro/
│   │       ├── __init__.py
│   │       ├── saved.py
│   │       ├── notes.py
│   │       └── collections.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── search_service.py
│   │   ├── acordao_service.py
│   │   ├── auth_service.py
│   │   ├── payment_service.py
│   │   └── alert_service.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── acordao.py
│   │   ├── user.py
│   │   ├── search.py
│   │   └── payment.py
│   ├── db/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── redis.py
│   │   └── queries/
│   │       ├── acordaos.sql
│   │       ├── search.sql
│   │       ├── users.sql
│   │       └── payments.sql
│   └── tests/
│       ├── test_search.py
│       ├── test_auth.py
│       ├── test_payments.py
│       └── conftest.py
│
├── frontend/                     # Subsistema de frontend
│   ├── Dockerfile
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx              # Homepage (pesquisa)
│   │   ├── search/
│   │   │   └── page.tsx          # Resultados
│   │   ├── acordao/
│   │   │   └── [id]/
│   │   │       └── page.tsx      # Leitura de acórdão
│   │   ├── tribunal/
│   │   │   └── [codigo]/
│   │   │       └── page.tsx      # Por tribunal
│   │   ├── auth/
│   │   │   ├── login/page.tsx
│   │   │   ├── register/page.tsx
│   │   │   └── forgot/page.tsx
│   │   ├── pro/
│   │   │   ├── page.tsx          # Página de upgrade
│   │   │   ├── saved/page.tsx
│   │   │   ├── notes/page.tsx
│   │   │   └── collections/page.tsx
│   │   └── api/                  # API routes (proxy → FastAPI)
│   │       └── [...path]/
│   │           └── route.ts
│   ├── components/
│   │   ├── SearchBar.tsx
│   │   ├── SearchFilters.tsx
│   │   ├── ResultCard.tsx
│   │   ├── AcordaoView.tsx
│   │   ├── AcordaoMeta.tsx
│   │   ├── DescritorBadge.tsx
│   │   ├── TribunalCard.tsx
│   │   ├── Pagination.tsx
│   │   ├── DGSILink.tsx          # Link proeminente para original
│   │   └── UpgradeCTA.tsx
│   ├── lib/
│   │   ├── api.ts
│   │   └── types.ts
│   └── public/
│       ├── favicon.ico
│       └── og-image.png
│
├── db/                           # Schema e migrações
│   ├── schema.sql                # Schema completo (public + app)
│   ├── seed.sql                  # Dados de teste
│   └── migrations/               # Migrações incrementais
│
├── nginx/                        # Configuração nginx (produção)
│   └── nginx.conf
│
└── docs/                         # Documentação original
    ├── jurisportugal-plano.md
    └── jurisportugal-docs-tecnica.md
```

---

## 15. Architecture Decision Records (ADRs)

### ADR-001: Meilisearch como motor de pesquisa primário

**Contexto:** Precisamos de pesquisa full-text rápida, typo-tolerant, com faceted search para ~400k documentos em português.

**Decisão:** Usar Meilisearch como motor primário, PostgreSQL FTS como complemento.

**Razões:**
- Meilisearch é 10x mais simples de operar que Elasticsearch
- Excelente performance para este volume (~50ms por query)
- Typo-tolerance nativa (fundamental para termos jurídicos)
- Faceted search built-in
- Consome ~4 GB RAM para ~400k docs (vs ~8-12 GB ES)
- PostgreSQL FTS cobre pesquisa exata de processos e fallback

**Trade-offs:**
- Meilisearch trunca documentos longos na indexação (texto_integral limitado a 5.000 chars)
- Menos flexível que Elasticsearch para queries complexas
- Comunidade e ecossistema mais pequenos

**Mitigação:** PostgreSQL FTS (search_vector GENERATED) como fallback para pesquisas exatas e acórdãos onde o match está além dos 5.000 chars.

---

### ADR-002: Session tokens em vez de JWT

**Contexto:** Requisito de sessão única ativa (CON-12) — login noutro dispositivo invalida sessão anterior.

**Decisão:** Session tokens aleatórios armazenados na BD, não JWT.

**Razões:**
- Sessão única requer invalidação server-side. JWT stateless obrigaria a manter blacklist (volta a ser stateful, com complexidade extra)
- Session token na tabela `app.users` é atómico — UPDATE sobrescreve o anterior
- Verificação é 1 SELECT indexado (rápido)
- Sem necessidade de refresh tokens, key rotation, etc.

**Trade-offs:**
- Hit na BD a cada request autenticado
- Não escala horizontalmente sem shared session store

**Mitigação:** Cache futuro em Redis (TTL 5min) se a latência se tornar problema. Para a escala prevista (&lt;10k users), o hit na BD e negligivel.

---

### ADR-003: SQL puro em vez de ORM

**Contexto:** Escolher entre ORM (SQLAlchemy, Tortoise) ou SQL direto para acesso a dados.

**Decisão:** SQL puro em ficheiros `.sql`, executado via asyncpg.

**Razões:**
- Schema é estável e bem definido — não precisa de migrações dinâmicas
- Queries de pesquisa são complexas (FTS, JOINs, aggregations) — ORM obscurece e dificulta otimização
- asyncpg é 3-5x mais rápido que SQLAlchemy async
- Ficheiros `.sql` são testáveis e versionáveis
- Developer solo — menos abstração = menos bugs

**Trade-offs:**
- Sem migrações automáticas (usar scripts SQL manuais)
- Sem model validation automática (Pydantic cobre a validação de input/output)

---

### ADR-004: Schemas PostgreSQL separados (public / app)

**Contexto:** A BD contém dados públicos (acórdãos) e dados pessoais (utilizadores, RGPD).

**Decisão:** Schema `public` para acórdãos, schema `app` para utilizadores e dados pessoais.

**Razões:**
- RGPD: apagar dados de um utilizador (CASCADE no schema app) sem tocar nos acórdãos
- Backups seletivos: dump de `public` pode ser partilhado; dump de `app` é confidencial
- Separação lógica clara: acórdãos são read-heavy (crawler escreve, API lê), users são read-write
- Eventual separação em BDs distintas se necessário

**Trade-offs:**
- Foreign keys cross-schema (app.anotacoes → public.acordaos) funcionam mas tornam o dump parcial mais complexo
- Ligeiramente mais complexo que tudo no schema default

---

### ADR-005: Next.js como pure frontend (sem Server Actions para mutações)

**Contexto:** Next.js 14+ oferece Server Components e Server Actions, que permitem lógica server-side no frontend.

**Decisão:** Usar Server Components para SSR/data fetching, mas toda a lógica de mutação vive no FastAPI. Sem Server Actions para writes.

**Razões:**
- Toda a lógica de negócio centralizada num sítio (FastAPI)
- API reutilizável (futuro: mobile app, API pública)
- Mais fácil de testar (API tests vs. full-stack tests)
- Evita duplicação de validação (Pydantic no FastAPI é suficiente)

**Trade-offs:**
- Dois servers a correr (Next.js + FastAPI)
- Latência extra no hop Next.js → FastAPI (negligível em localhost/Docker network)

---

### ADR-006: Redis apenas para rate limiting e sessões no MVP

**Contexto:** Redis está no stack mas o uso no MVP precisa de ser definido.

**Decisão:** No MVP, Redis serve apenas para rate limiting (INCR + EXPIRE) e cache de sessões (futuro). Cache de pesquisa adicionado na Fase 2 com dados reais de performance.

**Razões:**
- Meilisearch já responde em \&lt; 50ms — cache de pesquisa no MVP seria otimização prematura
- Rate limiting precisa de ser atómico (INCR é atómico em Redis, UPDATE na BD tem race conditions)
- Manter Redis no stack desde o início é barato e facilita adição futura de cache

**Trade-offs:**
- Serviço extra a correr (~50 MB RAM)
- Se Redis cair, rate limiting falha (fail-open: permitir pesquisa, não bloquear)

---

### ADR-007: Crawler STJ-first com generalização progressiva

**Contexto:** São 15 bases DGSI com variações no HTML. Tentar todas em paralelo aumenta o risco.

**Decisão:** Começar pelo STJ (maior e mais bem estruturado), validar parser + pipeline, depois generalizar.

**Razões:**
- STJ tem ~72.850 docs — dataset grande o suficiente para testar pesquisa e frontend
- HTML do STJ é o mais consistente (serve como gold standard)
- Permite desenvolver pesquisa e frontend em paralelo enquanto o scraping completo corre
- Erros no parser de um tribunal não bloqueiam os outros

**Sequência:**
1. STJ (~72k docs) — semana 1
2. STA + Relações (~246k docs) — semana 1-2
3. TCAs + restantes (~85k docs) — semana 2
