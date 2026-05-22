from datetime import date, datetime

from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    """Request body for user registration."""

    email: EmailStr
    nome: str
    password: str


class UserLogin(BaseModel):
    """Request body for login."""

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """User data returned to the client (no sensitive fields)."""

    id: int
    email: str
    nome: str
    plano: str
    plano_ativo_ate: date | datetime | None = None
    is_admin: bool = False
    digest_hora: int = 8
    email_verified: bool = False


class DigestHoraUpdate(BaseModel):
    """PATCH body for updating user's daily digest hour."""

    digest_hora: int  # 0-23 Europe/Lisbon


class VerifyEmailRequest(BaseModel):
    """POST body for /api/auth/verify-email."""

    token: str


class UserProfile(BaseModel):
    """Extended user profile."""

    id: int
    email: str
    nome: str
    plano: str
    plano_ativo_ate: date | datetime | None = None
    criado_em: datetime | None = None
    total_pesquisas_guardadas: int = 0
    total_notas: int = 0
    total_colecoes: int = 0
