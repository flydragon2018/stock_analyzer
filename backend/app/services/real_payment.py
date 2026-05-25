"""
Real payment integration module.

When PAYMENT_MODE=simulated (default), all payments are simulated.
Set PAYMENT_MODE=alipay or PAYMENT_MODE=wechat or PAYMENT_MODE=stripe to enable real payments.

Install required SDKs:
  pip install alipay-sdk-python          # Alipay
  pip install wechatpay-python           # WeChat Pay (wechatpay-openapi)
  pip install stripe                     # Stripe
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from ..config import (
    PAYMENT_MODE,
    ALIPAY_APP_ID, ALIPAY_APP_PRIVATE_KEY, ALIPAY_PUBLIC_KEY,
    ALIPAY_NOTIFY_URL, ALIPAY_RETURN_URL,
    WECHAT_APP_ID, WECHAT_MCH_ID, WECHAT_API_KEY,
    WECHAT_NOTIFY_URL,
    STRIPE_SECRET_KEY, STRIPE_PUBLISHABLE_KEY,
)
from ..models import User, Payment

logger = logging.getLogger(__name__)


# ============================================================
# 支付宝 Native 扫码支付
# ============================================================
def create_alipay_qr(plan_type: str, order_id: str, amount_cents: int) -> Optional[str]:
    """
    创建支付宝扫码支付二维码链接。
    生成后前端将此链接转为二维码图片，用户用支付宝扫码支付。

    支付宝官方文档:
    https://opendocs.alipay.com/open/02e7gq
    """
    if PAYMENT_MODE != "alipay" or not ALIPAY_APP_ID:
        return None

    try:
        from alipay import AliPay

        alipay = AliPay(
            appid=ALIPAY_APP_ID,
            app_notify_url=ALIPAY_NOTIFY_URL,
            app_private_key_string=ALIPAY_APP_PRIVATE_KEY,
            alipay_public_key_string=ALIPAY_PUBLIC_KEY,
            sign_type="RSA2",
        )

        # Create a QR code payment (Alipay Trade Precreate)
        result = alipay.api_alipay_trade_precreate(
            out_trade_no=order_id,
            total_amount=amount_cents / 100,
            subject=f"AI Stock Analyzer - {plan_type}",
        )

        if result.get("code") == "10000":
            qr_code_url = result.get("qr_code")  # This is the QR code content
            logger.info(f"Alipay QR created for order {order_id}")
            return qr_code_url
        else:
            logger.error(f"Alipay error: {result.get('msg')} - {result.get('sub_msg')}")
            return None
    except ImportError:
        logger.error("alipay-sdk-python not installed. Run: pip install alipay-sdk-python")
        return None
    except Exception as e:
        logger.error(f"Alipay exception: {e}")
        return None


def verify_alipay_notification(data: dict) -> Optional[str]:
    """
    验证支付宝异步通知并返回 order_id。
    支付宝在用户支付成功后，会 POST 到 NOTIFY_URL。

    返回 order_id (out_trade_no) 用于确认订单，返回 None 表示验证失败。
    """
    if PAYMENT_MODE != "alipay" or not ALIPAY_APP_ID:
        return None

    try:
        from alipay import AliPay

        alipay = AliPay(
            appid=ALIPAY_APP_ID,
            app_notify_url=ALIPAY_NOTIFY_URL,
            app_private_key_string=ALIPAY_APP_PRIVATE_KEY,
            alipay_public_key_string=ALIPAY_PUBLIC_KEY,
        )

        success = alipay.verify_notification(data, signature=data.get("sign"))
        if success and data.get("trade_status") == "TRADE_SUCCESS":
            return data.get("out_trade_no")
        return None
    except Exception as e:
        logger.error(f"Alipay verification error: {e}")
        return None


# ============================================================
# 微信支付 Native 扫码支付
# ============================================================
def create_wechat_qr(plan_type: str, order_id: str, amount_cents: int) -> Optional[str]:
    """
    创建微信支付 Native 扫码支付二维码链接。
    生成后前端将此链接转为二维码图片，用户用微信扫码支付。

    微信支付官方文档:
    https://pay.weixin.qq.com/wiki/doc/apiv3/apis/chapter3_4_1.shtml
    """
    if PAYMENT_MODE != "wechat" or not WECHAT_APP_ID:
        return None

    try:
        import wechatpayv3

        pay = wechatpayv3.WeChatPay(
            appid=WECHAT_APP_ID,
            mchid=WECHAT_MCH_ID,
            api_key=WECHAT_API_KEY,
        )

        # WeChat Pay Native payment
        result = pay.transactions_native(
            description=f"AI Stock Analyzer - {plan_type}",
            out_trade_no=order_id,
            amount={"total": amount_cents, "currency": "CNY"},
            notify_url=WECHAT_NOTIFY_URL,
        )

        code_url = result.get("code_url")
        if code_url:
            logger.info(f"WeChat QR created for order {order_id}")
            return code_url
        else:
            logger.error(f"WeChat pay error: {result}")
            return None
    except ImportError:
        logger.error("wechatpay-python not installed. Run: pip install wechatpay-python")
        return None
    except Exception as e:
        logger.error(f"WeChat pay exception: {e}")
        return None


def verify_wechat_notification(body: bytes, signature: dict) -> Optional[str]:
    """
    验证微信支付异步通知并返回 order_id。
    微信在用户支付成功后，会 POST 到 NOTIFY_URL。
    """
    if PAYMENT_MODE != "wechat":
        return None

    try:
        import wechatpayv3

        pay = wechatpayv3.WeChatPay(
            appid=WECHAT_APP_ID,
            mchid=WECHAT_MCH_ID,
            api_key=WECHAT_API_KEY,
        )

        result = pay.decrypt_notify(body, signature)
        if result.get("trade_state") == "SUCCESS":
            return result.get("out_trade_no")
        return None
    except Exception as e:
        logger.error(f"WeChat notification verification error: {e}")
        return None


# ============================================================
# Stripe (国际信用卡)
# ============================================================
def create_stripe_payment_intent(amount_cents: int, plan_type: str) -> Optional[dict]:
    """
    创建 Stripe PaymentIntent 用于信用卡支付。
    返回 client_secret 供前端 Stripe Elements 使用。
    """
    if PAYMENT_MODE != "stripe" or not STRIPE_SECRET_KEY:
        return None

    try:
        import stripe
        stripe.api_key = STRIPE_SECRET_KEY

        intent = stripe.PaymentIntent.create(
            amount=amount_cents,  # cents
            currency="usd",
            description=f"AI Stock Analyzer - {plan_type}",
            metadata={"plan_type": plan_type},
        )
        return {
            "client_secret": intent.client_secret,
            "payment_intent_id": intent.id,
        }
    except ImportError:
        logger.error("stripe not installed. Run: pip install stripe")
        return None
    except Exception as e:
        logger.error(f"Stripe error: {e}")
        return None


# ============================================================
# 生产环境确认支付（供支付成功回调使用）
# ============================================================
def confirm_payment(db: Session, user: User, plan_type: str, transaction_id: str) -> Payment:
    """
    确认支付成功，创建 Payment 记录并延长用户会员有效期。
    由支付异步通知或前端回调调用。
    """
    from .payment_service import PLANS

    plan = PLANS[plan_type]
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

    user.is_paid = True
    if user.paid_until is None or user.paid_until < now:
        user.paid_until = expires_at
    else:
        user.paid_until = user.paid_until + timedelta(days=plan["days"])

    db.commit()
    db.refresh(payment)
    return payment
