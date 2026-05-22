from datetime import date, datetime, timezone

import asyncpg
import redis.asyncio as aioredis
from fastapi import Cookie, Depends, HTTPException, Request

DAILY_SEARCH_LIMIT = 3
DAILY_SEARCH_LIMIT_UNVERIFIED = 1
from meilisearch import Client as MeiliClient


async def get_db(request: Request) -> asyncpg.Pool:
    return request.app.state.db


async def get_redis(request: Request) -> aioredis.Redis:
    return request.app.state.redis


async def get_meili(request: Request) -> MeiliClient:
    return request.app.state.meili


async def get_current_user(
    request: Request,
    session_token: str | None = Cookie(default=None),
) -> dict | None:
    """Return the current user dict or None if not authenticated."""
    if not session_token:
        return None

    pool: asyncpg.Pool = request.app.state.db
    row = await pool.fetchrow(
        """
        SELECT u.id, u.email, u.nome, u.plano, u.plano_ativo_ate,
               u.stripe_customer_id, u.is_admin, u.criado_em,
               u.digest_hora, u.email_verified_em
        FROM sessoes s
        JOIN utilizadores u ON u.id = s.utilizador_id
        WHERE s.token = $1
          AND s.expira_em > NOW()
        """,
        session_token,
    )
    if row is None:
        return None

    return dict(row)


async def require_auth(
    user: dict | None = Depends(get_current_user),
) -> dict:
    """Require an authenticated user; raises 401 otherwise."""
    if user is None:
        raise HTTPException(status_code=401, detail="Autenticação necessária")
    return user


async def require_admin(
    user: dict = Depends(require_auth),
) -> dict:
    """Require an authenticated admin user; raises 403 otherwise."""
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Acesso restrito a administradores")
    return user


async def require_pro(
    user: dict = Depends(require_auth),
) -> dict:
    """Require an authenticated Pro user; raises 403 otherwise."""
    if user.get("plano") != "pro":
        raise HTTPException(
            status_code=403,
            detail="Esta funcionalidade requer uma subscrição Pro",
        )

    plano_ativo_ate = user.get("plano_ativo_ate")
    if plano_ativo_ate is None:
        raise HTTPException(
            status_code=403,
            detail="Esta funcionalidade requer uma subscrição Pro",
        )

    # Handle both date and datetime
    if isinstance(plano_ativo_ate, datetime):
        expiry_date = plano_ativo_ate.date()
    elif isinstance(plano_ativo_ate, date):
        expiry_date = plano_ativo_ate
    else:
        raise HTTPException(
            status_code=403,
            detail="Esta funcionalidade requer uma subscrição Pro",
        )

    if expiry_date < date.today():
        raise HTTPException(
            status_code=403,
            detail="A sua subscrição Pro expirou",
        )

    return user


async def check_search_rate_limit(
    request: Request,
    user: dict | None = Depends(get_current_user),
) -> None:
    """Check daily search limit. Pro users bypass. Free/anon get 10/day."""
    # Pro users with active plan: no limit
    if user and user.get("plano") == "pro":
        plano_ate = user.get("plano_ativo_ate")
        if plano_ate:
            expiry = plano_ate if isinstance(plano_ate, date) else plano_ate.date()
            if expiry >= date.today():
                return

    redis_client: aioredis.Redis = request.app.state.redis
    today = date.today().isoformat()

    if user:
        key = f"rate:search:{user['id']}:{today}"
    else:
        ip = request.client.host if request.client else "unknown"
        key = f"rate:search:ip:{ip}:{today}"

    count = await redis_client.incr(key)
    if count == 1:
        await redis_client.expire(key, 86400)

    # FR-F2: lower limit for unverified users (force email verification
    # to unlock full free tier). Verified free: 3/day; unverified: 1/day.
    is_verified = user is not None and user.get("email_verified_em") is not None
    limit = DAILY_SEARCH_LIMIT if (user is None or is_verified) else DAILY_SEARCH_LIMIT_UNVERIFIED

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail={
                "message": "Limite de pesquisas diárias atingido",
                "limite": limit,
                "restantes": 0,
                "upgrade_url": "/pro",
                "verify_email": user is not None and not is_verified,
            },
        )
