---
sidebar_position: 2
title: Documentacao Tecnica
---

# JurisPortugal — Documentação Técnica

> Guia completo para extrair, armazenar e servir toda a jurisprudência portuguesa da DGSI.

---

## Índice

1. [Visão Geral da Arquitetura](#1-visão-geral-da-arquitetura)
2. [Anatomia do Site DGSI](#2-anatomia-do-site-dgsi)
3. [Base de Dados](#3-base-de-dados)
4. [Utilizadores, Autenticação e Pagamentos](#35-pagamentos-com-stripe)
5. [Crawler / Scraper](#4-crawler--scraper)
6. [Motor de Pesquisa](#5-motor-de-pesquisa)
7. [API](#6-api)
8. [Frontend](#7-frontend)
9. [Setup Local](#8-setup-local)
10. [Deploy em Produção](#9-deploy-em-produção)
11. [Manutenção e Updates](#10-manutenção-e-updates)

---

## 1. Visão Geral da Arquitetura

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Frontend   │────▶│   REST API   │────▶│  PostgreSQL  │
│  (Next.js)   │     │  (FastAPI)   │     │   (dados)    │
└──────────────┘     └──────┬───────┘     └──────────────┘
                           │
                     ┌─────▼──────┐     ┌──────────────┐
                     │ Meilisearch│     │    Redis      │
                     │ (pesquisa) │     │   (cache)     │
                     └────────────┘     └──────────────┘

┌──────────────┐
│   Crawler    │──── cron job diário ───▶ DGSI.pt
│  (Scrapy)    │
└──────────────┘
```

### Stack

| Componente | Tecnologia | Versão mínima |
|---|---|---|
| Linguagem | Python | 3.11+ |
| Crawler | Scrapy | 2.11+ |
| Base de dados | PostgreSQL | 16+ |
| Pesquisa | Meilisearch | 1.6+ |
| API | FastAPI | 0.109+ |
| Cache | Redis | 7+ |
| Frontend | Next.js + React | 14+ |

---

## 2. Anatomia do Site DGSI

### 2.1 Tecnologia do site

A DGSI corre em **IBM Lotus Notes/Domino**. Todas as bases de dados são ficheiros `.nsf` (Notes Storage Facility). O servidor gera HTML estático — sem JavaScript dinâmico, sem SPA, sem CAPTCHAs, sem autenticação.

### 2.2 Mapa das bases de dados

Cada tribunal tem a sua própria base `.nsf` com URL próprio:

```python
BASES_JURISPRUDENCIA = {
    # Tribunais Superiores
    "STJ":   "https://www.dgsi.pt/jstj.nsf",    # 72.850 docs
    "STA":   "https://www.dgsi.pt/jsta.nsf",    # 89.508 docs
    "TC":    "https://www.dgsi.pt/atco1.nsf",   # 6.107 docs (até 1998)
    "TCONF": "https://www.dgsi.pt/jcon.nsf",    # 1.232 docs

    # Tribunais da Relação
    "TRP":   "https://www.dgsi.pt/jtrp.nsf",    # 63.320 docs
    "TRL":   "https://www.dgsi.pt/jtrl.nsf",    # 59.848 docs
    "TRC":   "https://www.dgsi.pt/jtrc.nsf",    # 16.288 docs
    "TRG":   "https://www.dgsi.pt/jtrg.nsf",    # 15.335 docs
    "TRE":   "https://www.dgsi.pt/jtre.nsf",    # 17.763 docs

    # Tribunais Centrais Administrativos
    "TCAS":  "https://www.dgsi.pt/jtca.nsf",    # 30.059 docs
    "TCAN":  "https://www.dgsi.pt/jtcn.nsf",    # 20.312 docs

    # Ministério Público
    "MPTCAS": "https://www.dgsi.pt/mptcasul.nsf", # 4.307 docs

    # Julgados de Paz
    "JP":    "https://www.dgsi.pt/cajp.nsf",     # 7.322 docs

    # Cláusulas Abusivas
    "CCA":   "https://www.dgsi.pt/jdgpj.nsf",   # 392 docs
}

# Total: ~404.643 documentos
```

### 2.3 Estrutura de URLs

#### Página de índice (listagem por ano)

```
https://www.dgsi.pt/{base}.nsf?OpenDatabase
https://www.dgsi.pt/{base}.nsf?OpenDatabase&Start=1      # página 1
https://www.dgsi.pt/{base}.nsf?OpenDatabase&Start=100    # página 2 (100 por página)
https://www.dgsi.pt/{base}.nsf?OpenDatabase&Start=201    # etc.
```

O parâmetro `Start` controla a paginação. Cada página lista ~30-100 acórdãos numa tabela HTML.

#### Página individual de acórdão

Cada acórdão tem um URL com dois IDs hexadecimais (view ID + document ID):

```
https://www.dgsi.pt/{base}.nsf/{view_id}/{doc_id}?OpenDocument

# Exemplos reais:
# STJ:
https://www.dgsi.pt/jstj.nsf/954f0ce6ad9dd8b980256b5f003fa814/49cc80d3476548d480258dc700398b0e?OpenDocument

# TRP:
https://www.dgsi.pt/jtrp.nsf/56a6e7121657f91e80257cda00381fdf/f72a895f44e5dc9280258dd5003970bd?OpenDocument
```

O `view_id` é fixo por tribunal. O `doc_id` é único por acórdão.

**View IDs conhecidos:**

```python
VIEW_IDS = {
    "STJ":   "954f0ce6ad9dd8b980256b5f003fa814",
    "TRP":   "56a6e7121657f91e80257cda00381fdf",
    "TRL":   "33182fc732316039802565fa00497eec",
    # Os restantes extraem-se da primeira página de cada base
}
```

### 2.4 Estrutura HTML de um acórdão

A página de cada acórdão é uma **tabela HTML** com pares campo/valor. A estrutura é consistente em todos os tribunais (com pequenas variações).

#### Campos extraíveis

```
┌─────────────────────┬──────────────────────────────────────────┐
│ Campo HTML          │ Descrição                                │
├─────────────────────┼──────────────────────────────────────────┤
│ Processo            │ Número do processo (ex: 253/21.0T9FND)   │
│ Nº Convencional     │ Código interno (ex: JTRP000, 3.ª SECÇÃO)│
│ Relator             │ Nome do juiz relator                     │
│ Descritores         │ Tags jurídicas separadas por \n          │
│ Data do Acordão     │ Data no formato MM/DD/YYYY               │
│ Votação             │ Ex: UNANIMIDADE, COM VOTO VENCIDO        │
│ Texto Integral      │ "S" se tem texto completo                │
│ Privacidade         │ Nível (1 = público)                      │
│ Meio Processual     │ Ex: RECURSO PENAL, REVISTA               │
│ Decisão             │ Ex: PROVIDO, NEGADO PROVIMENTO           │
│ Indicações Eventuais│ Secção, etc.                             │
│ Área Temática       │ Área do direito (nem sempre preenchido)  │
│ Sumário             │ Resumo estruturado (I, II, III...)       │
│ Decisão Texto Int.  │ Texto completo do acórdão                │
│ Nº do Documento     │ ID oficial (ex: RP202604091594/25.3T9...)│
│ Reclamações         │ Reclamações (raro)                       │
│ Legislação Nacional │ Leis citadas (quando disponível)         │
│ Jurisprudência Nac. │ Outros acórdãos citados                  │
│ Legislação Comunit. │ Legislação europeia citada               │
└─────────────────────┴──────────────────────────────────────────┘
```

#### HTML real (simplificado)

```html
<!-- A página é uma tabela gigante com este padrão repetido: -->
<table>
  <tr>
    <td><b>Processo:</b></td>
    <td>
      <table><tr><td><b>253/21.0T9FND.C1.S2</b></td></tr></table>
    </td>
  </tr>
  <tr>
    <td><b>Relator:</b></td>
    <td><b>LOPES DA MOTA</b></td>
  </tr>
  <tr>
    <td><b>Descritores:</b></td>
    <td><b>RECURSO DE ACÓRDÃO DA RELAÇÃO
ABSOLVIÇÃO EM 1.ª INSTÂNCIA
CONDENAÇÃO NA RELAÇÃO
PREVARICAÇÃO</b></td>
  </tr>
  <tr>
    <td><b>Sumário :</b></td>  <!-- nota: espaço antes dos : -->
    <td>I. O recurso tem por objeto...</td>
  </tr>
  <tr>
    <td><b>Decisão Texto Integral:</b></td>
    <td>Proc n.º 253/21.0T9FND.C1.S2...</td>
  </tr>
</table>
```

**Encoding:** ISO-8859-1 (Latin-1). Deve ser convertido para UTF-8.

**Particularidades importantes:**
- Os descritores estão separados por newlines dentro de uma célula
- O sumário usa numeração romana (I, II, III...) como parágrafos
- A data está em formato americano: `MM/DD/YYYY`
- Alguns campos têm `<b>` à volta do valor, outros não
- O label "Sumário" tem um espaço antes dos dois pontos: `"Sumário :"`
- Tabelas aninhadas dentro de algumas células (ex: Processo)
- Imagens espaçadoras invisíveis (1x1 px) entre algumas linhas

### 2.5 Estrutura HTML do índice (listagem)

```html
<!-- Tabela com todos os acórdãos listados: -->
<table>
  <tr>
    <td>03/25/2026</td>
    <td><a href="/jstj.nsf/.../49cc80d3...?OpenDocument">253/21.0T9FND.C1.S2</a></td>
    <td>LOPES DA MOTA</td>
    <td>RECURSO DE ACÓRDÃO DA RELAÇÃO  ABSOLVIÇÃO EM 1.ª INSTÂNCIA...</td>
  </tr>
  <!-- mais linhas... -->
</table>

<!-- Paginação: -->
<a href="?OpenDatabase&Start=1">Anterior</a>
<a href="?OpenDatabase&Start=142">Seguinte</a>
```

---

## 3. Base de Dados

### 3.1 Schema PostgreSQL

```sql
-- =============================================================
-- SCHEMA PRINCIPAL
-- =============================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- para pesquisa fuzzy

-- Tabela principal de acórdãos
CREATE TABLE acordaos (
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

    -- Full-text search
    search_vector   TSVECTOR GENERATED ALWAYS AS (
        setweight(to_tsvector('portuguese', coalesce(processo, '')), 'A') ||
        setweight(to_tsvector('portuguese', coalesce(sumario, '')), 'B') ||
        setweight(to_tsvector('portuguese', coalesce(texto_integral, '')), 'C')
    ) STORED,

    UNIQUE(tribunal, processo)
);

-- Descritores (tags jurídicas)
CREATE TABLE descritores (
    id          SERIAL PRIMARY KEY,
    nome        VARCHAR(300) NOT NULL,
    nome_normalizado VARCHAR(300) NOT NULL,  -- lowercase, sem acentos
    UNIQUE(nome_normalizado)
);

-- Relação N:N acórdão <-> descritores
CREATE TABLE acordao_descritores (
    acordao_id   INT REFERENCES acordaos(id) ON DELETE CASCADE,
    descritor_id INT REFERENCES descritores(id) ON DELETE CASCADE,
    posicao      SMALLINT DEFAULT 0,  -- ordem de aparição
    PRIMARY KEY (acordao_id, descritor_id)
);

-- Legislação citada
CREATE TABLE legislacao_citada (
    id          SERIAL PRIMARY KEY,
    acordao_id  INT REFERENCES acordaos(id) ON DELETE CASCADE,
    tipo        VARCHAR(20) DEFAULT 'nacional', -- nacional, comunitaria
    referencia  TEXT NOT NULL,
    diploma     VARCHAR(300)
);

-- Citações cruzadas entre acórdãos
CREATE TABLE citacoes (
    id              SERIAL PRIMARY KEY,
    acordao_id      INT REFERENCES acordaos(id) ON DELETE CASCADE,
    citado_id       INT REFERENCES acordaos(id) ON DELETE SET NULL,
    referencia_raw  TEXT NOT NULL,  -- texto original da citação
    UNIQUE(acordao_id, referencia_raw)
);

-- Relatores (tabela auxiliar para normalização)
CREATE TABLE relatores (
    id              SERIAL PRIMARY KEY,
    nome            VARCHAR(200) NOT NULL,
    nome_normalizado VARCHAR(200) NOT NULL,
    tribunal        VARCHAR(10),
    total_acordaos  INT DEFAULT 0,
    UNIQUE(nome_normalizado, tribunal)
);

-- =============================================================
-- ÍNDICES
-- =============================================================

-- Pesquisa full-text
CREATE INDEX idx_acordaos_search ON acordaos USING GIN(search_vector);

-- Filtros comuns
CREATE INDEX idx_acordaos_tribunal ON acordaos(tribunal);
CREATE INDEX idx_acordaos_data ON acordaos(data_sessao DESC);
CREATE INDEX idx_acordaos_relator ON acordaos(relator);
CREATE INDEX idx_acordaos_area ON acordaos(area_tematica);
CREATE INDEX idx_acordaos_processo ON acordaos(processo);

-- Para pesquisa fuzzy de nomes
CREATE INDEX idx_acordaos_relator_trgm ON acordaos USING GIN(relator gin_trgm_ops);
CREATE INDEX idx_acordaos_processo_trgm ON acordaos USING GIN(processo gin_trgm_ops);

-- Descritores
CREATE INDEX idx_descritores_nome ON descritores(nome_normalizado);
CREATE INDEX idx_acordao_descritores_desc ON acordao_descritores(descritor_id);

-- Legislação
CREATE INDEX idx_legislacao_acordao ON legislacao_citada(acordao_id);

-- Citações
CREATE INDEX idx_citacoes_acordao ON citacoes(acordao_id);
CREATE INDEX idx_citacoes_citado ON citacoes(citado_id);

-- Hash para deteção de alterações
CREATE INDEX idx_acordaos_hash ON acordaos(hash_conteudo);

-- =============================================================
-- VIEWS ÚTEIS
-- =============================================================

-- Estatísticas por tribunal
CREATE VIEW stats_tribunais AS
SELECT
    tribunal,
    COUNT(*) as total_acordaos,
    MIN(data_sessao) as primeiro_acordao,
    MAX(data_sessao) as ultimo_acordao,
    COUNT(DISTINCT relator) as total_relatores
FROM acordaos
GROUP BY tribunal
ORDER BY total_acordaos DESC;

-- Top descritores
CREATE VIEW top_descritores AS
SELECT
    d.nome,
    COUNT(*) as total_acordaos
FROM descritores d
JOIN acordao_descritores ad ON d.id = ad.descritor_id
GROUP BY d.id, d.nome
ORDER BY total_acordaos DESC;

-- Acórdãos recentes
CREATE VIEW acordaos_recentes AS
SELECT
    a.id, a.tribunal, a.processo, a.data_sessao,
    a.relator, a.sumario, a.decisao_resumo, a.area_tematica,
    array_agg(d.nome ORDER BY ad.posicao) as descritores
FROM acordaos a
LEFT JOIN acordao_descritores ad ON a.id = ad.acordao_id
LEFT JOIN descritores d ON ad.descritor_id = d.id
GROUP BY a.id
ORDER BY a.data_sessao DESC;
```

### 3.2 Queries de exemplo

```sql
-- Pesquisa full-text com ranking
SELECT
    id, tribunal, processo, data_sessao, relator,
    ts_rank(search_vector, query) AS rank,
    ts_headline('portuguese', sumario, query,
        'StartSel=<mark>, StopSel=</mark>, MaxWords=50') AS sumario_highlight
FROM acordaos, plainto_tsquery('portuguese', 'responsabilidade civil acidente viação') query
WHERE search_vector @@ query
ORDER BY rank DESC
LIMIT 20;

-- Filtro combinado: tribunal + data + área
SELECT * FROM acordaos
WHERE tribunal IN ('STJ', 'TRL')
  AND data_sessao >= '2024-01-01'
  AND area_tematica = 'Civil'
ORDER BY data_sessao DESC;

-- Acórdãos por descritor
SELECT a.*
FROM acordaos a
JOIN acordao_descritores ad ON a.id = ad.acordao_id
JOIN descritores d ON ad.descritor_id = d.id
WHERE d.nome_normalizado = 'responsabilidade civil'
ORDER BY a.data_sessao DESC;

-- Acórdãos que citam um acórdão específico
SELECT a.*
FROM acordaos a
JOIN citacoes c ON a.id = c.acordao_id
WHERE c.citado_id = 12345;
```

### 3.3 Schema de Utilizadores e Subscrições

```sql
-- =============================================================
-- UTILIZADORES E SUBSCRIÇÕES
-- =============================================================

-- Utilizadores
CREATE TABLE users (
    id                  SERIAL PRIMARY KEY,
    email               VARCHAR(255) UNIQUE NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    nome                VARCHAR(200),

    -- Plano e subscrição
    plano               VARCHAR(20) DEFAULT 'free',  -- free, pro
    stripe_customer_id  VARCHAR(100),
    stripe_sub_id       VARCHAR(100),
    plano_ativo_ate     DATE,             -- NULL = free forever
    ciclo_pagamento     VARCHAR(10),      -- mensal, anual

    -- Rate limiting (free = 10 pesquisas/dia)
    pesquisas_hoje      INT DEFAULT 0,
    pesquisas_reset     DATE DEFAULT CURRENT_DATE,

    -- Sessão única ativa (anti-partilha)
    session_token       VARCHAR(255),
    session_criada_em   TIMESTAMP,

    -- Metadados
    ultimo_login        TIMESTAMP,
    criado_em           TIMESTAMP DEFAULT NOW(),
    ativo               BOOLEAN DEFAULT TRUE
);

-- Pesquisas guardadas (Pro)
CREATE TABLE pesquisas_guardadas (
    id          SERIAL PRIMARY KEY,
    user_id     INT REFERENCES users(id) ON DELETE CASCADE,
    nome        VARCHAR(200) NOT NULL,
    query       TEXT NOT NULL,
    filtros     JSONB DEFAULT '{}',
    -- Alertas: se true, envia email quando há novos acórdãos
    alerta_ativo    BOOLEAN DEFAULT FALSE,
    alerta_frequencia VARCHAR(20) DEFAULT 'diario', -- diario, semanal
    ultimo_alerta   TIMESTAMP,
    criado_em   TIMESTAMP DEFAULT NOW()
);

-- Anotações privadas em acórdãos (Pro)
CREATE TABLE anotacoes (
    id          SERIAL PRIMARY KEY,
    user_id     INT REFERENCES users(id) ON DELETE CASCADE,
    acordao_id  INT REFERENCES acordaos(id) ON DELETE CASCADE,
    texto       TEXT NOT NULL,
    cor         VARCHAR(20) DEFAULT 'amarelo', -- amarelo, azul, verde, vermelho
    criado_em   TIMESTAMP DEFAULT NOW(),
    atualizado_em TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, acordao_id)  -- uma anotação por acórdão por user
);

-- Coleções/pastas de acórdãos (Pro)
CREATE TABLE colecoes (
    id          SERIAL PRIMARY KEY,
    user_id     INT REFERENCES users(id) ON DELETE CASCADE,
    nome        VARCHAR(200) NOT NULL,
    descricao   TEXT,
    criado_em   TIMESTAMP DEFAULT NOW()
);

CREATE TABLE colecao_acordaos (
    colecao_id  INT REFERENCES colecoes(id) ON DELETE CASCADE,
    acordao_id  INT REFERENCES acordaos(id) ON DELETE CASCADE,
    adicionado_em TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (colecao_id, acordao_id)
);

-- Histórico de pesquisa (Pro)
CREATE TABLE historico_pesquisas (
    id          SERIAL PRIMARY KEY,
    user_id     INT REFERENCES users(id) ON DELETE CASCADE,
    query       TEXT NOT NULL,
    filtros     JSONB DEFAULT '{}',
    total_resultados INT,
    criado_em   TIMESTAMP DEFAULT NOW()
);

-- Registo de pagamentos (para auditoria)
CREATE TABLE pagamentos (
    id                  SERIAL PRIMARY KEY,
    user_id             INT REFERENCES users(id),
    stripe_payment_id   VARCHAR(100),
    stripe_invoice_id   VARCHAR(100),
    valor_cents         INT NOT NULL,           -- em cêntimos (200 = €2.00)
    moeda               VARCHAR(3) DEFAULT 'eur',
    estado              VARCHAR(20) NOT NULL,   -- succeeded, failed, refunded
    tipo                VARCHAR(20),            -- subscription, one_time
    periodo_inicio      DATE,
    periodo_fim         DATE,
    criado_em           TIMESTAMP DEFAULT NOW()
);

-- Índices para users
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_stripe ON users(stripe_customer_id);
CREATE INDEX idx_users_plano ON users(plano);
CREATE INDEX idx_pesquisas_guardadas_user ON pesquisas_guardadas(user_id);
CREATE INDEX idx_pesquisas_guardadas_alerta ON pesquisas_guardadas(alerta_ativo) WHERE alerta_ativo = TRUE;
CREATE INDEX idx_anotacoes_user ON anotacoes(user_id);
CREATE INDEX idx_anotacoes_acordao ON anotacoes(acordao_id);
CREATE INDEX idx_historico_user ON historico_pesquisas(user_id);
CREATE INDEX idx_pagamentos_user ON pagamentos(user_id);
```

### 3.4 Queries de utilizadores

```sql
-- Verificar se user é Pro e pode pesquisar
SELECT
    plano,
    pesquisas_hoje,
    CASE
        WHEN plano = 'pro' AND plano_ativo_ate >= CURRENT_DATE THEN TRUE
        WHEN plano = 'free' AND pesquisas_hoje \&lt; 10 THEN TRUE
        ELSE FALSE
    END AS pode_pesquisar
FROM users WHERE id = $1;

-- Reset diário do contador de pesquisas (cron ou na query)
UPDATE users
SET pesquisas_hoje = 0, pesquisas_reset = CURRENT_DATE
WHERE pesquisas_reset < CURRENT_DATE;

-- Pesquisas guardadas com alertas ativos (para o job de alertas)
SELECT pg.*, u.email, u.nome
FROM pesquisas_guardadas pg
JOIN users u ON pg.user_id = u.id
WHERE pg.alerta_ativo = TRUE
  AND u.plano = 'pro'
  AND u.plano_ativo_ate >= CURRENT_DATE;

-- Stats de utilização por user
SELECT
    u.id, u.email, u.plano, u.criado_em,
    COUNT(DISTINCT h.id) as total_pesquisas,
    COUNT(DISTINCT a.id) as total_anotacoes,
    COUNT(DISTINCT pg.id) as total_guardadas
FROM users u
LEFT JOIN historico_pesquisas h ON u.id = h.user_id
LEFT JOIN anotacoes a ON u.id = a.user_id
LEFT JOIN pesquisas_guardadas pg ON u.id = pg.user_id
GROUP BY u.id;
```

---

## 3.5 Pagamentos com Stripe

### Porquê Stripe

Para €2/mês em Portugal, Stripe é a melhor opção: aceita cartões (Visa, Mastercard) e MB WAY, gere subscrições recorrentes automaticamente, e trata de retries, faturas, cancelamentos e compliance PCI.

### Taxas

```
Stripe Europa: 1.5% + €0.25 por transação

Subscrição mensal (€2.00):
  Taxa Stripe:  €0.25 + €0.03 = €0.28
  Receita líq:  €1.72
  Taxa efetiva: 14%

Subscrição anual (€20.00 — desconto de €4):
  Taxa Stripe:  €0.25 + €0.30 = €0.55
  Receita líq:  €19.45
  Taxa efetiva: 2.75%

CONCLUSÃO: Incentivar pagamento anual.
  Mensal: 12 × €1.72 = €20.64/ano líquido
  Anual:  1 × €19.45 = €19.45/ano líquido
  Diferença pequena, mas anual dá cash upfront e menor churn.
```

### Configuração Stripe

```python
# config/stripe_config.py

import stripe

stripe.api_key = "sk_live_..."  # ou sk_test_ para desenvolvimento

# Criar os produtos e preços (correr uma vez)
def setup_stripe_products():
    """
    Criar produto e preços no Stripe.
    Correr uma vez via script, depois usar os price IDs.
    """
    # Produto
    product = stripe.Product.create(
        name="JurisPortugal Pro",
        description="Pesquisa ilimitada, alertas, anotações, exportação",
    )

    # Preço mensal
    price_mensal = stripe.Price.create(
        product=product.id,
        unit_amount=200,          # €2.00 em cêntimos
        currency="eur",
        recurring={"interval": "month"},
        metadata={"ciclo": "mensal"},
    )

    # Preço anual (com desconto)
    price_anual = stripe.Price.create(
        product=product.id,
        unit_amount=2000,         # €20.00 em cêntimos
        currency="eur",
        recurring={"interval": "year"},
        metadata={"ciclo": "anual"},
    )

    print(f"Product ID: {product.id}")
    print(f"Price mensal ID: {price_mensal.id}")
    print(f"Price anual ID: {price_anual.id}")
    # Guardar estes IDs no .env
```

### Fluxo de checkout

```python
# api/payments.py

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse
import stripe

router = APIRouter()

PRICES = {
    "mensal": "price_xxxxx",   # ID do Stripe
    "anual": "price_yyyyy",
}

@router.post("/checkout")
async def create_checkout(ciclo: str, user_id: int):
    """
    Cria sessão de checkout no Stripe.
    O user é redirecionado para a página de pagamento hosted pelo Stripe.
    Após pagamento, Stripe redireciona de volta e envia webhook.

    Fluxo:
    1. Frontend chama POST /checkout com ciclo=mensal|anual
    2. API cria Stripe Checkout Session
    3. Frontend redireciona user para session.url (página Stripe)
    4. User paga com cartão ou MB WAY
    5. Stripe redireciona para success_url
    6. Em paralelo, Stripe envia webhook → API ativa plano
    """
    if ciclo not in PRICES:
        raise HTTPException(400, "Ciclo inválido")

    # Buscar ou criar customer no Stripe
    user = get_user(user_id)  # query à BD

    if not user.stripe_customer_id:
        customer = stripe.Customer.create(
            email=user.email,
            name=user.nome,
            metadata={"user_id": str(user_id)},
        )
        update_user_stripe_id(user_id, customer.id)
        customer_id = customer.id
    else:
        customer_id = user.stripe_customer_id

    # Criar sessão de checkout
    session = stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=["card"],  # MB WAY via card
        line_items=[{
            "price": PRICES[ciclo],
            "quantity": 1,
        }],
        mode="subscription",
        success_url="https://jurisportugal.pt/pro/sucesso?session={CHECKOUT_SESSION_ID}",
        cancel_url="https://jurisportugal.pt/pro/cancelado",
        metadata={"user_id": str(user_id)},
    )

    return {"checkout_url": session.url}


@router.post("/webhook")
async def stripe_webhook(request: Request):
    """
    Recebe eventos do Stripe via webhook.
    Configurar no dashboard Stripe: endpoint URL + signing secret.

    Eventos relevantes:
    - checkout.session.completed    → Ativar plano Pro
    - invoice.paid                  → Renovar plano Pro
    - invoice.payment_failed        → Marcar falha (Stripe retenta 3x)
    - customer.subscription.deleted → Downgrade para free
    """
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    endpoint_secret = "whsec_..."

    try:
        event = stripe.Webhook.construct_event(
            payload, sig, endpoint_secret
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        raise HTTPException(400, "Webhook inválido")

    # ─── Processar eventos ───

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = int(session["metadata"]["user_id"])
        sub_id = session["subscription"]

        # Ativar plano Pro
        activate_pro(user_id, sub_id)

    elif event["type"] == "invoice.paid":
        invoice = event["data"]["object"]
        customer_id = invoice["customer"]
        periodo_fim = invoice["lines"]["data"][0]["period"]["end"]

        # Renovar plano
        renew_pro(customer_id, periodo_fim)

    elif event["type"] == "invoice.payment_failed":
        invoice = event["data"]["object"]
        customer_id = invoice["customer"]
        attempt = invoice["attempt_count"]

        # Stripe retenta automaticamente 3x
        # Enviar email ao user a avisar
        if attempt >= 3:
            downgrade_to_free(customer_id)

    elif event["type"] == "customer.subscription.deleted":
        sub = event["data"]["object"]
        customer_id = sub["customer"]

        # Cancelamento — downgrade para free
        downgrade_to_free(customer_id)

    return {"status": "ok"}


@router.post("/cancelar")
async def cancel_subscription(user_id: int):
    """
    Cancela subscrição. O acesso Pro mantém-se até ao fim
    do período já pago (cancel_at_period_end).
    """
    user = get_user(user_id)
    if not user.stripe_sub_id:
        raise HTTPException(400, "Sem subscrição ativa")

    # Cancelar no fim do período (não imediatamente)
    stripe.Subscription.modify(
        user.stripe_sub_id,
        cancel_at_period_end=True,
    )

    return {"message": "Subscrição cancelada no fim do período atual"}


# ─── Funções auxiliares ───

def activate_pro(user_id, sub_id):
    """Ativa plano Pro na BD."""
    # UPDATE users SET plano='pro', stripe_sub_id=sub_id,
    # plano_ativo_ate = (data do fim do primeiro período)
    # WHERE id = user_id
    pass

def renew_pro(customer_id, periodo_fim):
    """Renova data de expiração do plano Pro."""
    # UPDATE users SET plano_ativo_ate = periodo_fim
    # WHERE stripe_customer_id = customer_id
    pass

def downgrade_to_free(customer_id):
    """Downgrade para free após falha ou cancelamento."""
    # UPDATE users SET plano='free', stripe_sub_id=NULL,
    # plano_ativo_ate=NULL
    # WHERE stripe_customer_id = customer_id
    pass
```

### Sessão única ativa (anti-partilha de contas)

```python
# api/auth.py

import secrets
from datetime import datetime

async def login(email: str, password: str):
    """
    Login com sessão única.
    Se o user faz login noutro dispositivo, a sessão anterior expira.
    """
    user = get_user_by_email(email)
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Credenciais inválidas")

    # Gerar novo token — invalida qualquer sessão anterior
    new_token = secrets.token_urlsafe(32)

    # UPDATE users SET session_token = new_token,
    #   session_criada_em = NOW(), ultimo_login = NOW()
    # WHERE id = user.id
    update_session(user.id, new_token)

    return {"token": new_token, "plano": user.plano}


async def verify_session(token: str):
    """
    Middleware que verifica se o token é válido.
    Se o user fez login noutro sítio, este token já não é válido.
    """
    user = get_user_by_token(token)
    if not user:
        raise HTTPException(401, "Sessão expirada. Faça login novamente.")
    return user
```

### Rate limiting (plano free)

```python
# api/middleware.py

async def check_rate_limit(user):
    """
    Free: 10 pesquisas/dia
    Pro: ilimitado

    O contador reseta à meia-noite.
    """
    if user.plano == "pro" and user.plano_ativo_ate >= date.today():
        return True  # sem limite

    # Reset diário
    if user.pesquisas_reset < date.today():
        reset_daily_counter(user.id)
        user.pesquisas_hoje = 0

    if user.pesquisas_hoje >= 10:
        raise HTTPException(
            429,
            "Limite de 10 pesquisas diárias atingido. "
            "Faz upgrade para Pro por €2/mês para pesquisas ilimitadas."
        )

    increment_search_counter(user.id)
    return True
```

### Job de alertas (pesquisas guardadas)

```python
# scripts/send_alerts.py
"""
Cron job diário (ex: 07:00, depois do daily_update do crawler).
Para cada pesquisa guardada com alerta ativo:
  1. Corre a pesquisa
  2. Compara com a última vez que o alerta foi enviado
  3. Se há resultados novos, envia email ao user
"""

def run_alerts():
    # Buscar todas as pesquisas com alerta ativo
    alertas = get_active_alerts()

    for alerta in alertas:
        # Verificar frequência
        if alerta.alerta_frequencia == 'semanal':
            if alerta.ultimo_alerta and \
               (date.today() - alerta.ultimo_alerta.date()).days \&lt; 7:
                continue

        # Correr pesquisa no Meilisearch
        resultados = search_acordaos(
            query=alerta.query,
            filtros=alerta.filtros,
            data_desde=alerta.ultimo_alerta or alerta.criado_em,
        )

        if resultados:
            # Enviar email via Resend
            send_alert_email(
                to=alerta.email,
                nome=alerta.nome_pesquisa,
                novos=len(resultados),
                resultados=resultados[:5],  # top 5 no email
            )

            # Atualizar timestamp
            update_alert_timestamp(alerta.id)
```

### Crontab atualizado

```cron
# Atualização de acórdãos (06:00)
0 6 * * * cd /app && python scripts/daily_update.py

# Envio de alertas (07:00, depois dos acórdãos atualizarem)
0 7 * * * cd /app && python scripts/send_alerts.py

# Reset contadores de pesquisa free (00:01)
1 0 * * * cd /app && python scripts/reset_counters.py

# Backup da BD (03:00)
0 3 * * * pg_dump jurisportugal | gzip > /backups/juris_$(date +\%Y\%m\%d).sql.gz

# Limpeza de backups >30 dias (04:00)
0 4 * * * find /backups -name "juris_*.sql.gz" -mtime +30 -delete
```

### Variáveis de ambiente atualizadas

```bash
# .env

# Base de dados
DATABASE_URL=postgresql://postgres:password@localhost:5432/jurisportugal

# Pesquisa
MEILISEARCH_URL=http://localhost:7700
MEILISEARCH_KEY=dev-key

# Cache
REDIS_URL=redis://localhost:6379

# Stripe
STRIPE_SECRET_KEY=sk_test_...          # sk_live_ em produção
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_MENSAL=price_...
STRIPE_PRICE_ANUAL=price_...

# Email (Resend)
RESEND_API_KEY=re_...
EMAIL_FROM=alertas@jurisportugal.pt

# Auth
JWT_SECRET=...                          # ou session secret
SESSION_EXPIRY_HOURS=720                # 30 dias

# App
API_PORT=8000
FRONTEND_URL=http://localhost:3000
```

---

## 4. Crawler / Scraper

### 4.1 Dependências Python

```txt
# requirements.txt
scrapy>=2.11
beautifulsoup4>=4.12
lxml>=5.0
psycopg2-binary>=2.9
hashlib-additional>=1.0
unidecode>=1.3
python-dateutil>=2.8

# API
fastapi>=0.109
uvicorn>=0.27
pydantic>=2.0

# Auth e pagamentos
stripe>=8.0
passlib[bcrypt]>=1.7
python-jose[cryptography]>=3.3

# Email
resend>=0.7

# Search
meilisearch>=0.31

# Cache
redis>=5.0
```

### 4.2 Estrutura do projeto

```
crawler/
├── scrapy.cfg
├── requirements.txt
├── jurisportugal/
│   ├── __init__.py
│   ├── settings.py
│   ├── items.py
│   ├── pipelines.py
│   ├── middlewares.py
│   └── spiders/
│       ├── __init__.py
│       ├── base_spider.py      # Spider base com lógica comum
│       ├── stj_spider.py       # STJ
│       ├── sta_spider.py       # STA
│       ├── relacoes_spider.py  # TRP, TRL, TRC, TRG, TRE
│       ├── tca_spider.py       # TCAS, TCAN
│       └── outros_spider.py    # TC, TConf, JP, CCA
├── parsers/
│   ├── __init__.py
│   ├── acordao_parser.py       # Extração de campos do HTML
│   ├── index_parser.py         # Extração de URLs do índice
│   ├── encoding_utils.py       # Conversão ISO-8859-1 → UTF-8
│   └── normalizers.py          # Normalização de nomes, datas, descritores
└── scripts/
    ├── init_db.py              # Cria schema PostgreSQL
    ├── index_meilisearch.py    # Indexa dados no Meilisearch
    ├── stats.py                # Estatísticas do scraping
    └── daily_update.py         # Job de atualização diária
```

### 4.3 Spider base (pseudocódigo documentado)

```python
# jurisportugal/spiders/base_spider.py

import scrapy
from datetime import datetime
from jurisportugal.items import AcordaoItem
from parsers.acordao_parser import parse_acordao
from parsers.index_parser import parse_index_page

class BaseDGSISpider(scrapy.Spider):
    """
    Spider base para qualquer tribunal da DGSI.
    Subclasses só precisam de definir:
      - name: nome do spider (ex: "stj")
      - tribunal: código do tribunal (ex: "STJ")
      - base_url: URL da base .nsf (ex: "https://www.dgsi.pt/jstj.nsf")
      - view_id: ID da view Lotus Notes
    """

    # Configuração de rate limiting
    custom_settings = {
        "DOWNLOAD_DELAY": 1.0,           # 1 segundo entre requests
        "CONCURRENT_REQUESTS": 1,         # 1 request de cada vez
        "RANDOMIZE_DOWNLOAD_DELAY": True, # ±50% de variação
        "ROBOTSTXT_OBEY": True,
        "USER_AGENT": "JurisPortugal/1.0 (jurisprudencia; contacto@jurisportugal.pt)",
    }

    def start_requests(self):
        """
        Passo 1: Começar pela página de índice.
        Há duas estratégias:
          a) Scraping inicial: percorrer TODAS as páginas de índice
          b) Update diário: só a primeira página (acórdãos mais recentes)
        """
        url = f"{self.base_url}?OpenDatabase"
        yield scrapy.Request(url, callback=self.parse_index)

    def parse_index(self, response):
        """
        Passo 2: Extrair URLs de acórdãos da página de índice.

        A página de índice é uma tabela HTML com colunas:
        | SESSÃO | PROCESSO | RELATOR | DESCRITOR |

        Cada PROCESSO é um link para o acórdão completo.
        """
        # Extrair links de acórdãos
        acordao_links = parse_index_page(response)

        for link in acordao_links:
            yield scrapy.Request(
                response.urljoin(link),
                callback=self.parse_acordao
            )

        # Seguir paginação (link "Seguinte")
        next_page = response.css('a:contains("Seguinte")::attr(href)').get()
        if next_page:
            yield scrapy.Request(
                response.urljoin(next_page),
                callback=self.parse_index
            )

    def parse_acordao(self, response):
        """
        Passo 3: Extrair todos os campos de um acórdão individual.

        O parser lida com:
        - Encoding ISO-8859-1 → UTF-8
        - Tabelas aninhadas dentro de células
        - Variações entre tribunais nos nomes dos campos
        - Limpeza de HTML (imagens espaçadoras, tags vazias)
        """
        item = parse_acordao(response, self.tribunal)
        item["url_original"] = response.url
        yield item
```

### 4.4 Parser de acórdãos (pseudocódigo documentado)

```python
# parsers/acordao_parser.py

from bs4 import BeautifulSoup
from datetime import datetime
import hashlib
import re

# Mapa de labels HTML → campos no nosso schema
FIELD_MAP = {
    "processo":              "processo",
    "nº convencional":       "n_convencional",
    "relator":               "relator",
    "descritores":           "descritores_raw",
    "data do acordão":       "data_sessao_raw",
    "data do acórdão":       "data_sessao_raw",
    "votação":               "votacao",
    "texto integral":        "tem_texto_integral",
    "privacidade":           "privacidade",
    "meio processual":       "meio_processual",
    "decisão":               "decisao_resumo",
    "indicações eventuais":  "seccao",
    "área temática":         "area_tematica",
    "sumário":               "sumario",
    "sumário :":             "sumario",        # nota: espaço antes de :
    "decisão texto integral":"texto_integral",
    "decisão texto integral:":"texto_integral",
    "nº do documento":       "n_documento",
    "reclamações":           "reclamacoes",
    "legislação nacional":   "legislacao_nacional",
    "jurisprudência nacional":"jurisprudencia_nacional",
    "legislação comunitária":"legislacao_comunitaria",
}

def parse_acordao(response, tribunal):
    """
    Extrai todos os campos de uma página de acórdão DGSI.

    Estratégia:
    1. Encontrar todas as linhas <tr> da tabela principal
    2. Para cada linha, extrair o par label/value
    3. Mapear o label ao campo correto usando FIELD_MAP
    4. Normalizar datas, descritores, encoding
    5. Gerar hash do conteúdo para deteção de alterações

    Args:
        response: Scrapy response object
        tribunal: Código do tribunal (ex: "STJ")

    Returns:
        dict com todos os campos extraídos
    """
    # Converter encoding
    # A DGSI serve ISO-8859-1 mas declara mal o charset
    body = response.body.decode('iso-8859-1', errors='replace')
    soup = BeautifulSoup(body, 'lxml')

    item = {"tribunal": tribunal}

    # Iterar pelas linhas da tabela
    rows = soup.find_all("tr")
    for row in rows:
        cells = row.find_all("td", recursive=False)
        if len(cells) \&lt; 2:
            continue

        # O label está na primeira célula, em <b>
        label_tag = cells[0].find("b")
        if not label_tag:
            continue

        label = label_tag.get_text(strip=True).lower()
        # Remover ":" final se existir
        label = label.rstrip(":")

        # O valor está na segunda célula
        value = cells[1].get_text(separator="\n", strip=True)

        # Mapear para o nosso campo
        field = FIELD_MAP.get(label)
        if field:
            item[field] = value

    # ─── Pós-processamento ───

    # Data: converter de MM/DD/YYYY para YYYY-MM-DD
    if "data_sessao_raw" in item:
        item["data_sessao"] = parse_date(item.pop("data_sessao_raw"))

    # Descritores: separar por newline, limpar espaços
    if "descritores_raw" in item:
        raw = item.pop("descritores_raw")
        item["descritores"] = [
            d.strip()
            for d in re.split(r'\n+', raw)
            if d.strip()
        ]

    # Processo: limpar espaços e bold tags
    if "processo" in item:
        item["processo"] = item["processo"].strip()

    # Hash para detetar alterações futuras
    content_for_hash = f"{item.get('sumario','')}{item.get('texto_integral','')}"
    item["hash_conteudo"] = hashlib.sha256(
        content_for_hash.encode('utf-8')
    ).hexdigest()

    return item


def parse_date(date_str):
    """
    Converte data DGSI (MM/DD/YYYY) para formato ISO (YYYY-MM-DD).

    Exemplos:
        "03/25/2026" → "2026-03-25"
        "12/01/1998" → "1998-12-01"
    """
    try:
        dt = datetime.strptime(date_str.strip(), "%m/%d/%Y")
        return dt.strftime("%Y-%m-%d")
    except (ValueError, AttributeError):
        return None
```

### 4.5 Pipeline de armazenamento

```python
# jurisportugal/pipelines.py

import psycopg2
from unidecode import unidecode

class PostgresPipeline:
    """
    Pipeline Scrapy que armazena acórdãos em PostgreSQL.

    Lógica de upsert:
    - Se o acórdão não existe (tribunal + processo) → INSERT
    - Se existe mas o hash mudou → UPDATE
    - Se existe e o hash é igual → SKIP
    """

    def open_spider(self, spider):
        self.conn = psycopg2.connect(
            dbname="jurisportugal",
            user="postgres",
            password="password",
            host="localhost"
        )
        self.cur = self.conn.cursor()

    def close_spider(self, spider):
        self.conn.commit()
        self.cur.close()
        self.conn.close()

    def process_item(self, item, spider):
        # 1. Upsert do acórdão
        self.cur.execute("""
            INSERT INTO acordaos (
                tribunal, processo, data_sessao, relator, votacao,
                meio_processual, decisao_resumo, area_tematica, seccao,
                n_convencional, n_documento, privacidade,
                sumario, texto_integral, url_original, doc_id, hash_conteudo
            ) VALUES (
                %(tribunal)s, %(processo)s, %(data_sessao)s, %(relator)s,
                %(votacao)s, %(meio_processual)s, %(decisao_resumo)s,
                %(area_tematica)s, %(seccao)s, %(n_convencional)s,
                %(n_documento)s, %(privacidade)s,
                %(sumario)s, %(texto_integral)s, %(url_original)s,
                %(doc_id)s, %(hash_conteudo)s
            )
            ON CONFLICT (tribunal, processo) DO UPDATE SET
                sumario = EXCLUDED.sumario,
                texto_integral = EXCLUDED.texto_integral,
                hash_conteudo = EXCLUDED.hash_conteudo,
                atualizado_em = NOW()
            WHERE acordaos.hash_conteudo != EXCLUDED.hash_conteudo
        """, item)

        # 2. Obter ID do acórdão
        self.cur.execute(
            "SELECT id FROM acordaos WHERE tribunal = %s AND processo = %s",
            (item["tribunal"], item["processo"])
        )
        acordao_id = self.cur.fetchone()[0]

        # 3. Inserir descritores
        for i, desc_nome in enumerate(item.get("descritores", [])):
            nome_norm = unidecode(desc_nome).lower().strip()

            self.cur.execute("""
                INSERT INTO descritores (nome, nome_normalizado)
                VALUES (%s, %s)
                ON CONFLICT (nome_normalizado) DO NOTHING
                RETURNING id
            """, (desc_nome, nome_norm))

            result = self.cur.fetchone()
            if not result:
                self.cur.execute(
                    "SELECT id FROM descritores WHERE nome_normalizado = %s",
                    (nome_norm,)
                )
                result = self.cur.fetchone()

            self.cur.execute("""
                INSERT INTO acordao_descritores (acordao_id, descritor_id, posicao)
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
            """, (acordao_id, result[0], i))

        self.conn.commit()
        return item
```

### 4.6 Configurações Scrapy

```python
# jurisportugal/settings.py

BOT_NAME = "jurisportugal"
SPIDER_MODULES = ["jurisportugal.spiders"]

# Rate limiting — SER EDUCADO com o servidor
DOWNLOAD_DELAY = 1.0
CONCURRENT_REQUESTS = 1
RANDOMIZE_DOWNLOAD_DELAY = True
DOWNLOAD_TIMEOUT = 30

# Respeitar robots.txt
ROBOTSTXT_OBEY = True

# User agent identificável
USER_AGENT = "JurisPortugal/1.0 (+https://jurisportugal.pt; contacto@jurisportugal.pt)"

# Retry automático
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# Cache HTTP (evita re-downloads durante desenvolvimento)
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 86400  # 24h
HTTPCACHE_DIR = "httpcache"

# Pipeline
ITEM_PIPELINES = {
    "jurisportugal.pipelines.PostgresPipeline": 300,
}

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = "scraping.log"

# Exportação de backup
FEEDS = {
    "output/%(name)s_%(time)s.jsonl": {
        "format": "jsonlines",
        "encoding": "utf-8",
    }
}
```

### 4.7 Estimativa de tempo de scraping

```
Documentos totais:    ~404.643
Requests por segundo: ~1 (rate-limited)
Segundos necessários: ~404.643
Horas:               ~112 horas
Dias (24h corridos):  ~4.7 dias

Com margem para erros/retries: ~5-7 dias

Nota: o cache HTTP permite recomeçar sem re-download.
O job diário depois demora ~1-2 minutos (só ~40 novos/dia).
```

---

## 5. Motor de Pesquisa

### 5.1 Meilisearch — Configuração

```bash
# Instalar Meilisearch
curl -L https://install.meilisearch.com | sh

# Correr (desenvolvimento)
./meilisearch --master-key="chave-secreta-dev"

# Ou via Docker
docker run -p 7700:7700 \
  -v $(pwd)/meili_data:/meili_data \
  getmeili/meilisearch:latest \
  --master-key="chave-secreta-dev"
```

### 5.2 Configuração do índice

```python
# scripts/index_meilisearch.py

import meilisearch
import psycopg2

client = meilisearch.Client("http://localhost:7700", "chave-secreta-dev")

# Criar índice
index = client.index("acordaos")

# Configurar campos pesquisáveis (por ordem de prioridade)
index.update_searchable_attributes([
    "processo",
    "descritores",
    "sumario",
    "relator",
    "texto_integral",
])

# Campos filtráveis (para faceted search)
index.update_filterable_attributes([
    "tribunal",
    "data_sessao",
    "relator",
    "area_tematica",
    "descritores",
    "meio_processual",
    "decisao_resumo",
])

# Campos ordenáveis
index.update_sortable_attributes([
    "data_sessao",
])

# Sinónimos jurídicos portugueses
index.update_synonyms({
    "stj": ["supremo tribunal justiça"],
    "trp": ["relação porto"],
    "trl": ["relação lisboa"],
    "cc": ["código civil"],
    "cpc": ["código processo civil"],
    "cpp": ["código processo penal"],
    "cpa": ["código procedimento administrativo"],
    "rgpd": ["regulamento geral proteção dados"],
    "rc": ["responsabilidade civil"],
    "art": ["artigo"],
})

# Configurar ranking
index.update_ranking_rules([
    "words",
    "typo",
    "proximity",
    "attribute",
    "sort",
    "exactness",
])

# Configurar tokenizer para português
index.update_typo_tolerance({
    "minWordSizeForTypos": {
        "oneTypo": 4,
        "twoTypos": 8,
    }
})
```

### 5.3 Indexação dos dados

```python
# Extrair dados do PostgreSQL e indexar no Meilisearch
def index_all():
    conn = psycopg2.connect(dbname="jurisportugal")
    cur = conn.cursor()

    cur.execute("""
        SELECT
            a.id, a.tribunal, a.processo, a.data_sessao::text,
            a.relator, a.sumario, a.texto_integral,
            a.decisao_resumo, a.area_tematica, a.meio_processual,
            a.votacao, a.url_original,
            array_agg(d.nome) FILTER (WHERE d.nome IS NOT NULL) as descritores
        FROM acordaos a
        LEFT JOIN acordao_descritores ad ON a.id = ad.acordao_id
        LEFT JOIN descritores d ON ad.descritor_id = d.id
        GROUP BY a.id
    """)

    batch = []
    for row in cur:
        doc = {
            "id": row[0],
            "tribunal": row[1],
            "processo": row[2],
            "data_sessao": row[3],
            "relator": row[4],
            "sumario": row[5],
            "texto_integral": row[6][:5000] if row[6] else None,  # truncar para pesquisa
            "decisao_resumo": row[7],
            "area_tematica": row[8],
            "meio_processual": row[9],
            "votacao": row[10],
            "url_original": row[11],
            "descritores": row[12] or [],
        }
        batch.append(doc)

        if len(batch) >= 1000:
            index.add_documents(batch)
            batch = []

    if batch:
        index.add_documents(batch)

    conn.close()
```

---

## 6. API

### 6.1 Estrutura FastAPI

```python
# api/main.py

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
from datetime import date
import meilisearch
import psycopg2

app = FastAPI(
    title="JurisPortugal API",
    description="API de jurisprudência portuguesa",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restringir em produção
    allow_methods=["GET"],
    allow_headers=["*"],
)

meili = meilisearch.Client("http://localhost:7700", "chave-secreta")


# ─── Endpoints ───

@app.get("/search")
async def search(
    q: str = Query(..., min_length=1, description="Termos de pesquisa"),
    tribunal: Optional[List[str]] = Query(None, description="Filtrar por tribunal(is)"),
    area: Optional[str] = Query(None, description="Área temática"),
    relator: Optional[str] = Query(None, description="Nome do relator"),
    data_de: Optional[date] = Query(None, description="Data início (YYYY-MM-DD)"),
    data_ate: Optional[date] = Query(None, description="Data fim (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    """
    Pesquisa full-text em acórdãos com filtros combinados.
    Retorna resultados com highlight nos termos pesquisados.
    """
    filters = []
    if tribunal:
        tribunal_filter = " OR ".join(f'tribunal = "{t}"' for t in tribunal)
        filters.append(f"({tribunal_filter})")
    if area:
        filters.append(f'area_tematica = "{area}"')
    if data_de:
        filters.append(f'data_sessao >= "{data_de}"')
    if data_ate:
        filters.append(f'data_sessao <= "{data_ate}"')

    result = meili.index("acordaos").search(
        q,
        {
            "filter": " AND ".join(filters) if filters else None,
            "sort": ["data_sessao:desc"],
            "limit": per_page,
            "offset": (page - 1) * per_page,
            "attributesToHighlight": ["sumario", "texto_integral"],
            "highlightPreTag": "<mark>",
            "highlightPostTag": "</mark>",
            "attributesToCrop": ["texto_integral"],
            "cropLength": 200,
        }
    )

    return {
        "total": result["estimatedTotalHits"],
        "page": page,
        "per_page": per_page,
        "results": result["hits"],
    }


@app.get("/acordao/{acordao_id}")
async def get_acordao(acordao_id: int):
    """Retorna um acórdão completo com descritores e citações."""
    # Query PostgreSQL para dados completos
    # (Meilisearch trunca o texto_integral)
    pass


@app.get("/tribunais")
async def list_tribunais():
    """Lista tribunais com contagem de acórdãos."""
    pass


@app.get("/descritores")
async def list_descritores(
    q: Optional[str] = None,
    limit: int = Query(20, le=100),
):
    """Pesquisa autocomplete de descritores."""
    pass


@app.get("/relatores")
async def list_relatores(
    tribunal: Optional[str] = None,
    q: Optional[str] = None,
):
    """Lista relatores com contagem, filtráveis por tribunal."""
    pass


@app.get("/stats")
async def stats():
    """Estatísticas gerais: totais, últimos acórdãos, etc."""
    pass
```

---

## 7. Frontend

### 7.1 Estrutura Next.js

```
frontend/
├── package.json
├── next.config.js
├── tailwind.config.js
├── app/
│   ├── layout.tsx          # Layout global (nav, footer)
│   ├── page.tsx            # Homepage com pesquisa
│   ├── search/
│   │   └── page.tsx        # Página de resultados
│   ├── acordao/
│   │   └── [id]/
│   │       └── page.tsx    # Página individual de acórdão
│   ├── tribunal/
│   │   └── [codigo]/
│   │       └── page.tsx    # Listagem por tribunal
│   └── api/
│       └── search/
│           └── route.ts    # Proxy para a API FastAPI
├── components/
│   ├── SearchBar.tsx
│   ├── SearchFilters.tsx
│   ├── ResultCard.tsx
│   ├── AcordaoView.tsx     # Leitor de acórdão formatado
│   ├── DescritorBadge.tsx
│   ├── TribunalCard.tsx
│   └── Pagination.tsx
└── lib/
    ├── api.ts              # Cliente HTTP para a API
    └── types.ts            # TypeScript types
```

### 7.2 Funcionalidades prioritárias do frontend

```
MVP:
  ✓ Barra de pesquisa central com autocomplete
  ✓ Resultados com highlight e preview do sumário
  ✓ Filtros: tribunal, data, área, relator
  ✓ Página de acórdão com tipografia legível
  ✓ Descritores clicáveis como tags
  ✓ Responsivo (mobile-first)
  ✓ Link direto para o original na DGSI
  ✓ SEO (cada acórdão tem URL próprio indexável)

Fase 2:
  □ Pesquisas guardadas (localStorage → conta)
  □ Alertas por email (novo acórdão com termos X)
  □ Exportação PDF/DOCX
  □ Modo escuro
  □ Citações cruzadas (grafo visual)
  □ Estatísticas por tribunal/relator
```

---

## 8. Setup Local

### 8.1 Pré-requisitos

```bash
# macOS
brew install python@3.12 postgresql@16 redis node

# Ubuntu/Debian
sudo apt install python3.12 python3.12-venv postgresql-16 redis-server nodejs npm

# Meilisearch (qualquer OS)
curl -L https://install.meilisearch.com | sh
```

### 8.2 Setup passo a passo

```bash
# 1. Clonar o repo
git clone https://github.com/teu-user/jurisportugal.git
cd jurisportugal

# 2. Setup Python (crawler + API)
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Setup PostgreSQL
createdb jurisportugal
psql jurisportugal < schema.sql

# 4. Arrancar Meilisearch
./meilisearch --master-key="dev-key" &

# 5. Arrancar Redis
redis-server &

# 6. Correr o crawler (primeiro tribunal como teste)
cd crawler
scrapy crawl stj -a mode=test -a limit=100  # só 100 acórdãos para testar

# 7. Indexar no Meilisearch
python scripts/index_meilisearch.py

# 8. Arrancar a API
cd ../api
uvicorn main:app --reload --port 8000

# 9. Arrancar o frontend
cd ../frontend
npm install
npm run dev  # http://localhost:3000

# 10. Scraping completo (quando estiveres satisfeito com o teste)
cd ../crawler
scrapy crawl stj    # ~73k docs, ~20h
scrapy crawl sta    # ~90k docs, ~25h
scrapy crawl trp    # etc.
# Ou todos de uma vez:
python scripts/crawl_all.py  # ~5 dias
```

### 8.3 Variáveis de ambiente

```bash
# .env
DATABASE_URL=postgresql://postgres:password@localhost:5432/jurisportugal
MEILISEARCH_URL=http://localhost:7700
MEILISEARCH_KEY=dev-key
REDIS_URL=redis://localhost:6379
API_PORT=8000
FRONTEND_URL=http://localhost:3000
```

---

## 9. Deploy em Produção

### 9.1 Servidor recomendado

```
Hetzner CX41 ou equivalente:
  - 8 vCPU
  - 16 GB RAM
  - 160 GB SSD
  - ~€20-30/mês

Para começar, um CX31 (4 vCPU, 8GB RAM, 80GB) 
aguenta tranquilamente por ~€12/mês.
```

### 9.2 Stack de produção

```
Nginx (reverse proxy + SSL)
  ├── Frontend (Next.js, pm2)
  ├── API (FastAPI, gunicorn + uvicorn workers)
  ├── Meilisearch (systemd service)
  ├── PostgreSQL (systemd)
  └── Redis (systemd)

SSL: Let's Encrypt (certbot)
DNS: Cloudflare (free tier — CDN + DNS + DDoS protection)
Backups: pg_dump diário para object storage (Hetzner, €0.01/GB)
Monitoring: Sentry (free tier) + UptimeRobot (free)
```

### 9.3 Docker Compose (alternativa)

```yaml
# docker-compose.yml
version: '3.8'

services:
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: jurisportugal
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  meilisearch:
    image: getmeili/meilisearch:latest
    environment:
      MEILI_MASTER_KEY: ${MEILI_KEY}
    volumes:
      - meilidata:/meili_data
    ports:
      - "7700:7700"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  api:
    build: ./api
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@db:5432/jurisportugal
      MEILISEARCH_URL: http://meilisearch:7700
      REDIS_URL: redis://redis:6379
    ports:
      - "8000:8000"
    depends_on:
      - db
      - meilisearch
      - redis

  frontend:
    build: ./frontend
    environment:
      API_URL: http://api:8000
    ports:
      - "3000:3000"
    depends_on:
      - api

volumes:
  pgdata:
  meilidata:
```

---

## 10. Manutenção e Updates

### 10.1 Job diário de atualização

```python
# scripts/daily_update.py
"""
Cron job que corre 1x por dia (ex: 06:00).
Verifica os acórdãos mais recentes de cada tribunal.

Tempo estimado: 1-2 minutos
Novos acórdãos: ~20-50/dia no total
"""

# Para cada tribunal:
#   1. Fetch da primeira página de índice
#   2. Comparar URLs com a BD
#   3. Scrape apenas dos novos
#   4. Upsert em PostgreSQL
#   5. Atualizar índice Meilisearch
```

### 10.2 Crontab

```cron
# Atualização diária às 06:00
0 6 * * * cd /app && python scripts/daily_update.py >> /var/log/juris_update.log 2>&1

# Backup diário da BD às 03:00
0 3 * * * pg_dump jurisportugal | gzip > /backups/juris_$(date +\%Y\%m\%d).sql.gz

# Limpeza de backups antigos (manter 30 dias)
0 4 * * * find /backups -name "juris_*.sql.gz" -mtime +30 -delete
```

### 10.3 Monitorização

```
Alertas a configurar:
  - Crawler falhou (0 novos acórdãos em 48h)
  - Espaço em disco > 80%
  - API response time > 2s
  - Meilisearch down
  - PostgreSQL down
  - SSL certificate a expirar

Ferramentas:
  - UptimeRobot (free): health checks HTTP
  - Sentry (free tier): erros na API e frontend
  - pg_stat_statements: queries lentas no PostgreSQL
```

---

## Apêndice: Estimativa de Tamanho da BD

```
┌──────────────────────────────────────────────────────┐
│ DADOS RAW                                            │
│                                                      │
│ 404.643 acórdãos × ~30 KB cada = ~11.4 GB            │
│                                                      │
│ + Índices PostgreSQL (~30%)      = ~3.4 GB            │
│ + Full-text search vectors       = ~5.7 GB            │
│ + Tabelas auxiliares             = ~0.5 GB            │
│ ─────────────────────────────────────────────         │
│ PostgreSQL total                 = ~21 GB             │
│                                                      │
│ + Meilisearch índice             = ~14 GB             │
│ ─────────────────────────────────────────────         │
│ TOTAL EM DISCO                   = ~35 GB             │
│                                                      │
│ Crescimento: ~0.3 GB/ano (~40 novos/dia)             │
│ Requisito mínimo SSD: 60 GB (com margem)             │
│ RAM recomendada: 16 GB                               │
└──────────────────────────────────────────────────────┘
```
