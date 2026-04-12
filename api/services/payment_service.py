from datetime import datetime, timedelta, timezone

import asyncpg
import stripe

from config import settings


async def create_checkout(
    db: asyncpg.Pool,
    user_id: int,
    email: str,
    price_id: str,
    success_url: str,
    cancel_url: str,
) -> str:
    """Create a Stripe Checkout Session and return the URL."""
    stripe.api_key = settings.stripe_secret_key

    # Check if user already has a Stripe customer ID
    customer_id = await db.fetchval(
        "SELECT stripe_customer_id FROM utilizadores WHERE id = $1",
        user_id,
    )

    if not customer_id:
        customer = stripe.Customer.create(
            email=email,
            metadata={"togga_user_id": str(user_id)},
        )
        customer_id = customer.id

        await db.execute(
            "UPDATE utilizadores SET stripe_customer_id = $1 WHERE id = $2",
            customer_id,
            user_id,
        )

    session = stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=cancel_url,
        metadata={"togga_user_id": str(user_id)},
    )

    return session.url


async def activate_pro(
    db: asyncpg.Pool,
    stripe_customer_id: str,
) -> None:
    """Activate Pro plan for a user identified by their Stripe customer ID."""
    # Default to 31 days; the webhook for invoice.paid refreshes this
    expiry = datetime.now(timezone.utc) + timedelta(days=31)

    await db.execute(
        """
        UPDATE utilizadores
        SET plano = 'pro', plano_ativo_ate = $1
        WHERE stripe_customer_id = $2
        """,
        expiry,
        stripe_customer_id,
    )


async def downgrade_to_free(
    db: asyncpg.Pool,
    stripe_customer_id: str,
) -> None:
    """Downgrade a user back to the free plan."""
    await db.execute(
        """
        UPDATE utilizadores
        SET plano = 'free', plano_ativo_ate = NULL
        WHERE stripe_customer_id = $1
        """,
        stripe_customer_id,
    )
