---
name: phoenix-auth-patterns
description: Authentication and authorisation patterns (JWT, OAuth2/OIDC, sessions, RBAC/ABAC). Invoked by the Architect (Alan) in Solutioning or Dev (Linus) during auth implementation.
agent_owner: architect
phase: 3-solutioning
source:
  origin: awesome-skills
  upstream_name: auth-implementation-patterns
  upstream_date: 2026-02-27
---

# Phoenix Auth Patterns

Decisions and implementation of authentication (who you are) and authorisation (what you can do). Treats token lifecycle, secret storage, and enforcement points as first-class concerns.

## Prerequisites
- User/tenant model identified in the PRD
- [[phoenix-threat-modeling]] applied to auth-relevant areas (recommended)

## When to use
- Auth implementation from scratch in a new system
- Adding OAuth2/social login, SSO, or SAML
- Adding RBAC/ABAC over an existing API
- Securing REST/GraphQL APIs
- Debugging auth/authz issues

## When NOT to use
- Just styling the login page → UX Designer
- Infra-only with no identity involved
- No mandate to alter policies or secret storage

## Core decisions

### 1. Session strategy
| Scenario | Recommendation |
|---|---|
| Same-domain web app, server-rendered | **Server session** (HttpOnly cookie + Redis store) |
| SPA + stateless API, multi-client | **Short JWT access + rotating refresh token** |
| Federation with external IdP | **OIDC** (PKCE for public, client credentials for servers) |
| Mobile with SSO | **OIDC + Authorization Code + PKCE** |
| Internal service-to-service | **mTLS** or **client credentials** |

### 2. Token lifecycle
- **Access token**: 5–15 min, minimal payload (sub, scope, exp, iss, aud)
- **Refresh token**: rotating, single-use, revocable, stored hashed
- **Revocation**: revocation list in Redis or short JWT `jti`
- **Algorithm**: `EdDSA` or `RS256`; never `none`, avoid `HS256` for distributed systems

### 3. Authorisation model
| Model | When |
|---|---|
| **RBAC** (fixed roles) | Stable domain, few roles, simple |
| **ABAC** (attributes) | Fine-grained, context matters (owner, dept, time) |
| **ReBAC** (relationships) | Multi-tenant with sharing, hierarchies (Zanzibar-style) |
| **Policy engines** | Complex cases: OPA, Cedar, Oso |

### 4. Enforcement points
- Edge middleware/gateway (coarse filter)
- Per-endpoint decorator/guard (fine authorisation)
- Repository/service layer (row-level tenant filters)
- DB-level (PostgreSQL RLS for multi-tenant)

## Workflow
1. Characterise **actors**: users, tenants, services, machines
2. Model **flows**: signup, login, recovery, MFA, logout, service auth
3. Pick a **session strategy** (table above)
4. Define an **authorisation model** (RBAC/ABAC/ReBAC/Policy)
5. Map **enforcement points** (gateway → controller → service → DB)
6. Specify **secrets**: storage (KMS/Vault), rotation, audit
7. Define **logging/audit**: failed attempts, role changes, sensitive access
8. Validate against [[phoenix-threat-modeling]]: spoofing, elevation of privilege

## Output
- `{planning_artifacts}/auth-design.md` — decisions + flow diagrams
- ADR in `{planning_artifacts}/adrs/` for strategy choice
- Stories in [[phoenix-create-epics-and-stories]] for implementation

## Handoff
- → Dev (Linus): implement auth stories
- → DevOps (Kent): provision KMS/Vault, secrets rotation, audit log sink
- → QA (Margaret): test scenarios (success, expired, tampered, replay, lockout)
- → [[phoenix-api-design]]: auth error shapes (`401` vs `403`)

## Principles (non-negotiable)
- Never log tokens, passwords, refresh tokens, or PII
- Hash passwords with Argon2id (or bcrypt cost ≥ 12)
- MFA available on all accounts; mandatory for admin
- Least privilege in scopes/roles
- Secrets in KMS/Vault, never in source or versioned env files
- Immutable audit log of identity events
- Cookies: `HttpOnly`, `Secure`, `SameSite=Lax` (or `Strict`)
- Restrictive CORS; strict CSP on web

## Anti-patterns
- JWT `HS256` shared across services
- Long-lived access tokens (>1h) without rotation
- Refresh tokens in localStorage
- Mixing authentication and authorisation in the same middleware
- Hand-rolled crypto
- Logout that only removes the cookie without invalidating the token server-side
