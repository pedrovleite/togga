# Epics & Stories — Togga

> Backlog completo derivado do PRD v1.0 e Architecture v1.0.

**Data:** 2026-04-13
**Fase coberta:** MVP (Semanas 1-8)
**Nota:** Stories de Fase 2 e 3 estão listadas no final como backlog futuro (sem AC detalhados).

---

## Mapa de Epics

```
Epic 1: Infraestrutura e Setup           (Semana 1)     — 5 stories
Epic 2: Crawler e Ingestão de Dados      (Semana 1-2)   — 7 stories
Epic 3: Motor de Pesquisa                (Semana 3)     — 4 stories
Epic 4: API                              (Semana 3-4)   — 6 stories
Epic 5: Frontend — Pesquisa e Leitura    (Semana 5-6)   — 7 stories
Epic 6: Auth e Contas de Utilizador      (Semana 7)     — 5 stories
Epic 7: Pagamentos (Stripe)              (Semana 7-8)   — 4 stories
Epic 8: SEO, Analytics e Deploy          (Semana 8)     — 5 stories
Epic 9: Painel de Administração          (pós-MVP)      — 5 stories
Epic 10: Hardening & Conformidade        (pré-LAUNCH)   — 8 stories
```

### Grafo de Dependências (Epics)

```
Epic 1 (Infra)
  │
  ├──▶ Epic 2 (Crawler)
  │       │
  │       ├──▶ Epic 3 (Pesquisa)
  │       │       │
  │       │       └──▶ Epic 4 (API)
  │       │               │
  │       │               └──▶ Epic 5 (Frontend)
  │       │                       │
  │       │                       ├──▶ Epic 6 (Auth)
  │       │                       │       │
  │       │                       │       └──▶ Epic 7 (Stripe)
  │       │                       │
  │       │                       └──▶ Epic 8 (Deploy)
  │       │
  │       └──▶ Epic 4 (API — endpoints de dados)
  │
  └──▶ Epic 6 (Auth — schema app.users)
```

---

## Epic 1: Infraestrutura e Setup

> Montar o ambiente de desenvolvimento e as bases de dados.

---

### Story 1.1: Setup Docker Compose para desenvolvimento

**As a** developer, **I want** um Docker Compose que levante PostgreSQL, Meilisearch e Redis, **so that** posso desenvolver localmente sem instalar serviços manualmente.

**Acceptance Criteria:**
- [ ] Given o repositório clonado, when corro `docker compose up`, then PostgreSQL (porta 5432), Meilisearch (porta 7700) e Redis (porta 6379) ficam disponíveis
- [ ] Given os containers a correr, when conecto ao PostgreSQL, then a base de dados `togga` existe
- [ ] Given o ficheiro `.env.example`, when o copio para `.env`, then as variáveis de ambiente estão documentadas e o sistema funciona com os defaults

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** ADR-006, CON-06

---

### Story 1.2: Criar schema PostgreSQL (public + app)

**As a** developer, **I want** o schema completo da BD criado e versionado em `db/schema.sql`, **so that** a estrutura de dados está definida e reproduzível.

**Acceptance Criteria:**
- [ ] Given o ficheiro `db/schema.sql`, when executado contra PostgreSQL, then são criados os schemas `public` e `app` com todas as tabelas, índices e views
- [ ] Given o schema `public`, then contém: acordaos, descritores, acordao_descritores, legislacao_citada, citacoes, relatores, e os índices GIN/GiST/btree definidos na arquitectura
- [ ] Given o schema `app`, then contém: users, pesquisas_guardadas, anotacoes, colecoes, colecao_acordaos, historico_pesquisas, pagamentos
- [ ] Given a extensão pg_trgm, when o schema é criado, then `CREATE EXTENSION IF NOT EXISTS pg_trgm` é executado
- [ ] Given a coluna `search_vector`, then é `GENERATED ALWAYS AS` com pesos A (processo), B (sumário), C (texto_integral) usando dicionário `portuguese`

**Complexity:** M
**Dependencies:** 1.1
**Refs:** Architecture secção 4

---

### Story 1.3: Estrutura base do projeto crawler

**As a** developer, **I want** a estrutura de pastas do crawler com Scrapy configurado, **so that** posso começar a desenvolver spiders.

**Acceptance Criteria:**
- [ ] Given o diretório `crawler/`, then contém: `scrapy.cfg`, `requirements.txt`, `togga_crawler/` (com `settings.py`, `items.py`, `pipelines.py`), `parsers/`, `scripts/`, `fixtures/`, `tests/`
- [ ] Given `requirements.txt`, then inclui scrapy, beautifulsoup4, lxml, psycopg2-binary, unidecode, python-dateutil
- [ ] Given `togga_crawler/settings.py`, then DOWNLOAD_DELAY=1.0, CONCURRENT_REQUESTS=1, ROBOTSTXT_OBEY=True, USER_AGENT identificável com contacto
- [ ] Given o ambiente Python, when corro `pip install -r requirements.txt`, then todas as dependências instalam sem erros

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** Architecture secção 14

---

### Story 1.4: Estrutura base do projeto API

**As a** developer, **I want** a estrutura de pastas da API com FastAPI configurado, **so that** posso começar a desenvolver endpoints.

**Acceptance Criteria:**
- [ ] Given o diretório `api/`, then contém: `main.py`, `config.py`, `dependencies.py`, `routers/`, `services/`, `models/`, `db/`, `tests/`
- [ ] Given `requirements.txt`, then inclui fastapi, uvicorn, asyncpg, pydantic, meilisearch, redis, stripe, passlib[bcrypt], python-jose, resend
- [ ] Given o ficheiro `main.py`, when corro `uvicorn main:app --reload`, then o servidor arranca e `/docs` mostra a documentação OpenAPI
- [ ] Given `config.py`, then carrega variáveis de ambiente com defaults para desenvolvimento

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** Architecture secção 3.2

---

### Story 1.5: Estrutura base do projeto frontend

**As a** developer, **I want** o projeto Next.js criado com Tailwind configurado, **so that** posso começar a desenvolver as páginas.

**Acceptance Criteria:**
- [ ] Given o diretório `frontend/`, then é um projeto Next.js 14+ com App Router e TypeScript
- [ ] Given Tailwind CSS configurado, when abro `http://localhost:3000`, then vejo uma página placeholder
- [ ] Given `lib/api.ts`, then existe um cliente HTTP base configurado para comunicar com `http://localhost:8000`
- [ ] Given `lib/types.ts`, then contém os tipos TypeScript para Acordao, SearchResult, Tribunal, User

**Complexity:** S
**Dependencies:** Nenhuma
**Refs:** ADR-005, Architecture secção 3.1

---

## Epic 2: Crawler e Ingestão de Dados

> Extrair acórdãos da DGSI e armazenar em PostgreSQL.

---

### Story 2.1: Parser de acórdãos (HTML → dict)

**As a** crawler, **I want** um parser que extraia todos os campos de uma página de acórdão da DGSI, **so that** os dados ficam estruturados e normalizados.

**Acceptance Criteria:**
- [ ] Given uma página HTML de acórdão da DGSI, when o parser é executado, then retorna um dict com todos os campos: tribunal, processo, data_sessao, relator, descritores, sumario, texto_integral, votacao, meio_processual, decisao_resumo, area_tematica, seccao, n_convencional, n_documento, legislacao_nacional, jurisprudencia_nacional, url_original
- [ ] Given texto em ISO-8859-1, when parseado, then é convertido para UTF-8 corretamente (acentos, cedilhas: ação, não, código)
- [ ] Given uma data no formato MM/DD/YYYY, when parseada, then é convertida para YYYY-MM-DD
- [ ] Given descritores separados por newlines dentro de uma célula, when parseados, then retornam como lista de strings limpas
- [ ] Given um acórdão, when parseado, then é gerado hash SHA-256 do sumário + texto_integral
- [ ] Given o label "Sumário " (com espaço antes de ":"), when parseado, then o campo sumario é extraído corretamente
- [ ] Given tabelas aninhadas dentro de células (ex: Processo), when parseadas, then o valor é extraído corretamente

**Complexity:** L
**Dependencies:** 1.3
**Refs:** FR-01 a FR-05, Architecture secção 6

---

### Story 2.2: Testes do parser com HTML fixtures reais

**As a** developer, **I want** testes automatizados contra HTML real de cada tribunal, **so that** deteções de regressão são automáticas quando a DGSI mudar.

**Acceptance Criteria:**
- [ ] Given o diretório `crawler/fixtures/stj/`, then contém pelo menos 3 ficheiros HTML reais: um acórdão simples, um complexo (muitos descritores, texto longo), e um edge case (sem texto integral, campos em falta)
- [ ] Given cada fixture, when o parser é executado, then os campos extraídos correspondem aos valores esperados (assertions)
- [ ] Given o comando `pytest crawler/tests/test_parser.py`, then todos os testes passam
- [ ] Given um HTML com encoding ISO-8859-1, when testado, then caracteres portugueses estão corretos no output

**Complexity:** M
**Dependencies:** 2.1
**Refs:** FR-12, Party Mode ação 2

---

### Story 2.3: Spider STJ (primeiro tribunal)

**As a** crawler, **I want** um spider que percorra todas as páginas do STJ na DGSI e extraia todos os acórdãos, **so that** temos o primeiro dataset real.

**Acceptance Criteria:**
- [ ] Given o spider `stj_spider.py`, when corro `scrapy crawl stj`, then o spider começa pela página de índice do STJ
- [ ] Given a página de índice, when parseada, then são extraídos os links para acórdãos individuais
- [ ] Given paginação, when há link "Seguinte", then o spider segue para a próxima página
- [ ] Given cada acórdão, when visitado, then é parseado pelo `acordao_parser` e produzido um item
- [ ] Given o rate limiting, then há no mínimo 1 segundo entre requests
- [ ] Given um teste com `scrapy crawl stj -a limit=10`, then apenas 10 acórdãos são processados (modo teste)

**Complexity:** M
**Dependencies:** 2.1, 2.2
**Refs:** CON-07, FR-01

---

### Story 2.4: Pipeline PostgreSQL (upsert)

**As a** crawler, **I want** uma pipeline Scrapy que armazene acórdãos em PostgreSQL com lógica de upsert, **so that** dados novos são inseridos e alterados são atualizados sem duplicados.

**Acceptance Criteria:**
- [ ] Given um acórdão novo (tribunal + processo não existe na BD), when processado pela pipeline, then é feito INSERT
- [ ] Given um acórdão existente com hash diferente, when processado, then é feito UPDATE do sumário, texto_integral, hash_conteudo e atualizado_em
- [ ] Given um acórdão existente com hash igual, when processado, then é feito SKIP (sem write)
- [ ] Given descritores no acórdão, when processados, then são inseridos na tabela `descritores` (com normalização) e relacionados via `acordao_descritores`
- [ ] Given a pipeline, when um batch de 100 acórdãos é processado, then não há erros de concorrência ou deadlocks
- [ ] Given a pipeline, then faz COMMIT periódico (não acumula tudo em memória)

**Complexity:** M
**Dependencies:** 1.2, 2.1
**Refs:** FR-06, Architecture secção 6

---

### Story 2.5: Scrape inicial — dataset de desenvolvimento (1.000 acórdãos STJ)

**As a** developer, **I want** um dataset de 1.000 acórdãos reais do STJ na BD, **so that** posso desenvolver pesquisa e frontend com dados reais.

**Acceptance Criteria:**
- [ ] Given o spider STJ com `limit=1000`, when executado, then ~1.000 acórdãos ficam armazenados em PostgreSQL
- [ ] Given os acórdãos armazenados, when faço `SELECT COUNT(*) FROM public.acordaos`, then retorna ~1.000
- [ ] Given os acórdãos, then têm encoding UTF-8 correto (spot check manual de 10 acórdãos)
- [ ] Given os descritores, when faço `SELECT COUNT(*) FROM public.descritores`, then retorna > 100 descritores únicos

**Complexity:** S
**Dependencies:** 2.3, 2.4
**Refs:** CON-07

---

### Story 2.6: Generalizar spiders para todos os tribunais

**As a** crawler, **I want** spiders para todas as 15 bases DGSI, **so that** posso extrair a totalidade dos ~404.000 acórdãos.

**Acceptance Criteria:**
- [ ] Given `base_spider.py`, then contém a lógica comum (start_requests, parse_index, parse_acordao, paginação)
- [ ] Given spiders específicos (sta, relacoes, tca, outros), then herdam de `base_spider.py` e só definem: name, tribunal, base_url, view_id
- [ ] Given variações no HTML entre tribunais, then o parser trata corretamente as diferenças (labels com/sem espaço, campos em falta)
- [ ] Given `crawler/fixtures/{tribunal}/`, then cada tribunal tem pelo menos 1 fixture HTML com teste
- [ ] Given o script `crawl_all.py`, when executado, then corre os spiders sequencialmente para todos os tribunais
- [ ] Given o scraping completo, then são extraídos ~400.000+ acórdãos ao longo de ~5-7 dias

**Complexity:** L
**Dependencies:** 2.3, 2.2
**Refs:** FR-01, Apêndice A do PRD

---

### Story 2.7: Job diário de atualização

**As a** sistema, **I want** um script que verifique novos acórdãos diariamente, **so that** a BD está sempre atualizada.

**Acceptance Criteria:**
- [ ] Given o script `daily_update.py`, when executado, then verifica a primeira página de índice de cada tribunal
- [ ] Given URLs novos (não existem na BD por url_original), when encontrados, then são scraped, parseados e inseridos
- [ ] Given URLs já existentes, then são ignorados
- [ ] Given o script, then completa em < 5 minutos para ~40 novos acórdãos
- [ ] Given a execução, then produz log com: tribunal, novos encontrados, inseridos, erros
- [ ] Given a integração com Meilisearch (story 3.2), then novos acórdãos são automaticamente indexados

**Complexity:** M
**Dependencies:** 2.6, 3.2
**Refs:** FR-08, Architecture secção 6.4

---

## Epic 3: Motor de Pesquisa

> Configurar e popular Meilisearch para pesquisa full-text.

---

### Story 3.1: Configuração do índice Meilisearch

**As a** developer, **I want** o Meilisearch configurado com os atributos corretos para pesquisa de acórdãos, **so that** a pesquisa é rápida, relevante e filtrada.

**Acceptance Criteria:**
- [ ] Given o índice "acordaos" no Meilisearch, then searchable attributes estão configurados por prioridade: processo, descritores, sumario, relator, texto_integral
- [ ] Given filterable attributes, then incluem: tribunal, data_sessao, relator, area_tematica, descritores, meio_processual, decisao_resumo
- [ ] Given sortable attributes, then incluem: data_sessao
- [ ] Given sinónimos, then estão configurados: stj↔supremo tribunal justiça, cc↔código civil, cpc↔código processo civil, cpp↔código processo penal, art↔artigo (mín. 10 sinónimos)
- [ ] Given typo tolerance, then 1 typo a partir de 4 chars, 2 typos a partir de 8 chars

**Complexity:** S
**Dependencies:** 1.1
**Refs:** Architecture secção 7.3

---

### Story 3.2: Script de indexação PostgreSQL → Meilisearch

**As a** developer, **I want** um script que indexe todos os acórdãos do PostgreSQL no Meilisearch, **so that** os dados ficam pesquisáveis.

**Acceptance Criteria:**
- [ ] Given o script `index_meilisearch.py`, when executado, then todos os acórdãos de PostgreSQL são indexados no Meilisearch
- [ ] Given cada documento indexado, then contém: id, tribunal, processo, data_sessao, relator, sumario, texto_integral (truncado a 5.000 chars), descritores (como array), decisao_resumo, area_tematica, meio_processual, votacao, url_original
- [ ] Given 1.000 acórdãos, when indexados, then a indexação completa em < 30 segundos
- [ ] Given o script, then processa em batches de 1.000 documentos (não carrega tudo em memória)
- [ ] Given acórdãos sem texto_integral, then o campo é null (não impede indexação)

**Complexity:** M
**Dependencies:** 1.1, 3.1, 2.5
**Refs:** Architecture secção 7, ADR-001

---

### Story 3.3: Pesquisa full-text via Meilisearch

**As a** API, **I want** executar pesquisas no Meilisearch com filtros e highlights, **so that** os utilizadores obtêm resultados relevantes rapidamente.

**Acceptance Criteria:**
- [ ] Given uma query "responsabilidade civil", when pesquisada, then retorna resultados ordenados por relevância com highlight no sumário
- [ ] Given filtros tribunal=["STJ","TRL"] e data_de="2024-01-01", when aplicados, then os resultados respeitam todos os filtros combinados
- [ ] Given a pesquisa, then retorna facets (contagens por tribunal e area_tematica)
- [ ] Given qualquer query, then a resposta demora < 200ms (p95)
- [ ] Given uma query com typo "responsabilidde", then retorna os mesmos resultados que "responsabilidade"
- [ ] Given sort=data_sessao:desc, then resultados vêm ordenados por data (mais recente primeiro)

**Complexity:** M
**Dependencies:** 3.2
**Refs:** FR-20 a FR-25, NFR-01

---

### Story 3.4: Pesquisa por número de processo (PostgreSQL)

**As a** utilizador, **I want** pesquisar por número de processo exato ou parcial, **so that** encontro um acórdão específico rapidamente.

**Acceptance Criteria:**
- [ ] Given a query "253/21.0T9FND", when detetada como número de processo (regex), then pesquisa em PostgreSQL via pg_trgm (não Meilisearch)
- [ ] Given um match exato (1 resultado), then redireciona diretamente para o acórdão
- [ ] Given um match parcial (vários resultados), then mostra lista de resultados com o processo destacado
- [ ] Given a pesquisa, then funciona com ou sem pontuação (ex: "253/21" e "25321" retornam o mesmo)

**Complexity:** S
**Dependencies:** 1.2
**Refs:** FR-28, Architecture secção 7.2

---

## Epic 4: API

> Endpoints REST para servir dados ao frontend.

---

### Story 4.1: Endpoint de pesquisa (GET /search)

**As a** frontend, **I want** um endpoint de pesquisa que aceite query, filtros, paginação e sort, **so that** posso mostrar resultados ao utilizador.

**Acceptance Criteria:**
- [ ] Given GET `/search?q=dano moral&tribunal=STJ&page=1&per_page=20`, then retorna JSON com: total, page, per_page, query, facets, results[]
- [ ] Given cada result, then contém: id, tribunal, processo, data_sessao, relator, area_tematica, decisao_resumo, descritores[], sumario_highlight, texto_highlight, url_original
- [ ] Given filtros opcionais: tribunal (multi), area, relator, data_de, data_ate, meio_processual, then todos são combináveis
- [ ] Given sort=relevance (default) ou sort=date, then a ordenação está correta
- [ ] Given uma query que parece número de processo, then faz fallback para pesquisa PostgreSQL (story 3.4)
- [ ] Given parâmetros inválidos, then retorna 400 com mensagem descritiva

**Complexity:** M
**Dependencies:** 3.3, 3.4
**Refs:** FR-20 a FR-29, Architecture secção 5.1

---

### Story 4.2: Endpoint de acórdão (GET /acordaos/{id})

**As a** frontend, **I want** obter um acórdão completo por ID, **so that** posso mostrar a página de leitura.

**Acceptance Criteria:**
- [ ] Given GET `/acordaos/12345`, then retorna JSON com todos os campos incluindo texto_integral completo (não truncado)
- [ ] Given o response, then inclui: tribunal, tribunal_nome, processo, data_sessao, relator, votacao, meio_processual, decisao_resumo, area_tematica, seccao, sumario, texto_integral, tem_texto_integral, descritores[], legislacao_citada[], url_original
- [ ] Given `tem_texto_integral=false`, then texto_integral é null e o campo está a false
- [ ] Given um ID inexistente, then retorna 404
- [ ] Given o endpoint, then a query PostgreSQL usa JOIN para descritores e legislação citada

**Complexity:** S
**Dependencies:** 1.2
**Refs:** FR-40, FR-44, FR-45, FR-13

---

### Story 4.3: Endpoints de navegação (tribunais, descritores, relatores, stats)

**As a** frontend, **I want** endpoints para listar tribunais, descritores, relatores e estatísticas, **so that** posso popular filtros e páginas de navegação.

**Acceptance Criteria:**
- [ ] Given GET `/tribunais`, then retorna lista de tribunais com código, nome completo e total de acórdãos
- [ ] Given GET `/tribunais/STJ`, then retorna detalhes do STJ com stats (total, primeiro acórdão, último, top relatores)
- [ ] Given GET `/descritores?q=resp&limit=10`, then retorna autocomplete de descritores que começam por "resp", ordenados por frequência
- [ ] Given GET `/relatores?tribunal=STJ&q=lopes`, then retorna relatores do STJ que contêm "lopes"
- [ ] Given GET `/stats`, then retorna: total_acordaos, total_tribunais, total_descritores, ultimo_acordao, por_tribunal[]

**Complexity:** M
**Dependencies:** 1.2, 2.5
**Refs:** FR-61 a FR-65, Architecture secção 5.1

---

### Story 4.4: Middleware CORS e configuração de produção

**As a** developer, **I want** CORS configurado e settings diferenciados entre dev e produção, **so that** o frontend consegue comunicar com a API de forma segura.

**Acceptance Criteria:**
- [ ] Given ambiente de desenvolvimento, then CORS permite `http://localhost:3000`
- [ ] Given ambiente de produção, then CORS permite apenas o domínio do Togga
- [ ] Given `config.py`, then carrega settings de variáveis de ambiente com defaults sensatos para dev
- [ ] Given headers de segurança, then a API retorna: X-Content-Type-Options, X-Frame-Options, Strict-Transport-Security

**Complexity:** S
**Dependencies:** 1.4
**Refs:** NFR-33, Architecture secção 11

---

### Story 4.5: Connection pooling (asyncpg + Redis)

**As a** API, **I want** connection pooling para PostgreSQL e Redis, **so that** as conexões são geridas eficientemente.

**Acceptance Criteria:**
- [ ] Given `db/connection.py`, then cria um pool asyncpg no startup da app (min=2, max=20)
- [ ] Given `db/redis.py`, then cria um cliente Redis no startup
- [ ] Given o shutdown da app, then pools são fechados gracefully
- [ ] Given `dependencies.py`, then exporta dependências injetáveis: `get_db()`, `get_redis()`, `get_meili()`

**Complexity:** S
**Dependencies:** 1.4
**Refs:** Architecture secção 12

---

### Story 4.6: Documentação OpenAPI

**As a** developer, **I want** a API auto-documentada em `/docs`, **so that** posso testar endpoints e partilhar especificação.

**Acceptance Criteria:**
- [ ] Given FastAPI com Pydantic models, when acedo a `/docs`, then vejo todos os endpoints documentados com schemas de request/response
- [ ] Given cada endpoint, then tem description, parâmetros documentados e exemplos
- [ ] Given o endpoint `/openapi.json`, then retorna a especificação OpenAPI 3.0 completa

**Complexity:** S
**Dependencies:** 4.1, 4.2, 4.3
**Refs:** FR-90

---

## Epic 5: Frontend — Pesquisa e Leitura

> Interface de utilizador para pesquisar e ler acórdãos.

---

### Story 5.1: Homepage com barra de pesquisa

**As a** utilizador, **I want** uma homepage com pesquisa central proeminente, **so that** posso começar a pesquisar imediatamente.

**Acceptance Criteria:**
- [ ] Given a homepage, then mostra uma barra de pesquisa centrada e proeminente (estilo Google)
- [ ] Given a homepage, then mostra stats resumidas: total de acórdãos, tribunais disponíveis
- [ ] Given a homepage, then mostra links rápidos para tribunais e descritores populares
- [ ] Given a homepage em mobile (320px+), then a barra de pesquisa ocupa a largura total e é facilmente utilizável com o polegar
- [ ] Given o LCP da homepage, then é < 500ms

**Complexity:** M
**Dependencies:** 1.5, 4.3
**Refs:** FR-60, NFR-03, NFR-40

---

### Story 5.2: Página de resultados de pesquisa

**As a** utilizador, **I want** ver resultados de pesquisa com highlights e filtros, **so that** encontro rapidamente o acórdão que procuro.

**Acceptance Criteria:**
- [ ] Given uma pesquisa, then mostra lista de resultados com: tribunal (badge), processo, data, relator, sumário com highlight dos termos, descritores como tags
- [ ] Given filtros laterais, then posso filtrar por: tribunal (checkboxes com contagem), data (range picker), área temática, relator
- [ ] Given os filtros, then são refletidos na URL (query params) para que a pesquisa seja partilhável
- [ ] Given resultados paginados, then vejo paginação no fundo com total de resultados
- [ ] Given um utilizador anónimo (sem conta), then o sumário é truncado a 2 linhas com CTA "Registe-se para ver mais"
- [ ] Given mobile, then os filtros colapsam num painel deslizante (drawer)
- [ ] Given cada resultado, then tem link para o url_original da DGSI visível

**Complexity:** L
**Dependencies:** 1.5, 4.1
**Refs:** FR-20 to FR-29, FR-74, FR-44

---

### Story 5.3: Página de leitura de acórdão

**As a** utilizador, **I want** ler um acórdão de forma legível e bem formatada, **so that** consigo compreender o conteúdo sem esforço.

**Acceptance Criteria:**
- [ ] Given a página de acórdão, then mostra metadados estruturados no topo: tribunal, processo, data, relator, votação, área, decisão, secção
- [ ] Given o link para a DGSI (url_original), then está proeminente no topo, junto aos metadados, com texto "Ver original na DGSI" (mecanismo de confiança — CON-14)
- [ ] Given descritores, then são mostrados como badges clicáveis que redirecionam para pesquisa filtrada
- [ ] Given o texto do acórdão, then usa tipografia legível: font-size 18px+, line-height 1.6+, max-width ~700px, font serif ou sans-serif otimizada para leitura longa
- [ ] Given que vim de uma pesquisa, then os termos pesquisados estão destacados (`<mark>`) no texto
- [ ] Given um acórdão sem texto integral, then mostra o sumário com aviso "Texto integral não disponível nesta base — consultar o original na DGSI" e link proeminente
- [ ] Given o carregamento da página, then é < 1s mesmo para acórdãos longos (50.000+ chars)
- [ ] Given mobile, then o texto é legível sem zoom horizontal

**Complexity:** L
**Dependencies:** 1.5, 4.2
**Refs:** FR-40 to FR-46, FR-13, FR-44, CON-14, NFR-02, NFR-44

---

### Story 5.4: Componente de descritores (badges clicáveis)

**As a** utilizador, **I want** clicar num descritor para ver todos os acórdãos com esse descritor, **so that** posso explorar jurisprudência por tema.

**Acceptance Criteria:**
- [ ] Given um descritor (ex: "RESPONSABILIDADE CIVIL"), when clicado, then redireciona para `/search?q=&descritores=RESPONSABILIDADE+CIVIL`
- [ ] Given a pesquisa filtrada por descritor, then os resultados mostram apenas acórdãos com esse descritor
- [ ] Given o componente DescritorBadge, then é reutilizável em resultados de pesquisa e página de acórdão

**Complexity:** S
**Dependencies:** 5.2, 5.3
**Refs:** FR-43

---

### Story 5.5: Página de tribunal

**As a** utilizador, **I want** navegar por tribunal para explorar acórdãos de um tribunal específico, **so that** posso focar a minha pesquisa.

**Acceptance Criteria:**
- [ ] Given a lista de tribunais (`/tribunais`), then mostra cards com: nome, código, total de acórdãos, range de datas
- [ ] Given a página de tribunal (`/tribunal/STJ`), then mostra: stats do tribunal, últimos acórdãos, filtros de pesquisa dentro do tribunal, top relatores, top descritores
- [ ] Given a página de tribunal, then tem uma barra de pesquisa pré-filtrada para esse tribunal

**Complexity:** M
**Dependencies:** 1.5, 4.3
**Refs:** FR-61, FR-62

---

### Story 5.6: Paginação

**As a** utilizador, **I want** paginar resultados de pesquisa, **so that** posso navegar por todos os resultados.

**Acceptance Criteria:**
- [ ] Given resultados com mais de 20 itens, then mostra paginação no fundo: anterior, páginas numéricas, seguinte
- [ ] Given a paginação, then a URL reflete a página atual (`?page=3`)
- [ ] Given navegação para outra página, then scroll to top
- [ ] Given a primeira página, then o botão "anterior" está desativado
- [ ] Given a última página, then o botão "seguinte" está desativado

**Complexity:** S
**Dependencies:** 5.2
**Refs:** FR-29

---

### Story 5.7: Layout global e navegação

**As a** utilizador, **I want** um layout consistente com navegação clara, **so that** sei sempre onde estou e como voltar.

**Acceptance Criteria:**
- [ ] Given qualquer página, then tem header com: logo Togga, barra de pesquisa (colapsada), links para Tribunais e Stats, botão Login/Perfil
- [ ] Given qualquer página, then tem footer com: link para política de privacidade, contacto, "Dados de dgsi.pt"
- [ ] Given mobile, then o header colapsa num hamburger menu
- [ ] Given o layout, then usa Tailwind com design system consistente (cores, spacing, tipografia)

**Complexity:** M
**Dependencies:** 1.5
**Refs:** NFR-40, NFR-43

---

## Epic 6: Auth e Contas de Utilizador

> Registo, login, sessões e rate limiting.

---

### Story 6.1: Registo de utilizador

**As a** visitante, **I want** criar uma conta com email e password, **so that** acedo a funcionalidades personalizadas.

**Acceptance Criteria:**
- [ ] Given POST `/auth/register` com email, password e nome, then é criado um utilizador no schema `app.users`
- [ ] Given password, then é armazenada como hash bcrypt (cost factor 12)
- [ ] Given password com < 8 caracteres, then retorna 400 com mensagem clara
- [ ] Given email já registado, then retorna 409 "Email já registado"
- [ ] Given registo com sucesso, then retorna session token (login automático)
- [ ] Given o frontend, then a página de registo pede: email, password, nome (opcional)

**Complexity:** M
**Dependencies:** 1.2, 4.5
**Refs:** FR-70, NFR-30

---

### Story 6.2: Login com sessão única

**As a** utilizador, **I want** fazer login e manter sessão, **so that** não tenho de autenticar em cada visita.

**Acceptance Criteria:**
- [ ] Given POST `/auth/login` com email e password corretos, then retorna session token
- [ ] Given login, then o session_token é guardado em `app.users` (sobrescrevendo qualquer token anterior — sessão única)
- [ ] Given o token, then é enviado como cookie httpOnly + secure + SameSite=Lax
- [ ] Given sessão ativa, then expira após 30 dias sem atividade
- [ ] Given login noutro dispositivo, then a sessão anterior é invalidada (o token anterior deixa de funcionar)
- [ ] Given credenciais incorretas, then retorna 401 sem revelar se o email existe

**Complexity:** M
**Dependencies:** 6.1
**Refs:** FR-71, CON-12, ADR-002

---

### Story 6.3: Recuperação de password

**As a** utilizador, **I want** recuperar a password por email, **so that** não perco acesso à minha conta.

**Acceptance Criteria:**
- [ ] Given POST `/auth/forgot-password` com email, then envia email com link de reset (Resend)
- [ ] Given o link de reset, then contém token único com expiração de 1 hora
- [ ] Given POST `/auth/reset-password` com token válido e nova password, then a password é atualizada
- [ ] Given token expirado ou inválido, then retorna 400
- [ ] Given email não registado, then retorna 200 (não revelar existência de contas)

**Complexity:** M
**Dependencies:** 6.1
**Refs:** FR-72

---

### Story 6.4: Rate limiting (10 pesquisas/dia para free)

**As a** sistema, **I want** limitar pesquisas de utilizadores free a 10/dia, **so that** incentivo o upgrade para Pro.

**Acceptance Criteria:**
- [ ] Given um utilizador free, when faz uma pesquisa, then Redis INCR incrementa o contador `rate:{user_id}:{date}`
- [ ] Given contador < 10, then a pesquisa é executada normalmente
- [ ] Given contador >= 10, then retorna 429 com: mensagem, pesquisas restantes (0), upgrade_url, reset_at (meia-noite)
- [ ] Given meia-noite (novo dia), then o contador expira automaticamente (TTL Redis)
- [ ] Given um utilizador Pro com plano ativo, then sem limite de pesquisas
- [ ] Given o frontend, then mostra contador de pesquisas restantes para utilizadores free

**Complexity:** M
**Dependencies:** 4.5, 6.2
**Refs:** FR-73, FR-75, CON-13, ADR-006

---

### Story 6.5: Páginas de auth no frontend

**As a** utilizador, **I want** páginas de login, registo e recuperação de password, **so that** posso gerir a minha conta.

**Acceptance Criteria:**
- [ ] Given `/auth/login`, then mostra form de email + password, link para registo e "Esqueci password"
- [ ] Given `/auth/register`, then mostra form de email + password + nome (opcional), checkbox de termos
- [ ] Given `/auth/forgot`, then mostra form de email com mensagem de confirmação após submit
- [ ] Given login/registo com sucesso, then redireciona para a página anterior (ou homepage)
- [ ] Given erro, then mostra mensagem clara inline (não alert)

**Complexity:** M
**Dependencies:** 5.7, 6.1, 6.2, 6.3
**Refs:** FR-70, FR-71, FR-72

---

## Epic 7: Pagamentos (Stripe)

> Subscrição Pro via Stripe Checkout.

---

### Story 7.1: Configuração Stripe (produtos e preços)

**As a** developer, **I want** os produtos e preços configurados no Stripe, **so that** posso criar checkouts.

**Acceptance Criteria:**
- [ ] Given o Stripe Dashboard (test mode), then existe um produto "Togga Pro" com dois preços: mensal (€2.00) e anual (€20.00)
- [ ] Given o script `scripts/setup_stripe.py`, when executado, then cria produto e preços no Stripe e mostra os IDs
- [ ] Given os price IDs, then estão configurados no `.env` (STRIPE_PRICE_MENSAL, STRIPE_PRICE_ANUAL)

**Complexity:** S
**Dependencies:** Nenhuma (configuração no Stripe Dashboard)
**Refs:** FR-80

---

### Story 7.2: Checkout e ativação de plano Pro

**As a** utilizador, **I want** subscrever o plano Pro via Stripe Checkout, **so that** tenho acesso a funcionalidades premium.

**Acceptance Criteria:**
- [ ] Given POST `/payments/checkout` com ciclo="mensal" ou "anual", then cria Stripe Checkout Session e retorna checkout_url
- [ ] Given o checkout, then cria/reutiliza Stripe Customer associado ao user
- [ ] Given pagamento com sucesso, then Stripe redireciona para success_url
- [ ] Given webhook `checkout.session.completed`, then UPDATE app.users SET plano='pro', stripe_sub_id, plano_ativo_ate
- [ ] Given webhook `invoice.paid`, then renova plano_ativo_ate
- [ ] Given webhook assinatura com signature inválida, then retorna 400 (reject)

**Complexity:** L
**Dependencies:** 6.2, 7.1
**Refs:** FR-80, FR-81, Architecture secção 9

---

### Story 7.3: Cancelamento e downgrade

**As a** utilizador Pro, **I want** cancelar a minha subscrição, **so that** não sou cobrado no próximo período.

**Acceptance Criteria:**
- [ ] Given POST `/payments/cancel`, then modifica a subscrição Stripe para `cancel_at_period_end=True`
- [ ] Given cancelamento, then acesso Pro mantém-se até ao fim do período pago
- [ ] Given webhook `customer.subscription.deleted`, then UPDATE app.users SET plano='free', stripe_sub_id=NULL
- [ ] Given webhook `invoice.payment_failed` com attempt_count >= 3, then downgrade para free
- [ ] Given o frontend, then mostra botão "Cancelar subscrição" na página de perfil com confirmação

**Complexity:** M
**Dependencies:** 7.2
**Refs:** FR-82

---

### Story 7.4: Página de upgrade Pro no frontend

**As a** utilizador free, **I want** uma página que explique o plano Pro e me permita subscrever, **so that** entendo o valor e posso pagar.

**Acceptance Criteria:**
- [ ] Given `/pro`, then mostra: comparação Free vs Pro (tabela), preço (€2/mês ou €20/ano), benefícios destacados, botões de checkout
- [ ] Given clique em "Subscrever mensal" ou "Subscrever anual", then redireciona para Stripe Checkout
- [ ] Given utilizador já Pro, then mostra estado da subscrição, data de renovação, botão cancelar
- [ ] Given o CTA de upgrade (mostrado no rate limit e resultados truncados), then linka para esta página
- [ ] Given a página, then é persuasiva mas honesta — sem dark patterns

**Complexity:** M
**Dependencies:** 5.7, 7.2
**Refs:** FR-75, FR-80

---

## Epic 8: SEO, Analytics e Deploy

> Preparar para produção e lançamento.

---

### Story 8.1: SEO (meta tags, sitemap, Schema.org)

**As a** motor de pesquisa, **I want** cada página otimizada para indexação, **so that** os acórdãos aparecem nos resultados do Google.

**Acceptance Criteria:**
- [ ] Given cada página de acórdão, then tem SSR (Server-Side Rendering) com conteúdo no HTML inicial
- [ ] Given meta tags, then cada página tem: title (ex: "253/21.0T9FND — STJ | Togga"), description (sumário truncado a 160 chars), canonical URL
- [ ] Given Open Graph, then cada acórdão tem: og:title, og:description, og:url, og:type=article
- [ ] Given Schema.org, then páginas de acórdão incluem JSON-LD com type=LegalCase (ou CreativeWork)
- [ ] Given `/sitemap.xml`, then é gerado automaticamente com URLs de todos os acórdãos
- [ ] Given `/robots.txt`, then permite indexação de páginas públicas

**Complexity:** M
**Dependencies:** 5.3
**Refs:** NFR-50 to NFR-54

---

### Story 8.2: Analytics básico

**As a** product owner, **I want** tracking de métricas de utilização, **so that** posso medir o sucesso do produto.

**Acceptance Criteria:**
- [ ] Given cada pesquisa, then é registada em `app.historico_pesquisas` (se user autenticado) ou contada em Redis (anónimo)
- [ ] Given o endpoint GET `/stats`, then inclui: pesquisas hoje, acórdãos vistos hoje (adicional ao stats de acórdãos)
- [ ] Given o frontend, then integra Plausible ou Umami (self-hosted, privacy-friendly) para page views e referrers
- [ ] Given a dashboard, then mostra: pesquisas/dia, registos/dia, conversões/dia

**Complexity:** M
**Dependencies:** 4.1, 6.2
**Refs:** NFR-62

---

### Story 8.3: Docker Compose de produção

**As a** developer, **I want** um Docker Compose otimizado para produção, **so that** posso fazer deploy num VPS.

**Acceptance Criteria:**
- [ ] Given `docker-compose.prod.yml`, then todos os serviços têm: restart=unless-stopped, health checks, resource limits
- [ ] Given nginx, then faz reverse proxy para frontend (3000) e API (8000), com SSL termination
- [ ] Given a API, then corre com gunicorn + uvicorn workers (workers = 2*CPU + 1)
- [ ] Given o frontend, then corre com `next start` em modo produção
- [ ] Given `.env.production`, then todas as variáveis sensíveis estão documentadas no `.env.example`

**Complexity:** M
**Dependencies:** Todos os epics anteriores
**Refs:** Architecture secção 10

---

### Story 8.4: Deploy e configuração do servidor

**As a** developer, **I want** o Togga a correr em produção num VPS Hetzner, **so that** os utilizadores podem aceder.

**Acceptance Criteria:**
- [ ] Given um VPS Hetzner CX32, then o sistema corre com todos os serviços (PostgreSQL, Meilisearch, Redis, API, frontend, nginx)
- [ ] Given Cloudflare, then DNS aponta para o VPS, SSL está em modo Full (Strict), DDoS protection ativo
- [ ] Given crontab, then os jobs diários estão configurados: daily_update (06:00), backups (03:00), limpeza (04:00)
- [ ] Given HTTPS, then todo o tráfego HTTP redireciona para HTTPS
- [ ] Given o domínio, then `togga.pt` (ou alternativa) resolve e mostra o site

**Complexity:** L
**Dependencies:** 8.3
**Refs:** Architecture secção 10, CON-30, CON-31

---

### Story 8.5: Monitoring e alertas

**As a** developer, **I want** monitoring e alertas configurados, **so that** sei quando algo falha.

**Acceptance Criteria:**
- [ ] Given UptimeRobot, then monitoriza GET `/stats` (health check) a cada 5 minutos com alerta por email
- [ ] Given Sentry, then está integrado na API (FastAPI middleware) e no frontend (Next.js error boundary)
- [ ] Given o crawler, then se 0 novos acórdãos em 48h, envia alerta por email
- [ ] Given disco > 80%, then alerta (script cron)
- [ ] Given a API, then logs são em JSON estruturado para stdout

**Complexity:** M
**Dependencies:** 8.4
**Refs:** NFR-60 to NFR-63

---

## Epic 9: Painel de Administração

> Interface web para gestão de utilizadores, planos e operações administrativas. Substitui SSH/SQL para tarefas correntes.

**Motivação:** Em produção, oferecer Pro grátis a alguém, criar contas de teste ou debugar problemas de utilizadores não deve exigir SSH ao VPS. Painel admin dá visibilidade (totais, métricas) e ações comuns sem terminal.

---

### Story 9.1: Schema — flag `is_admin`

**As a** sistema, **I want** distinguir admins de utilizadores normais, **so that** posso proteger endpoints e UI sensíveis.

**Acceptance Criteria:**
- [x] Coluna `is_admin BOOLEAN NOT NULL DEFAULT FALSE` em `utilizadores`
- [x] Migração idempotente em `db/migrations/001_admin_panel.sql`
- [x] Bootstrap do primeiro admin via `UPDATE` SQL direto (`togga.law@gmail.com`)
- [x] `UserResponse` model expõe `is_admin`
- [x] `get_current_user` carrega `is_admin` no SELECT

**Complexity:** S

---

### Story 9.2: Backend — `require_admin` + endpoints

**As an** admin, **I want** endpoints protegidos para listar e modificar utilizadores, **so that** o frontend admin tem o que precisa.

**Acceptance Criteria:**
- [x] `require_admin` em `dependencies.py` (401 se não auth, 403 se `is_admin=False`)
- [x] `GET /admin/users` — lista paginada com search por email/nome
- [x] `GET /admin/users/{id}` — detalhe
- [x] `PATCH /admin/users/{id}` — atualiza `plano`, `plano_ativo_ate`, `nome`, `is_admin`
- [x] `POST /admin/users` — cria utilizador
- [x] `DELETE /admin/users/{id}` — apaga (bloqueia auto-delete)
- [x] `GET /admin/stats` — KPIs (total users, Pro ativos, novos 7d, MRR estimado)
- [x] `GET /admin/audit` — entradas de auditoria

**Complexity:** M
**Dependencies:** 9.1

---

### Story 9.3: Frontend — página `/admin` (lista + KPIs)

**Acceptance Criteria:**
- [x] Rota `/admin` com guard `is_admin` (redirect para `/` caso contrário)
- [x] Tabela com email, nome, plano, ativo até, criado em
- [x] Search bar com debounce 300ms
- [x] Paginação 20/página
- [x] KPI cards no topo
- [x] Link "ADMIN" no header só visível para admins
- [x] Estilo consistente (Tailwind, dark mode)

**Complexity:** M
**Dependencies:** 9.2

---

### Story 9.4: Frontend — ações sobre utilizador

**Acceptance Criteria:**
- [x] Modal "Editar" (nome, plano, data expiração, is_admin)
- [x] Modal "Criar utilizador" (email, password, nome, plano, data, is_admin)
- [x] Atalho "Oferecer Pro" (plano=pro + data=+1 ano)
- [x] Confirmação para apagar (`ConfirmModal`), bloqueada para o próprio admin
- [x] Toast de feedback após cada ação
- [x] Tabela atualiza após cada operação

**Complexity:** M
**Dependencies:** 9.3

---

### Story 9.5: Auditoria de ações admin

**Acceptance Criteria:**
- [x] Tabela `admin_audit_log` (admin_id, ação, alvo_user_id, detalhes JSONB)
- [x] Cada PATCH/POST/DELETE em `/admin/*` regista entrada (best-effort)
- [x] `GET /admin/audit` retorna últimas 100 entradas
- [x] Página `/admin/audit` com timeline simples

**Complexity:** S
**Dependencies:** 9.2

---

## Epic 10: Hardening Operacional & Conformidade

> Tudo o que falta entre "beta privado a 8 testers conhecidas" e "aberto ao público com confiança". Auditoria de segurança feita após o deploy beta identificou estes itens.

**Motivação:** o beta privado a 8 advogadas amigas tolera lacunas — todas as testers são conhecidas, sem dados sensíveis públicos, sem obrigações comerciais. O LAUNCH público dispara obrigações RGPD, expõe a app a tráfego anónimo, e exige resiliência de infra. Este épico fecha esses gaps.

**Priorização:** ordenado para fechar primeiro o que **não tem custos monetários extras** (sem subscrições novas, sem upgrades de VPS), seguido pelo que tem custo recorrente.

---

### 🟢 Sem custos extras (prioridade alta)

#### Story 10.1: RGPD — Política de Privacidade e Termos de Utilização

**As a** utilizador, **I want** ler como os meus dados são tratados, **so that** sei o que estou a aceitar.

**Acceptance Criteria:**
- [ ] Página `/privacidade` com conteúdo redigido pela Mariana (titular legal)
- [ ] Página `/termos` com termos de utilização
- [ ] Links no footer (substituem outros ou adicionam)
- [ ] Sitemap inclui ambas

**Complexity:** S (4h conteúdo Mariana + 1h frontend)
**Dependencies:** Mariana redige o conteúdo

---

#### Story 10.2: RGPD — Consentimento no registo + cookies banner

**As a** utilizador, **I want** ser informado e dar consentimento explícito, **so that** estou em conformidade RGPD.

**Acceptance Criteria:**
- [ ] Checkbox "Aceito os termos e a política de privacidade" no `/auth/register` (obrigatório)
- [ ] Banner discreto na primeira visita: "Usamos cookies funcionais (sessão). Sem tracking." com botão "OK"
- [ ] Localização do consentimento gravada em `utilizadores.consentimento_em` (TIMESTAMP) na inscrição
- [ ] Migração para a coluna nova

**Complexity:** S
**Dependencies:** 10.1

---

#### Story 10.3: RGPD — Exportar e apagar dados (direito ao esquecimento)

**As a** utilizador, **I want** descarregar os meus dados ou apagar a conta, **so that** exerço os meus direitos RGPD.

**Acceptance Criteria:**
- [ ] Endpoint `GET /auth/me/export` — retorna JSON com perfil, coleções, anotações, histórico de pesquisa
- [ ] Endpoint `DELETE /auth/me` — apaga conta + cascade nas tabelas Pro
- [ ] Confirmação dupla na UI (texto livre "APAGAR")
- [ ] Página `/conta` com os dois botões + aviso

**Complexity:** M
**Dependencies:** 10.1

---

#### Story 10.4: Monitoring básico — uptime + alertas de cron

**As a** operador, **I want** ser alertado se o site cair ou um cron falhar, **so that** posso reagir em vez de descobrir pelas testers.

**Acceptance Criteria:**
- [x] Conta UptimeRobot (grátis) com check de https://togga.pt a cada 5min + email alert
- [x] Cada cron pinga healthchecks.io (start + exit code) — alerta se cron não correr
- [x] 4 checks healthchecks.io: overnight, backup, daily-update, certbot-renew
- [x] `HC_PING_URL` env var nos 4 cron files; scripts no-op se vazio

**Complexity:** S

---

#### Story 10.5: Auditoria de dependências

**As a** operador, **I want** ver vulnerabilidades conhecidas nas libs, **so that** atualizo antes de exposições.

**Acceptance Criteria:**
- [x] Correr `npm audit` no frontend e fixar high/critical (DOMPurify atualizado; postcss transitiva do Next sem fix possível sem downgrade)
- [x] Correr `pip-audit` na API e fixar high/critical (API: 0 vulns; crawler: 2 vulns mas sem exploit caminho — Scrapy S3FilesStore não usado, Twisted DNS DoS só fix em RC)
- [x] Adicionar GitHub Dependabot — `.github/dependabot.yml` cobre npm/pip/docker/actions
- [x] Documentar processo (notas no commit + comentários no nginx.conf)

**Complexity:** S

---

#### Story 10.6: Hardening de headers HTTP

**As a** operador, **I want** headers de segurança restritivos, **so that** mitigo XSS, clickjacking, MIME sniffing.

**Acceptance Criteria:**
- [x] CSP (`Content-Security-Policy`) restritivo no nginx (default-src 'self', frame-ancestors 'none', object-src 'none')
- [x] `Permissions-Policy` desliga camera/microphone/geolocation/payment/usb/sensors
- [x] `Referrer-Policy: strict-origin-when-cross-origin` (já estava)
- [ ] Validar com [securityheaders.com](https://securityheaders.com) após deploy → mínimo nota A

**Complexity:** S

---

#### Story 10.7: Logs / observabilidade local

**As a** operador, **I want** ver erros e métricas básicas sem SSH, **so that** debug é mais rápido.

**Acceptance Criteria:**
- [x] Endpoint `GET /admin/logs?service=<name>&lines=<n>` (admin-only, whitelist)
- [x] Endpoint `GET /admin/logs/services` (lista serviços disponíveis)
- [x] Frontend `/admin/logs` com dropdown serviço, line selector, refresh, auto-refresh 10s
- [x] Mostra metadados: tamanho ficheiro, mtime, linhas retornadas
- [x] Volume mount `/var/log:/host-logs:ro` no API container
- [ ] Logs do uvicorn/frontend/nginx (containers) — fora desta versão; agora cobre cron logs (overnight, backup, daily-update, certbot)
- [ ] Logrotate / retenção 30 dias — gerido fora da app (logrotate do sistema)

**Complexity:** M
**Dependencies:** Epic 9

---

### 🟡 Com custos recorrentes (prioridade pós-LAUNCH)

#### Story 10.8: Backup offsite

**As a** operador, **I want** backups fora do VPS, **so that** se o VPS for completamente perdido (incêndio, hack, erro) não perco dados.

**Acceptance Criteria:**
- [ ] Subscrever Hetzner Storage Box BX11 (~€3.20/mês, 1TB)
- [ ] Sync diário de `/var/backups/togga/` com `rclone` ou `borg` (cifrado)
- [ ] Crontab adicional 5h, depois do backup local das 4h
- [ ] Testar restore num VPS de staging

**Complexity:** M
**Cost:** **~€3.20/mês**

---

## Roadmap sugerido

**Antes de abrir o LAUNCH público (obrigatório):**
1. Story 10.1 (privacidade + termos)
2. Story 10.2 (consentimento)
3. Story 10.3 (direito ao esquecimento)
4. Story 10.6 (CSP headers)

**Em simultâneo, qualquer altura:**
- Story 10.4 (uptime monitoring)
- Story 10.5 (npm/pip audit + Dependabot)

**Quando houver utilizadores reais a pagar:**
- Story 10.7 (logs no admin)
- Story 10.8 (backup offsite)

---

## Resumo de Complexidade

| Complexidade | Quantidade | Stories |
|---|---|---|
| **S (Small)** | 13 | 1.1, 1.3, 1.4, 1.5, 2.5, 3.1, 3.4, 4.2, 4.4, 4.5, 4.6, 5.4, 5.6, 7.1 |
| **M (Medium)** | 22 | 1.2, 2.2, 2.3, 2.4, 2.7, 3.2, 3.3, 4.1, 4.3, 5.1, 5.5, 5.7, 6.1, 6.2, 6.3, 6.4, 6.5, 7.3, 7.4, 8.1, 8.2, 8.3, 8.5 |
| **L (Large)** | 5 | 2.1, 2.6, 5.2, 5.3, 7.2, 8.4 |
| **XL** | 0 | — |
| **Total** | **40 stories** | |

---

## Backlog Futuro (Fase 2 e 3)

> Stories de alto nível sem AC detalhados. Serão refinadas quando o MVP estiver em produção.

### Fase 2 — Pro Features

- **F2-01:** Pesquisas guardadas (CRUD + re-execução)
- **F2-02:** Alertas por email para pesquisas guardadas
- **F2-03:** Anotações privadas em acórdãos (texto + cor)
- **F2-04:** Coleções/pastas de acórdãos
- **F2-05:** Histórico de pesquisa completo
- **F2-06:** Exportação PDF formatado
- **F2-07:** Exportação DOCX
- **F2-08:** Citação bibliográfica copiável (NP 405, APA)
- **F2-09:** Citações cruzadas entre acórdãos
- **F2-10:** Cache de pesquisa com Redis
- **F2-11:** Modo escuro
- **F2-12:** Legislação citada com links
- **F2-13:** Estatísticas por relator/tribunal/área (gráficos)

### Fase 3 — Diferenciação

- **F3-01:** Resumos automáticos com IA
- **F3-02:** Pesquisa semântica (linguagem natural)
- **F3-03:** Análise de tendências jurisprudenciais
- **F3-04:** API pública com auth por API key
- **F3-05:** Comparação de posições entre tribunais
- **F3-06:** Sugestão de jurisprudência para um caso descrito
