from datetime import datetime, timedelta
import uuid

from sqlalchemy.orm import Session

from ..config import MONTHLY_PRICE_CENTS, YEARLY_PRICE_CENTS
from ..models import User, Payment


PLANS = {
    "monthly": {"cents": MONTHLY_PRICE_CENTS, "days": 30},
    "yearly": {"cents": YEARLY_PRICE_CENTS, "days": 365},
}


def process_payment(
    db: Session,
    user: User,
    plan_type: str,
    card_info: dict,
    payment_method: str = "card",
) -> Payment:
    """
    Process a simulated payment.
    In production, this would integrate with Stripe, Alipay SDK, WeChat Pay SDK, etc.
    """
    plan = PLANS.get(plan_type)
    if not plan:
        raise ValueError(f"Invalid plan type: {plan_type}")

    # Card validation only for card payments
    if payment_method == "card":
        card_number = card_info.get("card_number", "").replace(" ", "")
        if len(card_number) < 13:
            raise ValueError("卡号无效")

    # Simulate payment processing
    transaction_id = f"TXN{uuid.uuid4().hex[:12].upper()}"
    now = datetime.utcnow()
    expires_at = now + timedelta(days=plan["days"])

    payment = Payment(
        user_id=user.id,
        amount_cents=plan["cents"],
        plan_type=plan_type,
        status="completed",
        transaction_id=transaction_id,
        created_at=now,
        expires_at=expires_at,
    )
    db.add(payment)

    # Update user's paid status
    user.is_paid = True
    if user.paid_until is None or user.paid_until < now:
        user.paid_until = expires_at
    else:
        user.paid_until = user.paid_until + timedelta(days=plan["days"])

    db.commit()
    db.refresh(payment)
    return payment


def check_user_paid(user: User) -> bool:
    """Check if user's paid status is still valid."""
    if not user.is_paid:
        return False
    if user.paid_until and user.paid_until > datetime.utcnow():
        return True
    # Subscription expired
    user.is_paid = False
    return False
