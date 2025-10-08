from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import Dict, Any
import stripe
from app.db.session import get_db
from app.schemas.user import PlanList, PaymentIntentRequest, PaymentIntentResponse
from app.crud.user import update_user_subscription, update_user_stripe_customer_id
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import User

router = APIRouter(prefix="/billing", tags=["billing"])

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


@router.get("/plans", response_model=PlanList)
async def get_subscription_plans():
    """Return available subscription plans."""
    plans = PlanList(
        plans=[
            {
                "id": "free",
                "name": "Free",
                "price": "Free",
                "features": [
                    "Up to 50 tasks per month",
                    "Basic analytics",
                    "Standard support"
                ],
                "description": "Perfect for getting started"
            },
            {
                "id": "pro",
                "name": "Pro",
                "price": "$9/month",
                "features": [
                    "Unlimited tasks",
                    "Advanced analytics",
                    "Priority support",
                    "Custom reports"
                ],
                "description": "For professionals"
            },
            {
                "id": "enterprise",
                "name": "Enterprise",
                "price": "$29/month",
                "features": [
                    "Unlimited tasks",
                    "Advanced analytics",
                    "Team management",
                    "API access",
                    "Dedicated support"
                ],
                "description": "For organizations"
            }
        ]
    )
    return plans


@router.post("/create-payment-intent", response_model=PaymentIntentResponse)
async def create_payment_intent(
    request: PaymentIntentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a Stripe payment intent."""
    plan = request.plan
    payment_method_id = request.payment_method_id
    amount = request.amount
    email = request.email

    # Validate amount if provided
    if amount is not None:
        if amount < 50:  # Stripe minimum for USD
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount must be at least 50 cents"
            )
        currency = 'usd'  # Assume USD for custom amounts
    else:
        # Use plan-based pricing
        if not plan:
            plan = current_user.subscription_tier
            if not plan or plan.lower() == "free":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No valid plan found for payment"
                )

        # Map plan to Stripe price ID
        if plan.lower() == "pro":
            price_id = settings.STRIPE_PRICE_ID_PRO
        elif plan.lower() == "enterprise":
            price_id = settings.STRIPE_PRICE_ID_ENTERPRISE
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid plan selected"
            )

        if not price_id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Pricing configuration error"
            )

        # Retrieve the price to get amount and currency
        price = stripe.Price.retrieve(price_id)
        amount = price.unit_amount
        currency = price.currency

    # Create Stripe customer if user doesn't have one
    customer_id = current_user.stripe_customer_id
    if not customer_id:
        try:
            customer = stripe.Customer.create(
                email=email,
                name=f"{current_user.first_name or ''} {current_user.last_name or ''}".strip() or current_user.email,
                metadata={
                    'user_id': str(current_user.id)
                }
            )
            customer_id = customer.id
            # Update user with new Stripe customer ID
            update_user_stripe_customer_id(db, current_user.id, customer_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating Stripe customer: {str(e)}"
            )

    try:
        # Create and confirm Stripe payment intent
        payment_intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=currency,
            payment_method=payment_method_id,
            customer=customer_id,
            metadata={
                'user_id': str(current_user.id),
                'plan': plan or 'custom',
                'custom_amount': str(amount) if request.amount else None
            },
            confirm=True,  # Confirm payment immediately
            return_url=f"{settings.FRONTEND_URL}/billing"  # For 3D Secure redirects
        )

        # Determine success based on status
        success = payment_intent.status in ['succeeded', 'processing']
        status_str = payment_intent.status

        return PaymentIntentResponse(
            client_secret=payment_intent.client_secret,
            status=status_str,
            success=success
        )
    except stripe.error.CardError as e:
        # Card was declined
        return PaymentIntentResponse(
            client_secret="",
            status="failed",
            success=False
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing payment: {str(e)}"
        )


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """Handle Stripe webhooks."""
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        # Invalid payload
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        # Invalid signature
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Handle the event
    if event['type'] == 'invoice.payment_succeeded':
        # Successfully paid invoice - could update subscription status
        print("Invoice payment succeeded")

    elif event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        user_id_str = payment_intent.get('metadata', {}).get('user_id')
        plan = payment_intent.get('metadata', {}).get('plan')
        if user_id_str and plan in ['pro', 'enterprise']:
            try:
                user_id = UUID(user_id_str)
                # Update user subscription
                update_user_subscription(db, user_id, plan)
                print(f"Payment intent succeeded for user: {user_id}, updated to plan: {plan}")
            except ValueError:
                print(f"Invalid user ID in payment intent metadata: {user_id_str}")
        else:
            print(f"Payment intent succeeded for user: {user_id_str}, plan: {plan} (no subscription update)")

    elif event['type'] == 'customer.subscription.deleted':
        # Subscription was cancelled
        print("Subscription was cancelled")

    # Return a 200 response to acknowledge receipt of the event
    return {"status": "success"}


@router.get("/customer-portal")
async def create_customer_portal_session(
    current_user: User = Depends(get_current_user)
):
    """Create a Stripe billing portal session."""
    if not current_user.stripe_customer_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No Stripe customer ID found for user"
        )
    
    try:
        session = stripe.billing_portal.Session.create(
            customer=current_user.stripe_customer_id,
            return_url=f"{settings.FRONTEND_URL}/billing"
        )
        
        return {"url": session.url}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating customer portal session: {str(e)}"
        )