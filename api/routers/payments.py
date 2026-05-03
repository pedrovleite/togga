import stripe
from fastapi import APIRouter, Depends, Header, HTTPException, Request

from config import settings
from dependencies import get_db, require_auth
from models.payment import CheckoutRequest, CheckoutResponse
from services.payment_service import activate_pro, create_checkout, downgrade_to_free

router = APIRouter()


@router.post("/checkout", response_model=CheckoutResponse)
async def checkout(
    body: CheckoutRequest,
    user: dict = Depends(require_auth),
    db=Depends(get_db),
) -> CheckoutResponse:
    """Create a Stripe Checkout Session for Pro subscription."""
    if settings.beta_mode:
        raise HTTPException(
            status_code=503,
            detail="Subscrições indisponíveis durante o beta privado",
        )

    if body.plano not in ("mensal", "anual"):
        raise HTTPException(status_code=400, detail="Plano inválido")

    price_id = (
        settings.stripe_price_mensal
        if body.plano == "mensal"
        else settings.stripe_price_anual
    )

    url = await create_checkout(
        db=db,
        user_id=user["id"],
        email=user["email"],
        price_id=price_id,
        success_url=f"{settings.frontend_url}/pro/sucesso",
        cancel_url=f"{settings.frontend_url}/pro/cancelado",
    )

    return CheckoutResponse(checkout_url=url)


@router.post("/webhook", status_code=200)
async def webhook(
    request: Request,
    stripe_signature: str = Header(alias="stripe-signature"),
    db=Depends(get_db),
) -> dict:
    """Handle Stripe webhook events."""
    body = await request.body()

    try:
        event = stripe.Webhook.construct_event(
            payload=body,
            sig_header=stripe_signature,
            secret=settings.stripe_webhook_secret,
        )
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Assinatura inválida")
    except ValueError:
        raise HTTPException(status_code=400, detail="Payload inválido")

    event_type = event["type"]

    if event_type == "checkout.session.completed":
        session = event["data"]["object"]
        customer_id = session.get("customer")
        subscription_id = session.get("subscription")

        if customer_id and subscription_id:
            await activate_pro(db, stripe_customer_id=customer_id)

    elif event_type == "invoice.paid":
        invoice = event["data"]["object"]
        customer_id = invoice.get("customer")
        if customer_id:
            await activate_pro(db, stripe_customer_id=customer_id)

    elif event_type == "invoice.payment_failed":
        # Log but do not immediately downgrade; Stripe retries
        pass

    elif event_type == "customer.subscription.deleted":
        subscription = event["data"]["object"]
        customer_id = subscription.get("customer")
        if customer_id:
            await downgrade_to_free(db, stripe_customer_id=customer_id)

    return {"received": True}


@router.post("/cancel", status_code=200)
async def cancel_subscription(
    user: dict = Depends(require_auth),
    db=Depends(get_db),
) -> dict:
    """Cancel the user's Stripe subscription at period end."""
    stripe.api_key = settings.stripe_secret_key

    customer_id = user.get("stripe_customer_id")
    if not customer_id:
        raise HTTPException(status_code=400, detail="Sem subscrição ativa")

    # Find active subscription
    subscriptions = stripe.Subscription.list(customer=customer_id, status="active")

    if not subscriptions.data:
        raise HTTPException(status_code=400, detail="Sem subscrição ativa")

    sub = subscriptions.data[0]
    stripe.Subscription.modify(sub.id, cancel_at_period_end=True)

    return {"message": "Subscrição será cancelada no fim do período atual"}
