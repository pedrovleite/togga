import secrets
from datetime import datetime, timedelta, timezone

import asyncpg
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


async def create_session(
    db: asyncpg.Pool,
    user_id: int,
    expiry_days: int = 30,
) -> str:
    """Create a new session token for a user, replacing any existing session."""
    token = secrets.token_urlsafe(48)
    expiry = datetime.now(timezone.utc) + timedelta(days=expiry_days)

    await db.execute(
        """
        INSERT INTO sessoes (utilizador_id, token, expira_em)
        VALUES ($1, $2, $3)
        ON CONFLICT (utilizador_id) DO UPDATE
        SET token = EXCLUDED.token, expira_em = EXCLUDED.expira_em
        """,
        user_id,
        token,
        expiry,
    )

    return token


async def verify_session(db: asyncpg.Pool, token: str) -> dict | None:
    """Verify a session token and return the associated user, or None."""
    row = await db.fetchrow(
        """
        SELECT u.id, u.email, u.nome, u.plano, u.plano_ativo_ate,
               u.stripe_customer_id, u.criado_em
        FROM sessoes s
        JOIN utilizadores u ON u.id = s.utilizador_id
        WHERE s.token = $1
          AND s.expira_em > NOW()
        """,
        token,
    )

    if row is None:
        return None

    return dict(row)
