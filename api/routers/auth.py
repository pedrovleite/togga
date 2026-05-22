import secrets
from datetime import date, datetime, timedelta

import asyncpg
import redis.asyncio as aioredis
import resend
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr

from config import settings
from dependencies import get_current_user, get_db, get_redis, require_auth
from models.user import DigestHoraUpdate, UserCreate, UserLogin, UserResponse, VerifyEmailRequest
from services.auth_service import hash_password, verify_password

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    body: UserCreate,
    response: Response,
    db: asyncpg.Pool = Depends(get_db),
) -> UserResponse:
    """Register a new user.

    Signup público está aberto mesmo em beta_mode — beta restringe apenas
    checkout Pro (payments.py). Free tier funcional para qualquer user
    novo.
    """
    # Check if email already exists
    existing = await db.fetchval(
        "SELECT id FROM utilizadores WHERE email = $1",
        body.email.lower(),
    )
    if existing:
        raise HTTPException(status_code=409, detail="Este email já está registado")

    hashed = hash_password(body.password)

    row = await db.fetchrow(
        """
        INSERT INTO utilizadores (email, nome, password_hash, plano)
        VALUES ($1, $2, $3, 'free')
        RETURNING id, email, nome, plano, plano_ativo_ate, is_admin,
                  criado_em, email_verified_em
        """,
        body.email.lower(),
        body.nome,
        hashed,
    )

    # FR-D: send welcome+verify email. Errors aqui são logged mas não
    # bloqueiam o registo (user pode pedir re-send via UI banner).
    try:
        verify_token = await _create_verification_token(db, row["id"])
        _send_welcome_email(row["email"], row["nome"], verify_token)
    except Exception as e:
        import logging
        logging.getLogger(__name__).exception("Welcome email failed: %s", e)

    # Create session
    token = secrets.token_urlsafe(48)
    expiry = datetime.utcnow() + timedelta(days=settings.session_expiry_days)

    await db.execute(
        """
        INSERT INTO sessoes (utilizador_id, token, expira_em)
        VALUES ($1, $2, $3)
        ON CONFLICT (utilizador_id) DO UPDATE
        SET token = EXCLUDED.token, expira_em = EXCLUDED.expira_em
        """,
        row["id"],
        token,
        expiry,
    )

    # Update ultimo_login_em — sobrevive a logout (que apaga session).
    await db.execute(
        "UPDATE utilizadores SET ultimo_login_em = NOW() WHERE id = $1",
        row["id"],
    )

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=settings.environment != "development",
        samesite="lax",
        max_age=settings.session_expiry_days * 86400,
        path="/",
    )

    return UserResponse(
        id=row["id"],
        email=row["email"],
        nome=row["nome"],
        plano=row["plano"],
        plano_ativo_ate=row["plano_ativo_ate"],
        is_admin=row["is_admin"],
        email_verified=row["email_verified_em"] is not None,
    )


@router.post("/login", response_model=UserResponse)
async def login(
    body: UserLogin,
    response: Response,
    db: asyncpg.Pool = Depends(get_db),
) -> UserResponse:
    """Login with email and password."""
    row = await db.fetchrow(
        """
        SELECT id, email, nome, password_hash, plano, plano_ativo_ate,
               is_admin, email_verified_em
        FROM utilizadores
        WHERE email = $1
        """,
        body.email.lower(),
    )

    if row is None or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Email ou password incorretos")

    # Create / overwrite session (single active session)
    token = secrets.token_urlsafe(48)
    expiry = datetime.utcnow() + timedelta(days=settings.session_expiry_days)

    await db.execute(
        """
        INSERT INTO sessoes (utilizador_id, token, expira_em)
        VALUES ($1, $2, $3)
        ON CONFLICT (utilizador_id) DO UPDATE
        SET token = EXCLUDED.token, expira_em = EXCLUDED.expira_em
        """,
        row["id"],
        token,
        expiry,
    )

    # Update ultimo_login_em — sobrevive a logout (que apaga session).
    await db.execute(
        "UPDATE utilizadores SET ultimo_login_em = NOW() WHERE id = $1",
        row["id"],
    )

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=settings.environment != "development",
        samesite="lax",
        max_age=settings.session_expiry_days * 86400,
        path="/",
    )

    return UserResponse(
        id=row["id"],
        email=row["email"],
        nome=row["nome"],
        plano=row["plano"],
        plano_ativo_ate=row["plano_ativo_ate"],
        is_admin=row["is_admin"],
        email_verified=row["email_verified_em"] is not None,
    )


@router.post("/logout", status_code=204)
async def logout(
    response: Response,
    user: dict | None = Depends(get_current_user),
    db: asyncpg.Pool = Depends(get_db),
) -> None:
    """Delete session and clear cookie."""
    if user is not None:
        await db.execute(
            "DELETE FROM sessoes WHERE utilizador_id = $1",
            user["id"],
        )

    response.delete_cookie("session_token", path="/")


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


@router.post("/forgot-password", status_code=200)
async def forgot_password(
    body: ForgotPasswordRequest,
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Send a password reset email if the account exists."""
    row = await db.fetchrow(
        "SELECT id, email, nome FROM utilizadores WHERE email = $1",
        body.email.lower(),
    )

    # Always return success to avoid email enumeration
    if row is None:
        return {"message": "Se o email existir, receberá um link de recuperação"}

    token = secrets.token_urlsafe(48)
    expiry = datetime.utcnow() + timedelta(hours=1)

    await db.execute(
        """
        INSERT INTO password_resets (utilizador_id, token, expira_em)
        VALUES ($1, $2, $3)
        """,
        row["id"],
        token,
        expiry,
    )

    # Send email via Resend
    if settings.resend_api_key:
        resend.api_key = settings.resend_api_key
        reset_url = f"{settings.frontend_url}/auth/reset-password?token={token}"

        resend.Emails.send(
            {
                "from": settings.email_from,
                "to": [row["email"]],
                "subject": "Togga — Recuperar password",
                "html": (
                    f"<p>Olá {row['nome']},</p>"
                    f"<p>Clique no link para redefinir a sua password:</p>"
                    f'<p><a href="{reset_url}">{reset_url}</a></p>'
                    f"<p>Este link expira em 1 hora.</p>"
                    f"<p>— Togga</p>"
                ),
            }
        )

    return {"message": "Se o email existir, receberá um link de recuperação"}


class ResetPasswordRequest(BaseModel):
    token: str
    password: str


@router.post("/reset-password", status_code=200)
async def reset_password(
    body: ResetPasswordRequest,
    db: asyncpg.Pool = Depends(get_db),
) -> dict:
    """Reset password using a valid token."""
    row = await db.fetchrow(
        """
        SELECT pr.utilizador_id
        FROM password_resets pr
        WHERE pr.token = $1 AND pr.expira_em > NOW() AND pr.usado = FALSE
        """,
        body.token,
    )

    if row is None:
        raise HTTPException(status_code=400, detail="Token inválido ou expirado")

    hashed = hash_password(body.password)

    async with db.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                "UPDATE utilizadores SET password_hash = $1 WHERE id = $2",
                hashed,
                row["utilizador_id"],
            )
            await conn.execute(
                "UPDATE password_resets SET usado = TRUE WHERE token = $1",
                body.token,
            )
            # Invalidate existing sessions
            await conn.execute(
                "DELETE FROM sessoes WHERE utilizador_id = $1",
                row["utilizador_id"],
            )

    return {"message": "Password atualizada com sucesso"}


@router.get("/me", response_model=UserResponse)
async def me(user: dict = Depends(require_auth)) -> UserResponse:
    """Return the current authenticated user.

    Frontend contract (consumed by `useAuthMe()` hook):
        - 401 → anonymous (no session or expired)
        - 200 with `plano: "free"` + `is_admin: false` → Free user
        - 200 with `plano: "pro"`  + `plano_ativo_ate` future → Pro user
        - 200 with `is_admin: true` (regardless of `plano`) → Admin

    Admin is a flag, not a value of `plano`, because internal admin
    permission is orthogonal to the billing tier.
    """
    return UserResponse(
        id=user["id"],
        email=user["email"],
        nome=user["nome"],
        plano=user["plano"],
        plano_ativo_ate=user.get("plano_ativo_ate"),
        is_admin=user.get("is_admin", False),
        digest_hora=user.get("digest_hora", 8),
        email_verified=user.get("email_verified_em") is not None,
    )


@router.patch("/me/digest-hora", response_model=UserResponse)
async def update_digest_hora(
    body: DigestHoraUpdate,
    user: dict = Depends(require_auth),
    db=Depends(get_db),
) -> UserResponse:
    """Update the user's daily digest hour (0-23 Europe/Lisbon).

    Used by `/alertas` UI dropdown. Validated via CHECK constraint
    no DB schema (migration 025) — passes through if hora válida.
    """
    if not (0 <= body.digest_hora <= 23):
        raise HTTPException(
            status_code=400,
            detail="digest_hora deve estar entre 0 e 23",
        )
    await db.execute(
        "UPDATE utilizadores SET digest_hora = $1 WHERE id = $2",
        body.digest_hora,
        user["id"],
    )
    return UserResponse(
        id=user["id"],
        email=user["email"],
        nome=user["nome"],
        plano=user["plano"],
        plano_ativo_ate=user.get("plano_ativo_ate"),
        is_admin=user.get("is_admin", False),
        digest_hora=body.digest_hora,
        email_verified=user.get("email_verified_em") is not None,
    )


async def _create_verification_token(db, user_id: int) -> str:
    """Create a 24h verification token. Returns the token string."""
    token = secrets.token_urlsafe(48)
    expiry = datetime.utcnow() + timedelta(hours=24)
    await db.execute(
        """
        INSERT INTO email_verifications (utilizador_id, token, expira_em)
        VALUES ($1, $2, $3)
        """,
        user_id,
        token,
        expiry,
    )
    return token


def _send_welcome_email(email: str, nome: str, token: str) -> bool:
    """Send welcome+verify email. Returns True if sent."""
    if not settings.resend_api_key:
        return False
    resend.api_key = settings.resend_api_key
    verify_url = f"{settings.frontend_url}/auth/verify-email?token={token}"
    resend.Emails.send(
        {
            "from": settings.email_from,
            "to": [email],
            "subject": "Bem-vindo à Togga",
            "html": (
                f"<h2>Bem-vindo à Togga, {nome}!</h2>"
                f"<p>Obrigado por te juntares.</p>"
                f"<p><strong>Verifica o teu email</strong> para desbloquear "
                f"alertas e outras funcionalidades:</p>"
                f'<p><a href="{verify_url}" style="background:#111;color:#fff;'
                f'padding:10px 16px;text-decoration:none;border-radius:6px;">'
                f"Verificar email</a></p>"
                f'<p style="color:#888;font-size:12px;">Ou cola este link no '
                f'browser: {verify_url}</p>'
                f"<p>O link expira em 24 horas.</p>"
                f"<hr/>"
                f"<p>Começa por pesquisar jurisprudência em "
                f'<a href="{settings.frontend_url}">togga.pt</a>.</p>'
                f"<p>— Togga</p>"
                f'<p style="color:#888;font-size:11px;margin-top:24px;">'
                f'<a href="{settings.frontend_url}/privacidade" style="color:#888;">Política de Privacidade</a>'
                f"  ·  "
                f'<a href="{settings.frontend_url}/termos" style="color:#888;">Termos</a>'
                f"</p>"
            ),
        }
    )
    return True


@router.post("/verify-email", response_model=UserResponse)
async def verify_email(
    body: VerifyEmailRequest,
    db: asyncpg.Pool = Depends(get_db),
) -> UserResponse:
    """Verify email via token (24h validity). Idempotente — chamadas
    múltiplas com token válido mantêm email_verified_em da primeira call."""
    token_row = await db.fetchrow(
        """
        UPDATE email_verifications
        SET usado_em = NOW()
        WHERE token = $1
          AND usado_em IS NULL
          AND expira_em > NOW()
        RETURNING utilizador_id
        """,
        body.token,
    )
    if not token_row:
        raise HTTPException(
            status_code=400,
            detail="Token inválido ou expirado",
        )

    user_row = await db.fetchrow(
        """
        UPDATE utilizadores
        SET email_verified_em = COALESCE(email_verified_em, NOW())
        WHERE id = $1
        RETURNING id, email, nome, plano, plano_ativo_ate, is_admin,
                  digest_hora, email_verified_em
        """,
        token_row["utilizador_id"],
    )

    return UserResponse(
        id=user_row["id"],
        email=user_row["email"],
        nome=user_row["nome"],
        plano=user_row["plano"],
        plano_ativo_ate=user_row["plano_ativo_ate"],
        is_admin=user_row["is_admin"],
        digest_hora=user_row["digest_hora"],
        email_verified=user_row["email_verified_em"] is not None,
    )


@router.post("/resend-verification", status_code=200)
async def resend_verification(
    user: dict = Depends(require_auth),
    db: asyncpg.Pool = Depends(get_db),
    redis_client: aioredis.Redis = Depends(get_redis),
) -> dict:
    """Re-send verification email. Rate limited: 1/5min, max 5/dia.

    Skip se user já está verified (idempotente, returns OK).
    """
    if user.get("email_verified_em") is not None:
        return {"message": "Email já verificado"}

    # Rate limit: 1 / 5min
    minute_key = f"verify:resend:{user['id']}:5min"
    if await redis_client.get(minute_key):
        raise HTTPException(
            status_code=429,
            detail="Aguarda 5 minutos antes de pedir novo email",
        )

    # Daily cap: 5
    today = date.today().isoformat()
    day_key = f"verify:resend:{user['id']}:{today}"
    day_count = await redis_client.incr(day_key)
    if day_count == 1:
        await redis_client.expire(day_key, 86400)
    if day_count > 5:
        raise HTTPException(
            status_code=429,
            detail="Limite diário de re-envios atingido (5)",
        )
    await redis_client.set(minute_key, 1, ex=300)

    token = await _create_verification_token(db, user["id"])
    _send_welcome_email(user["email"], user["nome"], token)

    return {"message": "Email de verificação enviado"}
