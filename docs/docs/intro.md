---
slug: /
sidebar_position: 1
title: Togga — Visao Geral
---

# Togga

**Jurisprudencia portuguesa, finalmente legivel.**

Plataforma moderna de pesquisa e consulta de jurisprudencia portuguesa. Construida para advogados, juristas, academicos e cidadaos que merecem melhor do que um site de 1998.

## O que e o Togga?

O Togga e um motor de pesquisa de jurisprudencia que indexa acordaos de todos os 11 tribunais portugueses disponiveis no DGSI.pt, oferecendo:

- Pesquisa full-text com filtros avancados
- Interface moderna e responsiva
- Colecoes e anotacoes privadas
- Download em PDF e DOCX
- Citacoes cruzadas entre acordaos
- Estatisticas por tribunal e relator

## Stack Tecnica

| Componente | Tecnologia |
|---|---|
| Frontend | Next.js 16 + Tailwind CSS |
| API | FastAPI (Python) |
| Base de Dados | PostgreSQL 16 |
| Pesquisa | Meilisearch 1.6 |
| Cache | Redis 7 |
| Crawler | Scrapy |
| Pagamentos | Stripe |
| Infra | Docker + Hetzner VPS |

## Estado Atual

- **5.644 acordaos** indexados (STJ + 10 tribunais)
- **11 tribunais** cobertos
- **App completa** — pesquisa, auth, pagamentos, colecoes, anotacoes, PDF, DOCX
- **Deploy** em standby (questao legal pendente)

## Navegacao

- [Produto](/produto/product-brief) — Brief, PRD, Epics e Stories
- [Arquitetura](/arquitetura/arquitetura) — Arquitetura tecnica e documentacao tecnica
- [Negocio](/negocio/pricing) — Estrategia de pricing e analise de mercado
- [Deploy](/deploy/guia-deploy) — Guia de deploy passo a passo
