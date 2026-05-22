# Party-Mode — Admin Dashboard de Monitoring

> Discussão multi-perspectiva para decidir scope do dashboard admin.
> Pedro (PO) pediu, Claude facilita.

**Data:** 2026-05-22
**Tópico:** O que monitorizar no admin agora vs depois?
**Stage:** Beta privado, 12 users, 411k acórdãos
**Pré-condições:** Compliance RGPD publicado hoje (PR #164)

---

## Participantes

- **Grace (PM)** — visão produto, prioridade
- **Linus (Dev/Architect)** — viabilidade técnica, ownership crawler
- **Quinn (Analyst)** — accionable vs vanity metrics
- **Sara (UX Designer)** — apresentação, hierarquia visual
- **Marcus (SRE/Operator)** — métricas operacionais críticas
- **Jordan (Growth/Marketing)** — funnel, conversão
- **Priya (Privacy Advocate)** — RGPD + tracking ethics
- **Pedro (PO)** — decisor final

---

## Ronda 1 — Cada um abre

### Grace (PM)

"Olha, antes de tudo, **questiono o framing**. 'Dashboard de monitoring' soa
operacional, mas o que tu queres provavelmente é **product analytics** —
saber se o produto está a entregar valor. Estas duas coisas são bem
diferentes. Operacional já tens (`/admin/crawler` é excelente). O que
falta é **insight para decidir features**.

Para 12 users em beta, o que importa não é fazer charts bonitos com
dados grossos. É responder a 3 perguntas:
1. Os users que se registaram, **voltam**?
2. Quando voltam, **fazem o quê**?
3. Há algum **friction point** óbvio?

Resto é vanity até teres 100+ users com signal estatístico."

### Linus (Dev/Architect)

"Eu vejo isto como engineer. Já temos tabelas com a maioria dos dados
necessários — `app.historico_pesquisas`, `app.alertas`, `app.anotacoes`,
`crawl_run_stats`, `admin_audit_log`, `sessoes`. **Não precisamos
event tracking novo** para Tier 1.

Mas atenção: se queremos top queries, precisamos que `historico_pesquisas`
esteja a ser populated. Vou verificar isso. E os anonymous searches
(`rate:search:ip:...` no Redis) **não estão a ser persistidos** — só
contagens. Se queremos "top queries hoje" cross-anonymous-and-authed,
precisamos novo logging.

O custo de queries SQL agregadas é trivial — 12 users + 411k acórdãos
cabe tudo em memória. Não precisa pre-computed nem materialized views
ainda. Cron 5min refresh é suficiente."

### Quinn (Analyst)

"Vou ser duro: **80% do que está no Tier 1-5 é vanity**.

- DAU/WAU/MAU com 12 users = ruído. Significância estatística zero.
- Top queries com 12 users = anecdotes, não signal.
- MRR com 0 paid = 0.

O que **é** accionável agora:
1. **Funnel signup→verify→1ª acção** — se 8/12 não verificaram email,
   isso é um data point real, não estatística. Sabes que tens problema.
2. **Distribuição de uso entre features** — quantos users abriram
   alertas? Quantos criaram coleções? Se zero, tens feature dead-on-arrival.
3. **Tempo desde último login por user** — quem está activo, quem
   abandonou. Lista pessoal, não chart.

Para 12 users, **tabela > chart**. Charts agregados precisam volume."

### Sara (UX Designer)

"Concordo com Quinn no princípio mas vou um passo além: o admin
dashboard **não deve parecer um dashboard**. Deve parecer uma briefing.

Em vez de '10 widgets com numbers', sugiro:
- Top: **3 KPIs grandes** (total users, % active 7d, alertas criados total)
- Meio: **lista de users com estado** (last seen, plano, # alertas, # anotações)
- Fundo: **tendência simples** — gráfico de signups + searches last 30d

Tudo em **1 página**, sem tabs. Beta = não tens UX maturity para
overload o operator/PO com 5 sub-páginas. Quando passares a 1000 users,
aí divides.

E por amor de Deus: **mobile-friendly**. Pedro abre o admin do
telemóvel em coffee shops."

### Marcus (SRE)

"Vou para o lado operacional. Já tens `/admin/crawler` (excelente) e
`/admin/logs`. O que falta é o **health-at-a-glance** topo:

- API uptime / response time p95 last 24h
- DB connections active / max
- Meili index status (last reindex, doc count, queue depth)
- Disk usage VPS (DB grows, eventualmente atinge limit)
- Erros recentes summary (last 1h, last 24h)
- Email delivery success rate (Resend metrics se houver)

Isto deveria estar **no topo do `/admin`** como faixa de health, tipo
status page interna. Verde/Amarelo/Vermelho colourful.

Se ficar tudo green, ignora. Quando ficar amarelo, sabes que tens 24-48h
antes de degradar."

### Jordan (Growth)

"PO em beta deve estar **obcecado com conversão**, não com vanity.

3 funnel views que valem ouro:
1. **Anonymous → registered** (visitas a togga.pt sem login vs signups). Precisa Plausible/equivalente, não temos.
2. **Registered → verified** (signups vs email_verified_em set). Temos.
3. **Verified → engaged** (verified vs criou 1 alerta/anotação/colecção). Temos.

Cada step tem drop-off. O step com maior drop-off é onde investes
trabalho. Hoje, sem visibilidade, estás a tiro às escuras.

Adicionar **anonymous → registered** requer 1 analytics tool. Eu
sugeria **Plausible** (privacy-friendly, no cookies, RGPD-OK sem
consent banner) ou Umami self-hosted."

### Priya (Privacy)

"Atenção que acabámos de publicar política de privacidade hoje.
Qualquer métrica que adicione precisa ser **compatível com o que
prometemos**.

Lista mental:
- ✅ Aggregate analytics sobre uso (X queries hoje) — OK
- ✅ Per-user stats para o **próprio user** (ver no profile) — OK
- ⚠️ Per-user stats no admin (Pedro vê queries de user X) — **só se
  necessário para suporte**. Documentar em Política de Privacidade.
- ❌ Tracking pixels, cookies analytics 3rd party — viola o que dissemos
  em Cookies Policy ('zero tracking, zero terceiros')
- ❌ Heatmaps, session replay — RGPD/CNPD opinião negativa
- ⚠️ Plausible/Umami self-hosted **sem cookies** — OK, mas precisa
  atualizar Política de Cookies a referir.

Top queries agregadas (without user attribution) — OK.
Top queries por user — perigo. Não armazenar se não preciso."

---

## Ronda 2 — Cross-talk

### Linus → Jordan

"Plausible/Umami precisa de instalação extra. Outra opção: **server-side
tracking** das page hits via middleware FastAPI → tabela
`page_visits (path, referrer, user_id_nullable, ip_hash, timestamp)`.
Self-hosted, zero JS no frontend, zero cookies, RGPD-clean. Pode
agregar por path em DB SQL. **Mas só vale a pena quando temos mais
tráfego para correlacionar.**"

### Priya → Linus

"`ip_hash` is the right call — hash com salt. Não armazenar IP raw
além dos logs de servidor (que já temos 30 dias na Política de
Privacidade)."

### Quinn → Sara

"Concordo com '1 página, briefing'. Mas adiciona uma cena: **deltas**.
Não 'X searches/dia', mas 'X searches/dia (Δ +12% vs semana anterior)'.
Delta é onde está o signal. Number absoluto é ruído."

### Grace → Pedro

"Pedro, o ROI de um dashboard agora é baixo porque tens 12 users — tu
**já conheces os 12** pessoalmente. Sabes que o Z não voltou, que o Y
adora alertas, etc. **Real product analytics começa a fazer sentido com
50+ users**. Sugiro: faz o Tier 1 minimal (engagement por user,
funnel verify, Pro features uso), skip o resto, e revisita o
dashboard quando tiveres 100+ users."

### Marcus → Grace

"Mas o lado operacional vale sempre. Se um spider falha, é caro descobrir
manualmente via logs. Health bar no topo poupa tempo de detecção. Esse
não depende de scale."

---

## Ronda 3 — Convergência

### Pedro (decisor)

[Por preencher na sessão]

### Consenso emergente

**Atacar agora (semana)**:
1. **Health bar no topo do `/admin`** (Marcus): 4-5 indicadores green/yellow/red
2. **3 KPIs grandes** (Sara): total users, % active 7d, total Pro features usados
3. **Tabela users enriquecida** (Quinn): last seen, plano, # alertas, # notas, # coleções, # searches últimos 7d
4. **Funnel signup minimal** (Jordan via Quinn): novos 7d → verified % → 1ª acção %

**Adiar**:
- Top queries (Quinn: ruído com 12 users; Linus: precisa logging novo)
- Top acórdãos vistos (precisa tracking de view events — não temos)
- MRR / churn / LTV (sem Pro paid)
- Plausible/server-side analytics (Linus: prematuro)
- Email delivery rate (Marcus: precisa Resend webhook)

**Decisões técnicas**:
- 1 página `/admin` enriquecida (não /admin/dashboard separado)
- Backend SQL agregado on-demand (sem cache; 12 users = sub-second)
- Mobile-first (Sara: Pedro abre do telemóvel)
- Privacy: zero tracking 3rd party, dados via DB existentes, queries SQL aggregate
- Refresh: on page load (no polling agora)

---

## Próximo passo concreto

PRD focused em **dashboard `/admin` enriched**:

| Secção | Conteúdo |
|---|---|
| Top — Health bar | API status, DB conn, last overnight crawl, last digest run, watchdog kills 24h |
| Top — 3 KPIs | Total users, % active 7d, Pro features count |
| Middle — Users table enriched | last_login, plano, email_verified, # alertas, # notas, # coleções, # searches 7d |
| Bottom — Funnel | Signups 7d / 30d → verified % → 1ª acção (alerta/nota/colecção) |
| Bottom — Recent activity | Últimas 10 acções relevantes (signups, verify, alerta criado) |

Métricas que **NÃO** estão na lista (skip explicit):
- Top queries / top acórdãos (insufficient data)
- Charts time-series (sem volume para curva)
- MRR / churn (no Pro paid)
- DAU/WAU/MAU (vanity com N=12)
- Email open rate (sem tracking — bom assim, RGPD-friendly)

---

## Aberto a Pedro

- Aceitas este subset?
- Algo a priorizar / remover?
- Página única ou sub-páginas (Marcus quer /admin/health, Sara quer tudo junto)?
