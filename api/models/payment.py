from pydantic import BaseModel


class CheckoutRequest(BaseModel):
    """Request body for creating a Stripe Checkout Session."""

    plano: str  # "mensal" or "anual"


class CheckoutResponse(BaseModel):
    """Response containing the Stripe Checkout URL."""

    checkout_url: str
