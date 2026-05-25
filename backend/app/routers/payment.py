import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

logger = logging.getLogger(__name__)
from sqlalchemy.orm import Session

from ..config import PAYMENT_MODE
from ..database import get_db
from ..models import User, Payment
from ..schemas import PaymentResponse
from ..auth import get_current_user
from ..services.payment_service import process_payment, PLANS
from ..services.real_payment import (
    create_alipay_qr,
    verify_alipay_notification,
    create_wechat_qr,
    verify_wechat_notification,
    create_stripe_payment_intent,
    confirm_payment,
)

router = APIRouter(prefix="/api/payment", tags=["Payment"])


# In-memory order store for QR payment status polling
_pending_orders: dict[str, dict] = {}


@router.get("/plans")
def get_plans():
    return {
        "monthly": {
            "cents": PLANS["monthly"]["cents"],
            "days": PLANS["monthly"]["days"],
            "price_display": f"¥{PLANS['monthly']['cents'] / 100:.2f}",
        },
        "yearly": {
            "cents": PLANS["yearly"]["cents"],
            "days": PLANS["yearly"]["days"],
            "price_display": f"¥{PLANS['yearly']['cents'] / 100:.2f}",
        },
    }


@router.post("/subscribe", response_model=PaymentResponse)
def subscribe(
    data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan_type = data.get("plan_type")
    if plan_type not in ("monthly", "yearly"):
        raise HTTPException(status_code=400, detail="无效的会员方案")

    payment_method = data.get("payment_method", "card")

    card_info = {
        "card_number": data.get("card_number", ""),
        "card_holder": data.get("card_holder", ""),
        "expiry_date": data.get("expiry_date", ""),
        "cvv": data.get("cvv", ""),
    }

    try:
        payment = process_payment(db, current_user, plan_type, card_info, payment_method)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return PaymentResponse(
        id=payment.id,
        amount_cents=payment.amount_cents,
        plan_type=payment.plan_type,
        status=payment.status,
        transaction_id=payment.transaction_id,
        created_at=payment.created_at,
        expires_at=payment.expires_at,
    )


@router.post("/create-order")
def create_order(
    data: dict,
    current_user: User = Depends(get_current_user),
):
    """Create a payment order — simulated or real (depending on PAYMENT_MODE)."""
    plan_type = data.get("plan_type")
    if plan_type not in ("monthly", "yearly"):
        raise HTTPException(status_code=400, detail="无效的会员方案")

    payment_method = data.get("payment_method", "alipay")
    plan = PLANS[plan_type]
    order_id = f"ORD{uuid.uuid4().hex[:10].upper()}"

    # Real Alipay QR
    if payment_method == "alipay":
        qr_content = create_alipay_qr(plan_type, order_id, plan["cents"])
        if qr_content:
            _pending_orders[order_id] = {"status": "pending", "plan_type": plan_type, "user_id": current_user.id}
            return {
                "order_id": order_id,
                "amount_cents": plan["cents"],
                "amount_display": f"¥{plan['cents'] / 100:.2f}",
                "plan_type": plan_type,
                "qr_content": qr_content,
                "payment_method": "alipay",
            }

    # Real WeChat QR
    if payment_method == "wechat":
        qr_content = create_wechat_qr(plan_type, order_id, plan["cents"])
        if qr_content:
            _pending_orders[order_id] = {"status": "pending", "plan_type": plan_type, "user_id": current_user.id}
            return {
                "order_id": order_id,
                "amount_cents": plan["cents"],
                "amount_display": f"¥{plan['cents'] / 100:.2f}",
                "plan_type": plan_type,
                "qr_content": qr_content,
                "payment_method": "wechat",
            }

    # Stripe PaymentIntent
    if payment_method == "stripe":
        result = create_stripe_payment_intent(plan["cents"], plan_type)
        if result:
            return {
                "order_id": order_id,
                "amount_cents": plan["cents"],
                "amount_display": f"${plan['cents'] / 100:.2f}",
                "plan_type": plan_type,
                "client_secret": result["client_secret"],
                "payment_intent_id": result["payment_intent_id"],
                "payment_method": "stripe",
            }

    # Simulated fallback
    return {
        "order_id": order_id,
        "amount_cents": plan["cents"],
        "amount_display": f"¥{plan['cents'] / 100:.2f}",
        "plan_type": plan_type,
        "qr_content": f"simulated://payment/{order_id}?amount={plan['cents'] / 100}&plan={plan_type}",
        "payment_method": "simulated",
    }


@router.get("/order/{order_id}/status")
def get_order_status(order_id: str):
    """Polling endpoint for QR payment status."""
    order = _pending_orders.get(order_id)
    if not order:
        return {"status": "not_found"}
    return {"status": order["status"]}


# ---- Alipay async notification callback ----
@router.post("/alipay/notify")
async def alipay_notify(request: Request, db: Session = Depends(get_db)):
    """
    支付宝异步通知回调。
    用户支付成功后，支付宝会 POST 到这里。
    需要在支付宝开放平台配置 notify_url 为本地址。
    """
    form = await request.form()
    data = dict(form)
    out_trade_no = verify_alipay_notification(data)
    if not out_trade_no:
        return "failure"

    # Find user — in real flow, order_id embeds user info or we track in DB
    # For simplicity, we look up the pending order
    order_info = _pending_orders.get(out_trade_no)
    if not order_info:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"Alipay notify: unknown order {out_trade_no}")
        return "failure"

    user = db.query(User).filter(User.id == order_info["user_id"]).first()
    if not user:
        return "failure"

    confirm_payment(db, user, order_info["plan_type"], out_trade_no)
    _pending_orders[out_trade_no]["status"] = "completed"
    return "success"


# ---- WeChat Pay async notification callback ----
@router.post("/wechat/notify")
async def wechat_notify(request: Request, db: Session = Depends(get_db)):
    """
    微信支付异步通知回调。
    用户支付成功后，微信会 POST 到这里。
    需要在微信商户平台配置 notify_url 为本地址。
    """
    body = await request.body()
    # WeChat signature is in request headers
    signature = {
        "wechatpay-signature": request.headers.get("wechatpay-signature", ""),
        "wechatpay-timestamp": request.headers.get("wechatpay-timestamp", ""),
        "wechatpay-nonce": request.headers.get("wechatpay-nonce", ""),
        "wechatpay-serial": request.headers.get("wechatpay-serial", ""),
    }

    out_trade_no = verify_wechat_notification(body, signature)
    if not out_trade_no:
        return "FAIL"

    order_info = _pending_orders.get(out_trade_no)
    if not order_info:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"WeChat notify: unknown order {out_trade_no}")
        return "FAIL"

    user = db.query(User).filter(User.id == order_info["user_id"]).first()
    if not user:
        return "FAIL"

    confirm_payment(db, user, order_info["plan_type"], out_trade_no)
    _pending_orders[out_trade_no]["status"] = "completed"
    return "SUCCESS"


# ---- Stripe webhook ----
@router.post("/stripe/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    from ..config import STRIPE_WEBHOOK_SECRET

    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        import stripe
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except (ImportError, ValueError) as e:
        logger = __import__("logging").getLogger(__name__)
        logger.error(f"Stripe webhook error: {e}")
        return "invalid signature"
    except stripe.error.SignatureVerificationError:
        return "invalid signature"

    if event["type"] == "payment_intent.succeeded":
        intent = event["data"]["object"]
        payment_intent_id = intent["id"]
        plan_type = intent.get("metadata", {}).get("plan_type", "monthly")
        user_id = intent.get("metadata", {}).get("user_id", "")

        user = db.query(User).filter(User.id == user_id).first()
        if user:
            confirm_payment(db, user, plan_type, payment_intent_id)
            return "success"

    return "received"


@router.get("/history")
def payment_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payments = (
        db.query(Payment)
        .filter(Payment.user_id == current_user.id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "amount_cents": p.amount_cents,
            "plan_type": p.plan_type,
            "status": p.status,
            "transaction_id": p.transaction_id,
            "created_at": p.created_at.isoformat(),
            "expires_at": p.expires_at.isoformat(),
        }
        for p in payments
    ]
