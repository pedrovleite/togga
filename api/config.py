from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://togga:togga@localhost:5432/togga"

    # Meilisearch
    meilisearch_url: str = "http://localhost:7700"
    meili_master_key: str = ""

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_mensal: str = ""
    stripe_price_anual: str = ""

    # Email (Resend)
    resend_api_key: str = ""
    email_from: str = "Togga <noreply@togga.pt>"

    # Sessions
    session_expiry_days: int = 30

    # App
    api_port: int = 8000
    frontend_url: str = "http://localhost:3000"
    environment: str = "development"

    # Beta mode: blocks public registration and Stripe checkout.
    # Admins can still create users via /admin.
    beta_mode: bool = False

    model_config = {
        "env_file": ("../.env", ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
