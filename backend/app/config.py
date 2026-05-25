import os


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./stock_analyzer.db")
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production-abc123xyz")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")  # Supports Chinese well

# Stock data: yfinance (free) + Alpha Vantage (paid fallback)
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "")

# Pricing
FREE_ANALYSIS_LIMIT = 3  # Free tier: 3 analyses total
MONTHLY_PRICE_CENTS = 2999  # ¥29.99
YEARLY_PRICE_CENTS = 29999  # ¥299.99

# Payment merchant config (set these in production)
PAYMENT_MODE = os.getenv("PAYMENT_MODE", "simulated")  # simulated | alipay | wechat | stripe

# --- 支付宝商家配置 ---
# 申请地址: https://open.alipay.com/ → 创建应用 → 开通商家服务
ALIPAY_APP_ID = os.getenv("ALIPAY_APP_ID", "")
ALIPAY_APP_PRIVATE_KEY = os.getenv("ALIPAY_APP_PRIVATE_KEY", "")  # 应用私钥
ALIPAY_PUBLIC_KEY = os.getenv("ALIPAY_PUBLIC_KEY", "")  # 支付宝公钥
ALIPAY_NOTIFY_URL = os.getenv("ALIPAY_NOTIFY_URL", "http://localhost:8000/api/payment/alipay/notify")
ALIPAY_RETURN_URL = os.getenv("ALIPAY_RETURN_URL", "http://localhost:5173/payment")

# --- 微信支付商家配置 ---
# 申请地址: https://pay.weixin.qq.com/ → 商户平台 → 产品中心
WECHAT_APP_ID = os.getenv("WECHAT_APP_ID", "")  # 公众号/小程序 APPID
WECHAT_MCH_ID = os.getenv("WECHAT_MCH_ID", "")  # 商户号
WECHAT_API_KEY = os.getenv("WECHAT_API_KEY", "")  # API v3 密钥
WECHAT_API_V3_KEY = os.getenv("WECHAT_API_V3_KEY", "")
WECHAT_NOTIFY_URL = os.getenv("WECHAT_NOTIFY_URL", "http://localhost:8000/api/payment/wechat/notify")

# --- Stripe (国际卡) ---
# 申请地址: https://dashboard.stripe.com/register
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")
