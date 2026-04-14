---
sidebar_position: 1
title: Product Brief
---

# Product Brief — Togga

## Visão

Jurisprudência portuguesa, finalmente legível. Uma plataforma moderna de pesquisa e consulta de jurisprudência portuguesa, construída para advogados, juristas, académicos e cidadãos que merecem melhor do que um site de 1998.

## Problema

A DGSI (dgsi.pt) é a principal base de dados de jurisprudência em Portugal. Contém mais de 400.000 acórdãos de todos os tribunais superiores — STJ, STA, Tribunal Constitucional, Relações, Tribunais Centrais Administrativos e Julgados de Paz.

É também um dos piores sites da administração pública portuguesa:

- **Interface dos anos 90** — tabelas HTML aninhadas, sem responsividade, ilegível em mobile
- **Pesquisa primitiva** — baseada em Lotus Notes/Domino, sem relevância, sem filtros combinados
- **Leitura penosa** — blocos de texto sem formatação, sem destaque, sem índice interno
- **Navegação confusa** — dezenas de links para bases separadas, sem pesquisa unificada
- **Sem funcionalidades modernas** — sem guardar pesquisas, alertas, citações cruzadas, anotações
- **Encoding partido** — caracteres portugueses aparecem corrompidos
- **Zero acessibilidade** — não cumpre WCAG

## Quem sofre

- **Advogados** — perdem horas a pesquisar jurisprudência relevante
- **Magistrados** — dificuldade em verificar uniformidade de decisões
- **Académicos e investigadores** — impossível fazer análise jurisprudencial em escala
- **Estudantes de Direito** — barreira desnecessária à aprendizagem
- **Cidadãos** — que têm direito a compreender como funciona a justiça

## Mercado endereçável

| Segmento | Número |
|---|---|
| Advogados com inscrição ativa | ~36.268 |
| Magistrados judiciais | ~2.000 |
| Magistrados do Ministério Público | ~1.600 |
| Estudantes de Direito (lic. + mestrado) | ~15.000 |
| Solicitadores, juristas de empresa, académicos | ~2.000 |
| **Total** | **~56.000** |

## Concorrência

| Plataforma | Cobertura | Pesquisa | UX | Preço |
|---|---|---|---|---|
| **DGSI.pt** | Todos os tribunais | Primitiva | Péssima | Gratuito |
| **juris.stj.pt** | Só STJ | Boa (ElasticSearch) | Razoável | Gratuito |
| **jurisprudencia.csm.org.pt** | Todos (ECLI) | Básica | Mediana | Gratuito |
| **jurisprudencia.pt** | Agregação parcial | Mediana | Aceitável | Gratuito |
| **Bases comerciais (Lex, VLex)** | Variável | Boa | Boa | €50-200/mês |

**Gap:** não existe uma plataforma que combine cobertura total, pesquisa moderna, UX excelente e funcionalidades profissionais a preço acessível.

## Modelo de negócio

**€2/mês** — tão barato que é um no-brainer absoluto. Menos que um café por semana. A decisão de compra é impulsiva e individual.

**Plano Gratuito:** Pesquisa e leitura, filtros básicos, 10 pesquisas/dia.

**Plano Pro (€2/mês):** Pesquisas ilimitadas, alertas, pesquisas guardadas, anotações privadas, exportação (PDF/DOCX), citações cruzadas, histórico completo.

**API (futuro):** Acesso programático por consumo.

### Marcos financeiros

| Marco | Subscritores | Receita/mês | % do mercado |
|---|---|---|---|
| Break-even | 11 | €22 | 0.02% |
| Salário mínimo | 445 | €890 | 0.8% |
| Ordenado bom | 1.260 | €2.520 | 2.3% |
| Negócio a sério | 5.030 | €10.060 | 9.0% |

## Solução técnica (resumo)

- **Fonte de dados:** Scraping da DGSI (~404.643 documentos, site público sem proteções)
- **Stack:** Python (Scrapy + FastAPI) + PostgreSQL + Meilisearch + Redis + Next.js/React
- **Infraestrutura:** Hetzner VPS (~€13-21/mês) + Cloudflare (free) + Stripe (pagamentos)
- **Scraping inicial:** ~5-7 dias (rate-limited a 1 req/s)
- **Update diário:** ~1-2 min (~40 novos acórdãos/dia)

## Fases do produto

### MVP (Fase 1) — 6-8 semanas
- Pesquisa unificada em todos os tribunais
- Filtros por tribunal, data, área, relator
- Leitura limpa e formatada
- Destaque de termos pesquisados
- Descritores clicáveis
- Design responsivo (mobile-first)
- Link para original na DGSI

### Fase 2 — Funcionalidades Pro
- Pesquisas guardadas com alertas por email
- Anotações privadas em acórdãos
- Pastas/coleções
- Histórico de pesquisa
- Exportação (PDF/DOCX, citação bibliográfica)
- Citações cruzadas (grafo de referências)
- Estatísticas por relator/tribunal/área

### Fase 3 — Diferenciação
- Resumos automáticos com IA
- Pesquisa semântica
- Análise de tendências jurisprudenciais
- API pública
- Comparação de posições entre tribunais
- Sugestão de jurisprudência relevante

## Considerações legais

- Acórdãos são **informação pública** por imposição constitucional (art. 206.º CRP)
- Decisões judiciais não protegidas por direitos de autor (art. 7.º, n.º 1, al. a) CDADC)
- Sem termos de serviço na DGSI que proíbam scraping
- Precedente: juris.stj.pt e jurisprudencia.pt já o fazem
- RGPD: respeitar anonimização existente, cumprir para dados de utilizadores

## Custos de arranque

| Item | Custo mensal |
|---|---|
| VPS (Hetzner CX32 → CX42) | €7-17 |
| Domínio .pt | ~€0.83 |
| Backups | €1-3 |
| Cloudflare, SSL, email, monitoring | €0 |
| **Total** | **~€13-21/mês** |

Break-even: **11 clientes Pro**. O investimento principal é tempo de desenvolvimento.

## Porquê agora

1. CSM a investir em digitalização (Projeto Iris, portal ECLI)
2. Legal tech a crescer em Portugal, mas focada em gestão processual
3. IA generativa permite resumos e pesquisa semântica a custo marginal
4. Incumbente fraquíssimo (DGSI corre em Lotus Notes desde os anos 90)
5. Diretiva Open Data (2019/1024) empurra para abertura de dados públicos
