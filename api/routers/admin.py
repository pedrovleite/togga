import json
import os
from collections import deque
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr

from coverage_eta import compute_eta, DEFAULT_MILESTONES
from crawler_efficiency import compute_efficiency_metrics
from dependencies import get_db, get_meili, require_admin
from services.auth_service import hash_password

router = APIRouter()

LOG_FILES: dict[str, Path] = {
    "overnight": Path("/host-logs/togga-overnight.log"),
    "backup": Path("/host-logs/togga-backup.log"),
    "daily-update": Path("/host-logs/togga-daily.log"),
    "certbot": Path("/host-logs/togga-certbot.log"),
}


class AdminUserRow(BaseModel):
    id: int
    email: str
    nome: str
    plano: str
    plano_ativo_ate: date | None = None
    is_admin: bool
    criado_em: datetime | None = None


class AdminUserList(BaseModel):
    total: int
    page: int
    per_page: int
    users: list[AdminUserRow]


class AdminStats(BaseModel):
    total_users: int
    total_pro: int
    novos_7d: int
    mrr_estimado_eur: float


class AdminUserCreate(BaseModel):
    email: EmailStr
    nome: str
    password: str
    plano: str = "free"
    plano_ativo_ate: date | None = None
    is_admin: bool = False


class AdminUserUpdate(BaseModel):
    nome: str | None = None
    plano: str | None = None
    plano_ativo_ate: date | None = None
    is_admin: bool | None = None
    password: str | None = None


async def _log_audit(
    db: asyncpg.Pool,
    admin_id: int,
    acao: str,
    alvo_user_id: int | None,
    detalhes: dict | None = None,
) -> None:
    """Best-effort audit log; never blocks the main action."""
    import json
    try:
        await db.execute(
            """
            INSERT INTO admin_audit_log (admin_id, acao, alvo_user_id, detalhes)
            VALUES ($1, $2, $3, $4::jsonb)
            """,
            admin_id,
            acao,
            alvo_user_id,
            json.dumps(detalhes) if detalhes else None,
        )
    except Exception:
        pass


@router.get("/users", response_model=AdminUserList)
async def list_users(
    page: int = 1,
    per_page: int = 20,
    search: str = "",
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> AdminUserList:
    page = max(1, page)
    per_page = max(1, min(100, per_page))
    offset = (page - 1) * per_page

    where = ""
    params: list = []
    if search:
        where = "WHERE email ILIKE $1 OR nome ILIKE $1"
        params.append(f"%{search}%")

    total = await db.fetchval(
        f"SELECT COUNT(*) FROM utilizadores {where}", *params
    )

    rows = await db.fetch(
        f"""
        SELECT id, email, nome, plano, plano_ativo_ate, is_admin, criado_em
        FROM utilizadores
        {where}
        ORDER BY criado_em DESC NULLS LAST, id DESC
        LIMIT ${len(params)+1} OFFSET ${len(params)+2}
        """,
        *params,
        per_page,
        offset,
    )

    return AdminUserList(
        total=total or 0,
        page=page,
        per_page=per_page,
        users=[AdminUserRow(**dict(r)) for r in rows],
    )


@router.get("/stats", response_model=AdminStats)
async def stats(
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> AdminStats:
    total_users = await db.fetchval("SELECT COUNT(*) FROM utilizadores") or 0
    total_pro = await db.fetchval(
        "SELECT COUNT(*) FROM utilizadores WHERE plano='pro' AND (plano_ativo_ate IS NULL OR plano_ativo_ate >= CURRENT_DATE)"
    ) or 0
    novos_7d = await db.fetchval(
        "SELECT COUNT(*) FROM utilizadores WHERE criado_em >= NOW() - INTERVAL '7 days'"
    ) or 0
    mrr = float(total_pro) * 2.0

    return AdminStats(
        total_users=total_users,
        total_pro=total_pro,
        novos_7d=novos_7d,
        mrr_estimado_eur=mrr,
    )


class DashboardHealth(BaseModel):
    db_connections_active: int
    db_connections_max: int
    last_overnight_at: datetime | None = None
    last_digest_at: datetime | None = None
    watchdog_kills_24h: int


class DashboardKPIs(BaseModel):
    total_users: int
    active_7d: int
    active_7d_pct: float
    pro_features_total: int  # sum alertas + notas + colecoes


class DashboardFunnel(BaseModel):
    signups_7d: int
    signups_30d: int
    verified_pct: float  # de todos os signups históricos
    first_action_pct: float  # users com >=1 alerta/nota/colecção/historico


class DashboardUserRow(BaseModel):
    id: int
    email: str
    nome: str
    plano: str
    email_verified: bool
    last_login_at: datetime | None = None
    n_alertas: int
    n_notas: int
    n_colecoes: int
    n_searches_7d: int


class DashboardActivity(BaseModel):
    at: datetime
    kind: str  # signup | verify | alerta | nota | coleccao | digest
    detail: str


class DashboardResponse(BaseModel):
    health: DashboardHealth
    kpis: DashboardKPIs
    funnel: DashboardFunnel
    users: list[DashboardUserRow]
    recent_activity: list[DashboardActivity]


@router.get("/dashboard", response_model=DashboardResponse)
async def admin_dashboard(
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> DashboardResponse:
    """Briefing page com health bar, KPIs, funnel, users enriquecidos e
    actividade recente. PRD admin-dashboard v1 — focado em accionável.

    Todas as queries on-demand sub-second com N=12 users. Escala bem até
    ~N=1000 (depois considerar materialized views).
    """
    # --- Health ---
    db_active = await db.fetchval(
        "SELECT COUNT(*) FROM pg_stat_activity WHERE datname = 'togga' AND state = 'active'"
    ) or 0
    db_max = await db.fetchval(
        "SELECT setting::INT FROM pg_settings WHERE name = 'max_connections'"
    ) or 100

    last_overnight = await db.fetchval(
        "SELECT MAX(finished_at) FROM crawl_run_stats"
    )

    last_digest = await db.fetchval(
        "SELECT MAX(criado_em) FROM admin_audit_log WHERE acao = 'alertas_digest'"
    )

    watchdog_kills = await db.fetchval(
        "SELECT COUNT(*) FROM crawl_run_stats "
        "WHERE finish_reason IN ('closespider_timeout', 'closespider_errorcount') "
        "AND started_at >= NOW() - INTERVAL '24 hours'"
    ) or 0

    health = DashboardHealth(
        db_connections_active=db_active,
        db_connections_max=db_max,
        last_overnight_at=last_overnight,
        last_digest_at=last_digest,
        watchdog_kills_24h=watchdog_kills,
    )

    # --- KPIs ---
    total_users = await db.fetchval("SELECT COUNT(*) FROM utilizadores") or 0

    active_7d = await db.fetchval(
        "SELECT COUNT(DISTINCT user_id) FROM app.historico_pesquisas "
        "WHERE criado_em >= NOW() - INTERVAL '7 days' AND user_id IS NOT NULL"
    ) or 0

    pro_alertas = await db.fetchval("SELECT COUNT(*) FROM app.alertas") or 0
    pro_notas = await db.fetchval("SELECT COUNT(*) FROM app.anotacoes") or 0
    pro_colecoes = await db.fetchval("SELECT COUNT(*) FROM app.colecoes") or 0
    pro_features_total = pro_alertas + pro_notas + pro_colecoes

    kpis = DashboardKPIs(
        total_users=total_users,
        active_7d=active_7d,
        active_7d_pct=round(active_7d / total_users * 100, 1) if total_users else 0.0,
        pro_features_total=pro_features_total,
    )

    # --- Funnel ---
    signups_7d = await db.fetchval(
        "SELECT COUNT(*) FROM utilizadores WHERE criado_em >= NOW() - INTERVAL '7 days'"
    ) or 0
    signups_30d = await db.fetchval(
        "SELECT COUNT(*) FROM utilizadores WHERE criado_em >= NOW() - INTERVAL '30 days'"
    ) or 0

    verified_count = await db.fetchval(
        "SELECT COUNT(*) FROM utilizadores WHERE email_verified_em IS NOT NULL"
    ) or 0

    first_action_count = await db.fetchval(
        """
        SELECT COUNT(DISTINCT u.id) FROM utilizadores u
        WHERE EXISTS (SELECT 1 FROM app.alertas WHERE user_id = u.id)
           OR EXISTS (SELECT 1 FROM app.anotacoes WHERE user_id = u.id)
           OR EXISTS (SELECT 1 FROM app.colecoes WHERE user_id = u.id)
           OR EXISTS (SELECT 1 FROM app.historico_pesquisas WHERE user_id = u.id)
        """
    ) or 0

    funnel = DashboardFunnel(
        signups_7d=signups_7d,
        signups_30d=signups_30d,
        verified_pct=round(verified_count / total_users * 100, 1) if total_users else 0.0,
        first_action_pct=round(first_action_count / total_users * 100, 1) if total_users else 0.0,
    )

    # --- Users enriched ---
    users_rows = await db.fetch(
        """
        SELECT
            u.id, u.email, u.nome, u.plano,
            (u.email_verified_em IS NOT NULL) AS email_verified,
            (SELECT MAX(criado_em) FROM sessoes WHERE utilizador_id = u.id) AS last_login_at,
            (SELECT COUNT(*) FROM app.alertas WHERE user_id = u.id) AS n_alertas,
            (SELECT COUNT(*) FROM app.anotacoes WHERE user_id = u.id) AS n_notas,
            (SELECT COUNT(*) FROM app.colecoes WHERE user_id = u.id) AS n_colecoes,
            (SELECT COUNT(*) FROM app.historico_pesquisas
             WHERE user_id = u.id AND criado_em >= NOW() - INTERVAL '7 days') AS n_searches_7d
        FROM utilizadores u
        ORDER BY u.criado_em DESC NULLS LAST
        LIMIT 50
        """
    )
    users_enriched = [DashboardUserRow(**dict(r)) for r in users_rows]

    # --- Recent activity ---
    # União simples de eventos: signups + verifies + criações alertas/notas/colecções
    activity_rows = await db.fetch(
        """
        (SELECT criado_em AS at, 'signup' AS kind,
                COALESCE(NULLIF(nome, ''), email) AS detail
         FROM utilizadores ORDER BY criado_em DESC NULLS LAST LIMIT 5)
        UNION ALL
        (SELECT email_verified_em AS at, 'verify' AS kind,
                COALESCE(NULLIF(nome, ''), email) AS detail
         FROM utilizadores
         WHERE email_verified_em IS NOT NULL
         ORDER BY email_verified_em DESC LIMIT 5)
        UNION ALL
        (SELECT a.criado_em AS at, 'alerta' AS kind,
                COALESCE(NULLIF(a.nome, ''), a.query) AS detail
         FROM app.alertas a ORDER BY a.criado_em DESC LIMIT 5)
        ORDER BY at DESC NULLS LAST
        LIMIT 10
        """
    )
    recent_activity = [
        DashboardActivity(at=r["at"], kind=r["kind"], detail=r["detail"] or "")
        for r in activity_rows
    ]

    return DashboardResponse(
        health=health,
        kpis=kpis,
        funnel=funnel,
        users=users_enriched,
        recent_activity=recent_activity,
    )


@router.get("/users/{user_id}", response_model=AdminUserRow)
async def get_user(
    user_id: int,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> AdminUserRow:
    row = await db.fetchrow(
        """
        SELECT id, email, nome, plano, plano_ativo_ate, is_admin, criado_em
        FROM utilizadores WHERE id=$1
        """,
        user_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Utilizador não encontrado")
    return AdminUserRow(**dict(row))


@router.post("/users", response_model=AdminUserRow, status_code=201)
async def create_user(
    body: AdminUserCreate,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> AdminUserRow:
    if body.plano not in ("free", "pro"):
        raise HTTPException(status_code=400, detail="Plano inválido")
    if len(body.password) < 8:
        raise HTTPException(status_code=400, detail="Password mínima 8 caracteres")

    existing = await db.fetchval(
        "SELECT id FROM utilizadores WHERE email=$1", body.email.lower()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Email já registado")

    row = await db.fetchrow(
        """
        INSERT INTO utilizadores (email, nome, password_hash, plano, plano_ativo_ate, is_admin)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING id, email, nome, plano, plano_ativo_ate, is_admin, criado_em
        """,
        body.email.lower(),
        body.nome,
        hash_password(body.password),
        body.plano,
        body.plano_ativo_ate,
        body.is_admin,
    )

    await _log_audit(db, admin["id"], "create_user", row["id"], {
        "email": body.email,
        "plano": body.plano,
        "is_admin": body.is_admin,
    })

    return AdminUserRow(**dict(row))


@router.patch("/users/{user_id}", response_model=AdminUserRow)
async def update_user(
    user_id: int,
    body: AdminUserUpdate,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> AdminUserRow:
    if body.plano is not None and body.plano not in ("free", "pro"):
        raise HTTPException(status_code=400, detail="Plano inválido")

    sets = []
    params: list = []
    if body.nome is not None:
        params.append(body.nome)
        sets.append(f"nome = ${len(params)}")
    if body.plano is not None:
        params.append(body.plano)
        sets.append(f"plano = ${len(params)}")
    if body.plano_ativo_ate is not None:
        params.append(body.plano_ativo_ate)
        sets.append(f"plano_ativo_ate = ${len(params)}")
    if body.is_admin is not None:
        params.append(body.is_admin)
        sets.append(f"is_admin = ${len(params)}")
    if body.password is not None:
        if len(body.password) < 8:
            raise HTTPException(status_code=400, detail="Password mínima 8 caracteres")
        params.append(hash_password(body.password))
        sets.append(f"password_hash = ${len(params)}")

    if not sets:
        raise HTTPException(status_code=400, detail="Nada para atualizar")

    params.append(user_id)
    row = await db.fetchrow(
        f"""
        UPDATE utilizadores SET {', '.join(sets)}
        WHERE id = ${len(params)}
        RETURNING id, email, nome, plano, plano_ativo_ate, is_admin, criado_em
        """,
        *params,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Utilizador não encontrado")

    audit_payload = body.model_dump(exclude_none=True, mode="json")
    if "password" in audit_payload:
        audit_payload["password"] = "***changed***"
    await _log_audit(db, admin["id"], "update_user", user_id, audit_payload)
    return AdminUserRow(**dict(row))


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: int,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    if user_id == admin["id"]:
        raise HTTPException(status_code=400, detail="Não te podes apagar a ti próprio")

    deleted = await db.fetchval(
        "DELETE FROM utilizadores WHERE id=$1 RETURNING email", user_id
    )
    if deleted is None:
        raise HTTPException(status_code=404, detail="Utilizador não encontrado")

    await _log_audit(db, admin["id"], "delete_user", None, {"email": deleted})


class AuditEntry(BaseModel):
    id: int
    admin_id: int | None = None  # NULL means a system event (cron jobs)
    admin_email: str | None = None
    acao: str
    alvo_user_id: int | None = None
    alvo_email: str | None = None
    detalhes: dict | None = None
    criado_em: datetime


class LogResponse(BaseModel):
    service: str
    lines: int
    size_bytes: int
    mtime: datetime | None
    content: str


class TribunalStatus(BaseModel):
    tribunal: str
    db_count: int
    index_estimate: int
    coverage_pct: float
    last_start: int | None = None
    last_run_started_at: datetime | None = None
    last_run_finished_at: datetime | None = None
    last_completed_full_pass_at: datetime | None = None
    cursor_age_min: int | None = None  # mins desde último write
    running_now: bool = False  # heurística: cursor escrito últimos 15 min
    # Breakdown por origem (preenchido só quando há > 1 source para o
    # tribunal — actualmente só o TC). Permite distinguir cobertura DGSI
    # legado vs. fonte oficial tribunalconstitucional.pt.
    source_breakdown: dict[str, int] | None = None
    # PRD backfill US-5.2: stats da run mais recente do spider (vem da
    # tabela crawl_run_stats populada pelo pipeline no close_spider).
    # None quando o spider ainda não correu desde a migration 010.
    last_run_stats: dict | None = None
    # PRD backfill-efficiency Story 1.3: modo actual do spider.
    # "delta"    = cov ≥ 95% + had_full_pass + DELTA_ONLY_ENABLED
    # "backfill" = ainda em backfill clássico (default)
    # Calculado a cada read; pode variar entre requests se o operador
    # mexer no `DELTA_ONLY_ENABLED` env.
    mode: str = "backfill"
    cursor_start: int | None = None  # onde a próxima run começa (depende do mode)
    # Story 3.1: trabalho útil (inserts_new + updates_changed) /
    # scraped, agregado por dia. `pct_util_7d` é a média ponderada
    # dos últimos 7 dias (None se não houve runs). `sparkline_14d`
    # tem 14 entradas (oldest first), `None` para dias sem runs.
    pct_util_7d: float | None = None
    sparkline_14d: list[float | None] = []
    # Story 4.3: watchdog flag re-scan inútil sustained (≥3 runs <10% util).
    rescan_watchdog_flag: bool = False
    rescan_watchdog_since: datetime | None = None
    rescan_watchdog_consecutive: int = 0
    # PRD multi-acórdão FR-G1: ratio rows/unique_proc. > 1.0 indica
    # múltiplas rows por processo (esperado após migration 023 +
    # re-crawl). 1.0 antes da migration (schema colapsava). Lido da
    # MV `mv_rows_per_unique_proc` (refresh via cron 5min).
    rows_per_unique_proc: float | None = None


class CrawlerStatus(BaseModel):
    total_db: int
    total_index_estimate: int
    overall_coverage_pct: float
    tribunais: list[TribunalStatus]
    recent_watchdog_kills_24h: int
    recent_errors_24h: list[str]
    last_overnight_log_mtime: datetime | None
    last_overnight_log_size_bytes: int | None
    # Story 4.4: kill-switch para delta-only. Frontend mostra banner
    # vermelho quando False. Lida directamente da env (a mesma que o
    # crawler usa em base_spider.py).
    delta_only_enabled: bool = True
    # Story 3.3: ritmo de ingestão para o widget de drop alert.
    # `rate_24h`: acórdãos novos nas últimas 24h.
    # `rate_7d_median`: mediana diária dos 7 dias anteriores (não inclui hoje).
    rate_24h: int = 0
    rate_7d_median: int = 0


@router.get("/logs/services", response_model=list[str])
async def list_log_services(
    admin: dict = Depends(require_admin),
) -> list[str]:
    return sorted(LOG_FILES.keys())


@router.get("/logs", response_model=LogResponse)
async def get_logs(
    service: str,
    lines: int = 200,
    admin: dict = Depends(require_admin),
) -> LogResponse:
    if service not in LOG_FILES:
        raise HTTPException(400, f"Serviço inválido. Disponíveis: {sorted(LOG_FILES.keys())}")
    lines = max(1, min(5000, lines))

    path = LOG_FILES[service]
    if not path.exists():
        return LogResponse(
            service=service, lines=0, size_bytes=0, mtime=None,
            content=f"(ficheiro de log {path.name} ainda não existe — o cron pode nunca ter corrido)",
        )

    stat = path.stat()
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            tail = deque(f, maxlen=lines)
        content = "".join(tail)
    except OSError as e:
        raise HTTPException(500, f"Erro a ler log: {e}")

    return LogResponse(
        service=service,
        lines=len(tail),
        size_bytes=stat.st_size,
        mtime=datetime.fromtimestamp(stat.st_mtime),
        content=content,
    )


@router.get("/crawler-status", response_model=CrawlerStatus)
async def crawler_status(
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> CrawlerStatus:
    """Visão geral do estado do crawler: cobertura, runs activas, erros."""
    # Story 5.1: soma universe_size por tribunal (DGSI + tc_official no
    # caso do TC). Fallback ao valor antigo `crawl_cursor.estimated_universe_size`
    # quando a tabela `tribunal_source_universe` ainda não existe (deploy
    # intermédio antes da migration) OU não tem registo para o tribunal
    # (seed parcial). `to_regclass` evita ERROR "relation does not exist".
    has_source_universe = await db.fetchval(
        "SELECT to_regclass('public.tribunal_source_universe') IS NOT NULL"
    )
    if has_source_universe:
        universe_expr = """
            COALESCE(
                (SELECT SUM(universe_size)
                 FROM tribunal_source_universe tsu
                 WHERE tsu.tribunal = cc.tribunal),
                cc.estimated_universe_size
            )::INT
        """
    else:
        universe_expr = "cc.estimated_universe_size"
    rows = await db.fetch(
        f"""
        SELECT
            cc.tribunal,
            COALESCE(c.db_count, 0) AS db_count,
            cc.last_start,
            cc.last_run_started_at,
            cc.last_run_finished_at,
            cc.last_completed_full_pass_at,
            COALESCE(cc.rescan_watchdog_flag, FALSE) AS rescan_watchdog_flag,
            cc.rescan_watchdog_since,
            COALESCE(cc.rescan_watchdog_consecutive, 0) AS rescan_watchdog_consecutive,
            {universe_expr} AS estimated_universe_size,
            EXTRACT(EPOCH FROM (NOW() - cc.updated_at))::int / 60 AS cursor_age_min
        FROM crawl_cursor cc
        LEFT JOIN (
            SELECT tribunal, COUNT(*) AS db_count
            FROM acordaos WHERE removed_at IS NULL GROUP BY tribunal
        ) c ON c.tribunal = cc.tribunal
        ORDER BY cc.tribunal
        """,
    )

    # Breakdown por (tribunal, source) — usado para o TC distinguir DGSI
    # legacy vs. tc_official. Só populamos source_breakdown quando há mais
    # do que uma source para esse tribunal (evita ruído UI nos restantes).
    source_rows = await db.fetch(
        """
        SELECT tribunal, source, COUNT(*) AS cnt
        FROM acordaos WHERE removed_at IS NULL
        GROUP BY tribunal, source
        """,
    )
    by_tribunal: dict[str, dict[str, int]] = {}
    for sr in source_rows:
        by_tribunal.setdefault(sr["tribunal"], {})[sr["source"]] = sr["cnt"]

    # PRD multi-acórdão FR-G1: ratio rows/unique_proc por (tribunal, source).
    # Lemos da MV `mv_rows_per_unique_proc` (refresh cron 5min). Agregamos
    # por tribunal (média dos source ratios pesada por rows). Se a MV
    # ainda não existe (pré-migration 024), ficamos com None.
    rows_per_uniq_by_tribunal: dict[str, float] = {}
    try:
        ratio_rows = await db.fetch(
            "SELECT tribunal, SUM(rows) AS total_rows, "
            "SUM(unique_proc) AS total_unique "
            "FROM mv_rows_per_unique_proc GROUP BY tribunal"
        )
        for rr in ratio_rows:
            if rr["total_unique"]:
                rows_per_uniq_by_tribunal[rr["tribunal"]] = round(
                    rr["total_rows"] / rr["total_unique"], 3
                )
    except Exception:
        pass  # MV ainda não existe — silently skip

    # PRD backfill US-5.2: stats da run mais recente por tribunal.
    # Distingue trabalho útil (inserts_new + updates_changed) de
    # desperdício (updates_noop). Vem da tabela crawl_run_stats
    # populada pelo pipeline no close_spider.
    last_run_rows = await db.fetch(
        """
        SELECT DISTINCT ON (tribunal)
            tribunal, started_at, finished_at,
            inserts_new, updates_changed, updates_noop,
            skipped_url_collision, finish_reason
        FROM crawl_run_stats
        ORDER BY tribunal, started_at DESC
        """,
    )
    last_run_by_tribunal: dict[str, dict] = {}
    for r in last_run_rows:
        last_run_by_tribunal[r["tribunal"]] = {
            "started_at": r["started_at"].isoformat() if r["started_at"] else None,
            "finished_at": r["finished_at"].isoformat() if r["finished_at"] else None,
            "inserts_new": r["inserts_new"],
            "updates_changed": r["updates_changed"],
            "updates_noop": r["updates_noop"],
            "skipped_url_collision": r["skipped_url_collision"],
            "finish_reason": r["finish_reason"],
        }

    # Story 3.1: pct_util por (tribunal, dia) dos últimos 14 dias, vem
    # da MV `mv_crawler_efficiency` (refrescada a cada 5min). Constrói
    # sparkline + média ponderada 7d. Se a MV ainda não foi refrescada,
    # `efficiency_rows` será vazia — campos ficam None/[] sem rebentar.
    # SUM agrega múltiplos spiders por tribunal — relevante para TC que
    # tem `tc_spider` (DGSI legacy) e `tc_official_spider`.
    today = datetime.now(timezone.utc).date()
    try:
        eff_rows = await db.fetch(
            """
            SELECT tribunal, day,
                   SUM(inserts_new)::BIGINT AS inserts_new,
                   SUM(updates_changed)::BIGINT AS updates_changed,
                   SUM(scraped)::BIGINT AS scraped,
                   CASE WHEN SUM(scraped) = 0 THEN NULL
                        ELSE SUM(inserts_new + updates_changed)::FLOAT
                             / SUM(scraped)
                   END AS pct_util
            FROM mv_crawler_efficiency
            WHERE day >= (NOW() AT TIME ZONE 'UTC')::DATE - INTERVAL '14 days'
            GROUP BY tribunal, day
            """,
        )
    except asyncpg.PostgresError:
        # MV ainda não criada (deploy intermédio entre migration e
        # primeiro refresh) — degrade graceful.
        eff_rows = []
    eff_by_tribunal: dict[str, dict] = {}
    for er in eff_rows:
        eff_by_tribunal.setdefault(er["tribunal"], {})[er["day"]] = er

    # PRD backfill-efficiency Story 1.3 — mode é derivado a cada read.
    # Lê env DELTA_ONLY_ENABLED para reflectir kill-switch sem reiniciar.
    delta_enabled = os.environ.get("DELTA_ONLY_ENABLED", "1").strip() != "0"
    try:
        lookback_buffer = int(os.environ.get("DELTA_LOOKBACK_BUFFER", "500"))
    except ValueError:
        lookback_buffer = 500
    DELTA_THRESHOLD = 95.0

    tribunais: list[TribunalStatus] = []
    total_db = 0
    total_index = 0
    for r in rows:
        # `tribunal_source_universe` é authoritative; se row não existe
        # mostramos 0% em vez de pseudo-coverage baseada em estimate stale.
        idx_est = r["estimated_universe_size"] or 0
        db_count = r["db_count"] or 0
        cov = (db_count / idx_est * 100) if idx_est else 0.0
        age = r["cursor_age_min"]
        # Heurística "running now": cursor escrito nos últimos 15 min
        # E não tem last_run_finished_at mais recente que o updated_at.
        running = (
            age is not None and age < 15
            and (r["last_run_finished_at"] is None
                 or r["last_run_started_at"] > r["last_run_finished_at"])
        )
        srcs = by_tribunal.get(r["tribunal"], {})
        source_breakdown = srcs if len(srcs) > 1 else None
        last_run = last_run_by_tribunal.get(r["tribunal"])

        # Story 1.3: derivar mode + cursor_start (espelha a lógica do
        # crawler em togga_crawler/delta_mode_logic.py — duplicação
        # intencional para evitar dep cruzada entre api e crawler).
        last_start = r["last_start"] or 1
        had_full_pass = r["last_completed_full_pass_at"] is not None
        if (
            delta_enabled
            and had_full_pass
            and idx_est > 0
            and cov >= DELTA_THRESHOLD
        ):
            mode = "delta"
            cursor_start = max(0, last_start - lookback_buffer)
        else:
            mode = "backfill"
            cursor_start = last_start

        # Story 3.1: sparkline 14d + média ponderada 7d via função pura.
        sparkline_14d, pct_util_7d = compute_efficiency_metrics(
            eff_by_tribunal.get(r["tribunal"], {}), today
        )

        tribunais.append(TribunalStatus(
            tribunal=r["tribunal"],
            db_count=db_count,
            index_estimate=idx_est,
            coverage_pct=round(cov, 1),
            last_start=r["last_start"],
            last_run_started_at=r["last_run_started_at"],
            last_run_finished_at=r["last_run_finished_at"],
            last_completed_full_pass_at=r["last_completed_full_pass_at"],
            cursor_age_min=int(age) if age is not None else None,
            running_now=running,
            source_breakdown=source_breakdown,
            last_run_stats=last_run,
            mode=mode,
            cursor_start=cursor_start,
            pct_util_7d=pct_util_7d,
            sparkline_14d=sparkline_14d,
            rescan_watchdog_flag=bool(r["rescan_watchdog_flag"]),
            rescan_watchdog_since=r["rescan_watchdog_since"],
            rescan_watchdog_consecutive=int(r["rescan_watchdog_consecutive"] or 0),
            rows_per_unique_proc=rows_per_uniq_by_tribunal.get(r["tribunal"]),
        ))
        total_db += db_count
        total_index += idx_est

    overall = (total_db / total_index * 100) if total_index else 0.0

    # Inspecionar log overnight de hoje para watchdog kills + errors críticos
    today = datetime.utcnow().date().isoformat()
    log_path = Path(f"/host-logs/togga/overnight-{today}.log")
    watchdog_kills = 0
    errors: list[str] = []
    log_mtime = None
    log_size = None
    if log_path.exists():
        stat = log_path.stat()
        log_mtime = datetime.fromtimestamp(stat.st_mtime)
        log_size = stat.st_size
        try:
            with log_path.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if "watchdog:" in line and "SIGTERM" in line:
                        watchdog_kills += 1
                    elif (
                        "ERROR" in line
                        and "ScrapyDeprecationWarning" not in line
                        and "py.warnings" not in line
                    ):
                        errors.append(line.rstrip()[:300])
        except OSError:
            pass
    # Mostrar últimos 20 erros únicos
    seen: set[str] = set()
    unique_errors: list[str] = []
    for e in reversed(errors):
        key = e[:80]
        if key not in seen:
            seen.add(key)
            unique_errors.append(e)
        if len(unique_errors) >= 20:
            break

    delta_only_enabled = (
        os.environ.get("DELTA_ONLY_ENABLED", "1").strip() != "0"
    )

    # Story 3.3: ritmo 24h + mediana 7d para widget de drop alert.
    # Mesma query que `scripts/rate-check.sh` usa para o cron (espelho
    # consistente entre UI e alerta).
    rate_row = await db.fetchrow(
        """
        WITH daily AS (
            SELECT DATE_TRUNC('day', criado_em AT TIME ZONE 'UTC')::DATE AS day,
                   COUNT(*) AS n
            FROM acordaos
            WHERE removed_at IS NULL
              AND criado_em >= NOW() - INTERVAL '8 days'
            GROUP BY 1
        )
        SELECT
            COALESCE((SELECT n FROM daily WHERE day = (NOW() AT TIME ZONE 'UTC')::DATE), 0) AS rate_24h,
            COALESCE((
                SELECT percentile_disc(0.5) WITHIN GROUP (ORDER BY n)
                FROM daily
                WHERE day < (NOW() AT TIME ZONE 'UTC')::DATE
            )::int, 0) AS rate_7d_median
        """,
    )

    return CrawlerStatus(
        total_db=total_db,
        total_index_estimate=total_index,
        overall_coverage_pct=round(overall, 1),
        tribunais=tribunais,
        recent_watchdog_kills_24h=watchdog_kills,
        recent_errors_24h=unique_errors,
        last_overnight_log_mtime=log_mtime,
        last_overnight_log_size_bytes=log_size,
        delta_only_enabled=delta_only_enabled,
        rate_24h=int(rate_row["rate_24h"]) if rate_row else 0,
        rate_7d_median=int(rate_row["rate_7d_median"]) if rate_row else 0,
    )


class EtaMilestone(BaseModel):
    pct: int
    eta_date: date | None = None
    days_remaining: int | None = None
    rate_used: str  # "3d" | "7d" | "14d" | "insufficient_data"
    target_count: int
    reached: bool


class CoverageEta(BaseModel):
    current_count: int
    total_universe: int
    current_coverage_pct: float
    rate_3d: float | None = None
    rate_7d: float | None = None
    rate_14d: float | None = None
    milestones: list[EtaMilestone]


@router.get("/crawler/eta", response_model=CoverageEta)
async def crawler_eta(
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> CoverageEta:
    """Story 3.2: ETA para 50/80/100% de cobertura.

    Universe agora soma `tribunal_source_universe` (Story 5.1) — TC oficial
    incluído. Rates calculados em rolling windows com `criado_em` em UTC
    para evitar offsets vs Python.
    """
    has_source_universe = await db.fetchval(
        "SELECT to_regclass('public.tribunal_source_universe') IS NOT NULL"
    )
    if has_source_universe:
        universe = await db.fetchval(
            "SELECT COALESCE(SUM(universe_size), 0)::INT FROM tribunal_source_universe"
        )
    else:
        universe = await db.fetchval(
            "SELECT COALESCE(SUM(estimated_universe_size), 0)::INT FROM crawl_cursor "
            "WHERE estimated_universe_size IS NOT NULL"
        )

    current = await db.fetchval(
        "SELECT COUNT(*) FROM acordaos WHERE removed_at IS NULL"
    ) or 0

    # Rates: novos/dia ponderado por janela. SQL devolve total/janela
    # como float para aritmética limpa em Python.
    rate_row = await db.fetchrow(
        """
        SELECT
            COUNT(*) FILTER (
                WHERE criado_em >= NOW() - INTERVAL '3 days'
            )::FLOAT / 3.0 AS rate_3d,
            COUNT(*) FILTER (
                WHERE criado_em >= NOW() - INTERVAL '7 days'
            )::FLOAT / 7.0 AS rate_7d,
            COUNT(*) FILTER (
                WHERE criado_em >= NOW() - INTERVAL '14 days'
            )::FLOAT / 14.0 AS rate_14d
        FROM acordaos
        WHERE removed_at IS NULL
          AND criado_em >= NOW() - INTERVAL '14 days'
        """,
    )

    today = datetime.now(timezone.utc).date()
    milestones = compute_eta(
        current_count=current,
        total_universe=universe or 0,
        rate_3d=rate_row["rate_3d"] if rate_row else None,
        rate_7d=rate_row["rate_7d"] if rate_row else None,
        rate_14d=rate_row["rate_14d"] if rate_row else None,
        today=today,
    )

    cov = (current / universe * 100) if universe else 0.0
    return CoverageEta(
        current_count=current,
        total_universe=universe or 0,
        current_coverage_pct=round(cov, 1),
        rate_3d=rate_row["rate_3d"] if rate_row else None,
        rate_7d=rate_row["rate_7d"] if rate_row else None,
        rate_14d=rate_row["rate_14d"] if rate_row else None,
        milestones=[EtaMilestone(**m.__dict__) for m in milestones],
    )


@router.post("/crawler/{tribunal}/dismiss-watchdog")
async def dismiss_rescan_watchdog(
    tribunal: str,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Story 4.3: operador dismissa o watchdog após investigar.

    Reseta flag, since e consecutive. Próxima execução do detector pode
    re-flagar se a condição persistir.
    """
    code = tribunal.upper()
    row = await db.fetchrow(
        """
        UPDATE crawl_cursor
        SET rescan_watchdog_flag = FALSE,
            rescan_watchdog_since = NULL,
            rescan_watchdog_consecutive = 0,
            updated_at = NOW()
        WHERE tribunal = $1
        RETURNING tribunal
        """,
        code,
    )
    if not row:
        raise HTTPException(404, f"tribunal {code} não encontrado")
    return {"dismissed": code}


class Freshness(BaseModel):
    p50_hours: float | None = None
    p95_hours: float | None = None
    p99_hours: float | None = None
    sample_size: int = 0
    window_days: int = 7


@router.get("/crawler/freshness", response_model=Freshness)
async def crawler_freshness(
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> Freshness:
    """Story 3.4: percentis de `ingestion_lag_seconds` últimos 7 dias.

    Só conta items com lag registado (delta mode). NFR-1: target p95 < 24h.
    """
    row = await db.fetchrow(
        """
        SELECT
            COUNT(*) AS n,
            PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY ingestion_lag_seconds) AS p50,
            PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY ingestion_lag_seconds) AS p95,
            PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY ingestion_lag_seconds) AS p99
        FROM acordaos
        WHERE criado_em >= NOW() - INTERVAL '7 days'
          AND ingestion_lag_seconds IS NOT NULL
        """,
    )
    n = int(row["n"]) if row and row["n"] else 0
    if n == 0:
        return Freshness()
    return Freshness(
        p50_hours=round(float(row["p50"]) / 3600.0, 1),
        p95_hours=round(float(row["p95"]) / 3600.0, 1),
        p99_hours=round(float(row["p99"]) / 3600.0, 1),
        sample_size=n,
    )


class MonthlyRescanStatus(BaseModel):
    last_run_at: datetime | None = None
    duration_sec: int | None = None
    inserts_recovered: int | None = None
    changed_flagged: int | None = None


@router.get("/crawler/monthly-rescan-status", response_model=MonthlyRescanStatus)
async def monthly_rescan_status(
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> MonthlyRescanStatus:
    """Story 4.5: dados do último run do monthly-full-rescan."""
    row = await db.fetchrow(
        """
        SELECT criado_em, detalhes
        FROM admin_audit_log
        WHERE acao = 'system_monthly_rescan'
        ORDER BY criado_em DESC
        LIMIT 1
        """,
    )
    if not row:
        return MonthlyRescanStatus()
    raw = row["detalhes"]
    if isinstance(raw, str):
        try:
            detalhes = json.loads(raw)
        except (ValueError, TypeError):
            detalhes = {}
    else:
        detalhes = raw or {}
    return MonthlyRescanStatus(
        last_run_at=row["criado_em"],
        duration_sec=detalhes.get("duration_sec"),
        inserts_recovered=detalhes.get("inserts_recovered"),
        changed_flagged=detalhes.get("changed_flagged"),
    )


@router.get("/audit", response_model=list[AuditEntry])
async def list_audit(
    limit: int = 100,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
) -> list[AuditEntry]:
    limit = max(1, min(500, limit))
    rows = await db.fetch(
        """
        SELECT a.id, a.admin_id, a.acao, a.alvo_user_id, a.detalhes, a.criado_em,
               admin_u.email AS admin_email,
               alvo_u.email AS alvo_email
        FROM admin_audit_log a
        LEFT JOIN utilizadores admin_u ON admin_u.id = a.admin_id
        LEFT JOIN utilizadores alvo_u ON alvo_u.id = a.alvo_user_id
        ORDER BY a.criado_em DESC
        LIMIT $1
        """,
        limit,
    )
    import json
    out = []
    for r in rows:
        d = dict(r)
        det = d.get("detalhes")
        if isinstance(det, str):
            try:
                d["detalhes"] = json.loads(det)
            except Exception:
                d["detalhes"] = None
        out.append(AuditEntry(**d))
    return out


# -----------------------------------------------------------------
# Takedown — soft-delete de um acórdão (Story 11.7)
# -----------------------------------------------------------------

class TakedownRequest(BaseModel):
    reason: str


@router.post("/acordaos/{acordao_id}/takedown", status_code=204)
async def takedown_acordao(
    acordao_id: int,
    body: TakedownRequest,
    admin: dict = Depends(require_admin),
    db: asyncpg.Pool = Depends(get_db),
    meili=Depends(get_meili),
) -> None:
    """Soft-delete de um acórdão por pedido de takedown.

    Marca a row como removida (via removed_at + removed_reason),
    apaga o documento do índice Meilisearch (best-effort), e regista
    em admin_audit_log. A row física fica preservada para auditoria.
    """
    row = await db.fetchrow(
        "SELECT processo, tribunal FROM acordaos WHERE id = $1 AND removed_at IS NULL",
        acordao_id,
    )
    if row is None:
        raise HTTPException(404, "Acórdão não encontrado ou já removido")

    await db.execute(
        "UPDATE acordaos SET removed_at = NOW(), removed_reason = $2 WHERE id = $1",
        acordao_id, body.reason,
    )

    # Best-effort delete do índice Meili. Falha aqui não rebenta o
    # takedown — a próxima run do index_meilisearch vai filtrar
    # removed_at IS NULL e converger.
    try:
        meili.index("acordaos").delete_document(str(acordao_id))
    except Exception:
        pass

    import json
    await db.execute(
        "INSERT INTO admin_audit_log (admin_id, acao, detalhes) "
        "VALUES ($1, 'takedown_acordao', $2::jsonb)",
        admin["id"],
        json.dumps({
            "acordao_id": acordao_id,
            "tribunal": row["tribunal"],
            "processo": row["processo"],
            "reason": body.reason,
        }),
    )
