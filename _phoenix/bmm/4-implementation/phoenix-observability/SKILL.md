---
name: phoenix-observability
description: Production observability — logging, tracing, metrics, SLI/SLO, alerts. Use when designing observability for a new service or retrofitting an existing one before it pages someone at 3am.
agent_owner: devops
phase: 4-implementation
source:
  origin: awesome-skills
  upstream_name: observability-engineer
  upstream_date: 2026-02-27
---

# Observability

Production systems break in ways no test catches. Observability is the practice of building systems that **explain themselves** when they misbehave. The three pillars — logs, metrics, traces — answer "what happened, how often, and how did the request flow?" SLI/SLOs turn vague "is it slow?" into measurable contracts.

## Prerequisites
- A deployable system (or an architecture that is about to become one)
- Decision: which provider (OTel + vendor — Datadog / Honeycomb / Grafana Cloud / Tempo+Loki+Prometheus)
- [[phoenix-create-architecture]] has identified the components and their boundaries

## When to use
- Designing a new service before first production deploy
- Retrofitting an under-instrumented service after a painful incident
- Defining SLOs for a customer-facing endpoint
- Building runbooks for on-call (every alert links to a runbook)
- Verifying a deployment (smoke checks + soak metrics — see [[phoenix-release]])

## When NOT to use
- Pure local dev tooling (no production)
- Throwaway prototype with < 1 user
- Static documentation site (logs of GETs to a CDN are not useful)

## The three pillars

### 1. Logs — *what happened*
- **Structured (JSON) always.** No unstructured strings.
- Levels: `error` (page-worthy), `warn` (someone should look soon), `info` (request/response), `debug` (off in prod by default)
- Every log entry carries: `timestamp`, `level`, `service`, `request_id`/`trace_id`, `message`, `attrs{}`
- **Never log secrets, tokens, PII, full request bodies**. Scrub at the source.
- Sampling for high-volume `info`: keep all errors, sample 1-in-N successes.

### 2. Metrics — *how often / how much*
- RED for services: **R**ate, **E**rrors, **D**uration (per endpoint)
- USE for resources: **U**tilization, **S**aturation, **E**rrors (per CPU/memory/disk/queue)
- Histograms not averages — averages hide tails. p50, p95, p99 minimum.
- Cardinality discipline: never include `user_id` as a label; that explodes the time-series store

### 3. Traces — *how a request flowed*
- OpenTelemetry SDK in every service; propagate `traceparent` header at every boundary
- Span per logical unit of work; not per function call
- Attributes: input shape (not values), output status, errors
- Sample: 100% of errors, 1-10% of successes (tail sampling preferred)

## SLI / SLO / Error budget
- **SLI** = a measured indicator (e.g. "% of requests under 200ms")
- **SLO** = a target on the SLI ("99% under 200ms over rolling 30 days")
- **Error budget** = 100% − SLO (1% of requests *may* exceed 200ms)
- Budget spent → freeze risky deploys. Budget healthy → ship faster.

Pick 1-3 SLOs per service. More = no one watches them.

## Alerts — page on symptoms, not causes
- ✅ "p95 latency > 1s for 5 min" (user pain)
- ❌ "CPU > 80%" (not user pain — only matters if it causes user pain)
- Every alert links to a **runbook** with the first 3 steps an on-call would try
- Alert fatigue = page on noise → ignored alerts. Tune ruthlessly.

## Workflow
1. **Inventory** — list services, endpoints, critical user journeys
2. **Pick SLIs** per critical journey (latency + availability minimum)
3. **Set SLOs** with the team — start loose, tighten over quarters
4. **Instrument** — OTel SDK + automatic instrumentation first; manual spans for business operations
5. **Dashboards** — one per service, one per CUJ, one for on-call
6. **Alerts** — start with 3 alerts max; each with a runbook
7. **Runbooks** — short, actionable; first three steps any on-call can do
8. **Review cadence** — monthly SLO + alert review; kill noisy alerts, add missing ones

## Output
- `_phoenix-output/planning-artifacts/observability-plan.md` — SLIs, SLOs, dashboards, alerts, runbooks index
- `docs/runbooks/<alert-id>.md` — one per alert
- Code: OTel instrumentation in the service (deferred to [[phoenix-dev-story]])

## Handoff
- → [[phoenix-create-architecture]] (Architect/Alan): observability is an architectural concern, not bolt-on
- → [[phoenix-release]] (DevOps/Kent): soak metrics live here; gate deploys on SLO budget
- → [[phoenix-dev-story]] (Dev/Linus): implement spans + structured logging in business code
- → [[phoenix-threat-modeling]]: audit logs cover Repudiation threats

## Principles
- **You can't fix what you can't see.** Default-on observability beats default-off + retrofit.
- **High-cardinality kills.** `user_id` in metric labels = bankrupt your time-series store.
- **Sampling is a feature, not a bug.** 100% trace storage is unaffordable; sample errors fully + successes sparsely.
- **The runbook is the alert.** No runbook = don't ship the alert.
- **Trace IDs in logs.** Stitching logs ↔ traces is what makes incidents 10× faster to debug.

## Anti-patterns
- Logging full request bodies (PII leak + storage bomb)
- Averages-only dashboards (p99 hides where the pain is)
- Alerts without runbooks (page → confusion → escalation)
- `user_id` as a metric label (cardinality explosion)
- One dashboard for everything (no one finds anything)
- Vanity dashboards (RPS numbers no one acts on)
- Bolt-on observability after the first incident
