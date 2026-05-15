---
name: phoenix-api-design
description: REST and GraphQL API design with focus on DX, consistency, and versioning. Invoked by the Architect (Alan) during Solutioning before any contract implementation.
agent_owner: architect
phase: 3-solutioning
source:
  origin: awesome-skills
  upstream_name: api-design-principles
  upstream_date: 2026-02-27
---

# Phoenix API Design

Define API contracts before implementation, ensuring consistency, evolvability, and a clear experience for consumers (frontend, mobile, third parties).

## Prerequisites
- PRD with Functional Requirements identified
- Draft `architecture.md` listing components that expose APIs

## When to use
- Design of new REST or GraphQL API
- Establishing API standards for the team
- Refactoring an existing API for better DX
- Migration REST ↔ GraphQL
- Spec review before coding

## When NOT to use
- Internal work without exposed contract → not required
- Implementation against an already-defined spec → go to [[phoenix-dev-story]]
- Docs only without contract change → use Tech Writer

## Workflow
1. **Consumers** — list who consumes (web, mobile, partners) and their constraints (latency, bandwidth, polyglot)
2. **Use cases** — map business operations → API operations
3. **Style choice**:
   - **REST** if resource-oriented, CDN caching matters, heterogeneous clients
   - **GraphQL** if multiple clients with distinct needs, over-fetching is critical
   - **RPC/gRPC** if internal service-to-service with strong typing
4. **Model resources/types**:
   - REST: nouns + HTTP verbs, correct status codes
   - GraphQL: schema with queries/mutations/subscriptions
5. **Cross-cutting concerns** — define explicitly:
   - **Auth** (Bearer, OAuth2, API key) → link to [[phoenix-auth-patterns]]
   - **Errors** (uniform shape: `{code, message, details}`)
   - **Pagination** (cursor vs offset)
   - **Versioning** (URL `/v1` vs `Accept-Version` header)
   - **Rate limiting** + headers (`X-RateLimit-*`)
   - **Idempotency** (`Idempotency-Key`)
6. **Validate with examples** — write 3–5 real calls (happy + error + edge)
7. **Consistency review** — naming, casing, plural/singular, dates (ISO 8601)

## Output
- `{planning_artifacts}/api/openapi.yaml` (REST) or `schema.graphql` (GraphQL)
- `{planning_artifacts}/api/conventions.md` — cross-cutting decisions
- Examples in `{planning_artifacts}/api/examples/`

## Handoff
- → Architect (Alan): incorporate contracts into `architecture.md`
- → [[phoenix-threat-modeling]]: each endpoint is attack surface
- → [[phoenix-create-epics-and-stories]]: stories reference endpoints
- → Tech Writer: public docs derived from OpenAPI/GraphQL schema

## Anti-patterns
- Verbose endpoints with verbs in the path (`/getUsers`, `/createOrder`)
- Inconsistent errors (`{"error": "..."}` vs `{"message": "..."}` vs string)
- Breaking changes without versioning
- Inconsistent pagination across endpoints
- Dates as ambiguous strings (`"01/02/2026"`)
- GraphQL N+1 without dataloaders
