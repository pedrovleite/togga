from datetime import date, datetime

import asyncpg
import redis.asyncio as aioredis
from fastapi import Cookie, Depends, HTTPException, Request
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
               u.stripe_customer_id, u.criado_em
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
