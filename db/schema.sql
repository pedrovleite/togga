-- =============================================================
-- Togga — Schema PostgreSQL
-- Executado automaticamente pelo Docker na primeira inicialização
-- =============================================================

-- Extensões
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- =============================================================
-- SCHEMA PUBLIC — Acórdãos (dados públicos)
-- =============================================================

-- Tabela principal de acórdãos
CREATE TABLE public.acordaos (
    id              SERIAL PRIMARY KEY,
    tribunal        VARCHAR(10) NOT NULL,
    processo        VARCHAR(100) NOT NULL,
    data_sessao     DATE,
    relator         VARCHAR(200),
    votacao         VARCHAR(200),
    meio_processual VARCHAR(200),
    decisao_resumo  TEXT,
    area_tematica   VARCHAR(100),
    seccao          VARCHAR(100),
    n_convencional  VARCHAR(100),
    n_documento     VARCHAR(200),
    privacidade     TEXT,

    -- Campos de texto
    sumario         TEXT,
    texto_integral  TEXT,

    -- Campos de referência legal
    legislacao_nacional      TEXT,
    jurisprudencia_nacional  TEXT,
    legislacao_comunitaria   TEXT,

    -- Metadados de scraping
    url_original    TEXT NOT NULL UNIQUE,
    doc_id          VARCHAR(64),
    hash_conteudo   VARCHAR(64),
    source          VARCHAR(20) NOT NULL DEFAULT 'dgsi'
                    CHECK (source IN ('dgsi', 'tc_official')),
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

-- Stats de run do crawler (PRD backfill US-5.1).
-- Distingue trabalho útil (inserts_new + updates_changed) vs
-- desperdiçado (updates_noop) em cada run de spider.
CREATE TABLE public.crawl_run_stats (
    id                    SERIAL PRIMARY KEY,
    tribunal              VARCHAR(20) NOT NULL,
    spider                VARCHAR(50) NOT NULL,
    started_at            TIMESTAMP NOT NULL,
    finished_at           TIMESTAMP DEFAULT NOW(),
    inserts_new           INT NOT NULL DEFAULT 0,
    updates_changed       INT NOT NULL DEFAULT 0,
    updates_noop          INT NOT NULL DEFAULT 0,
    skipped_url_collision INT NOT NULL DEFAULT 0,
    finish_reason         VARCHAR(50)
);
CREATE INDEX idx_crawl_run_stats_tribunal_started
    ON public.crawl_run_stats(tribunal, started_at DESC);

-- Descritores (tags jurídicas)
CREATE TABLE public.descritores (
    id               SERIAL PRIMARY KEY,
    nome             TEXT NOT NULL,
    nome_normalizado TEXT NOT NULL,
    UNIQUE(nome_normalizado)
);

-- Relação N:N acórdão <-> descritores
CREATE TABLE public.acordao_descritores (
    acordao_id   INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    descritor_id INT REFERENCES public.descritores(id) ON DELETE CASCADE,
    posicao      SMALLINT DEFAULT 0,
    PRIMARY KEY (acordao_id, descritor_id)
);

-- Legislação citada
CREATE TABLE public.legislacao_citada (
    id          SERIAL PRIMARY KEY,
    acordao_id  INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    tipo        VARCHAR(20) DEFAULT 'nacional',
    referencia  TEXT NOT NULL,
    diploma     VARCHAR(300)
);

-- Citações cruzadas entre acórdãos
CREATE TABLE public.citacoes (
    id              SERIAL PRIMARY KEY,
    acordao_id      INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    citado_id       INT REFERENCES public.acordaos(id) ON DELETE SET NULL,
    referencia_raw  TEXT NOT NULL,
    UNIQUE(acordao_id, referencia_raw)
);

-- Relatores (tabela auxiliar para normalização)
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

-- Views úteis
CREATE VIEW public.stats_tribunais AS
SELECT
    tribunal,
    COUNT(*) as total,
    MIN(data_sessao) as primeiro,
    MAX(data_sessao) as ultimo,
    COUNT(DISTINCT relator) as relatores
FROM public.acordaos
GROUP BY tribunal
ORDER BY total DESC;

CREATE VIEW public.top_descritores AS
SELECT d.nome, COUNT(*) as total
FROM public.descritores d
JOIN public.acordao_descritores ad ON d.id = ad.descritor_id
GROUP BY d.id, d.nome
ORDER BY total DESC;

CREATE VIEW public.acordaos_recentes AS
SELECT
    a.id, a.tribunal, a.processo, a.data_sessao, a.relator,
    a.sumario, a.decisao_resumo, a.area_tematica, a.url_original,
    array_agg(d.nome ORDER BY ad.posicao) FILTER (WHERE d.nome IS NOT NULL) as descritores
FROM public.acordaos a
LEFT JOIN public.acordao_descritores ad ON a.id = ad.acordao_id
LEFT JOIN public.descritores d ON ad.descritor_id = d.id
GROUP BY a.id
ORDER BY a.data_sessao DESC;


-- =============================================================
-- AUTH — Utilizadores, Sessões, Password Resets
-- =============================================================

CREATE TABLE utilizadores (
    id                  SERIAL PRIMARY KEY,
    email               VARCHAR(255) UNIQUE NOT NULL,
    nome                VARCHAR(200) NOT NULL DEFAULT '',
    password_hash       VARCHAR(255) NOT NULL,
    plano               VARCHAR(20) NOT NULL DEFAULT 'free',
    plano_ativo_ate     DATE,
    stripe_customer_id  VARCHAR(100),
    is_admin            BOOLEAN NOT NULL DEFAULT FALSE,
    criado_em           TIMESTAMP DEFAULT NOW()
);

CREATE TABLE sessoes (
    id              SERIAL PRIMARY KEY,
    utilizador_id   INT NOT NULL UNIQUE REFERENCES utilizadores(id) ON DELETE CASCADE,
    token           VARCHAR(200) NOT NULL UNIQUE,
    expira_em       TIMESTAMP NOT NULL,
    criado_em       TIMESTAMP DEFAULT NOW()
);

CREATE TABLE password_resets (
    id              SERIAL PRIMARY KEY,
    utilizador_id   INT NOT NULL REFERENCES utilizadores(id) ON DELETE CASCADE,
    token           VARCHAR(200) NOT NULL UNIQUE,
    expira_em       TIMESTAMP NOT NULL,
    usado           BOOLEAN DEFAULT FALSE,
    criado_em       TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_sessoes_token ON sessoes(token);
CREATE INDEX idx_password_resets_token ON password_resets(token);

-- =============================================================
-- SCHEMA APP — Dados privados (Pro features)
-- =============================================================

CREATE SCHEMA IF NOT EXISTS app;

-- Pesquisas guardadas (Pro)
CREATE TABLE app.pesquisas_guardadas (
    id              SERIAL PRIMARY KEY,
    user_id         INT REFERENCES public.utilizadores(id) ON DELETE CASCADE,
    nome            VARCHAR(200) NOT NULL,
    query           TEXT NOT NULL,
    filtros         JSONB DEFAULT '{}',
    alerta_ativo    BOOLEAN DEFAULT FALSE,
    alerta_frequencia VARCHAR(20) DEFAULT 'diario',
    ultimo_alerta   TIMESTAMP,
    criado_em       TIMESTAMP DEFAULT NOW()
);

-- Anotações privadas em acórdãos (Pro)
CREATE TABLE app.anotacoes (
    id            SERIAL PRIMARY KEY,
    user_id       INT REFERENCES public.utilizadores(id) ON DELETE CASCADE,
    acordao_id    INT REFERENCES public.acordaos(id) ON DELETE CASCADE,
    texto         TEXT NOT NULL,
    cor           VARCHAR(20) DEFAULT 'amarelo',
    criado_em     TIMESTAMP DEFAULT NOW(),
    atualizado_em TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, acordao_id)
);

-- Coleções/pastas de acórdãos (Pro)
CREATE TABLE app.colecoes (
    id          SERIAL PRIMARY KEY,
    user_id     INT REFERENCES public.utilizadores(id) ON DELETE CASCADE,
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

-- Histórico de pesquisa (Pro)
CREATE TABLE app.historico_pesquisas (
    id               SERIAL PRIMARY KEY,
    user_id          INT REFERENCES public.utilizadores(id) ON DELETE CASCADE,
    query            TEXT NOT NULL,
    filtros          JSONB DEFAULT '{}',
    total_resultados INT,
    criado_em        TIMESTAMP DEFAULT NOW()
);

-- Registo de pagamentos
CREATE TABLE app.pagamentos (
    id                  SERIAL PRIMARY KEY,
    user_id             INT REFERENCES public.utilizadores(id),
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
CREATE INDEX idx_utilizadores_email ON utilizadores(email);
CREATE INDEX idx_utilizadores_stripe ON utilizadores(stripe_customer_id);
CREATE INDEX idx_pesquisas_user ON app.pesquisas_guardadas(user_id);
CREATE INDEX idx_pesquisas_alerta ON app.pesquisas_guardadas(alerta_ativo) WHERE alerta_ativo = TRUE;
CREATE INDEX idx_anotacoes_user ON app.anotacoes(user_id);
CREATE INDEX idx_anotacoes_acordao ON app.anotacoes(acordao_id);
CREATE INDEX idx_historico_user ON app.historico_pesquisas(user_id);
CREATE INDEX idx_pagamentos_user ON app.pagamentos(user_id);

-- =============================================================
-- Estado de indexação do Meilisearch (watermark incremental)
-- =============================================================

CREATE TABLE public.meili_index_state (
    index_name      VARCHAR(64) PRIMARY KEY,
    last_indexed_at TIMESTAMP NOT NULL DEFAULT '1970-01-01 00:00:00',
    docs_indexed    BIGINT NOT NULL DEFAULT 0,
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

INSERT INTO public.meili_index_state (index_name, last_indexed_at)
VALUES ('acordaos', '1970-01-01 00:00:00');

CREATE INDEX idx_acordaos_atualizado_em ON public.acordaos (atualizado_em);

-- =============================================================
-- Soft-delete para takedown (Story 11.7)
-- =============================================================

ALTER TABLE public.acordaos
    ADD COLUMN removed_at TIMESTAMP NULL,
    ADD COLUMN removed_reason TEXT NULL,
    ADD COLUMN texto_integral_unavailable BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX idx_acordaos_removed_at
    ON public.acordaos (removed_at)
    WHERE removed_at IS NOT NULL;

-- =============================================================
-- Cursor de paginação do crawler por tribunal (Story 11.1)
-- =============================================================

CREATE TABLE public.crawl_cursor (
    tribunal                       VARCHAR(10) PRIMARY KEY,
    last_start                     INT NOT NULL DEFAULT 1,
    last_run_started_at            TIMESTAMP,
    last_run_finished_at           TIMESTAMP,
    last_completed_full_pass_at    TIMESTAMP,
    updated_at                     TIMESTAMP NOT NULL DEFAULT NOW()
);

INSERT INTO public.crawl_cursor (tribunal, last_start) VALUES
    ('STJ', 1), ('STA', 1), ('TC', 1), ('TCON', 1),
    ('TRL', 1), ('TRP', 1), ('TRC', 1), ('TRG', 1), ('TRE', 1),
    ('TCAS', 1), ('TCAN', 1);
