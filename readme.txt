AI 股票分析系统 — 部署完成 🚀
项目位置
H:\stock_analyzer\

技术架构
层级	技术栈
后端	Python FastAPI + SQLAlchemy + SQLite + JWT 认证
前端	React 18 + TypeScript + Vite + Ant Design
大模型	Ollama 本地模型 (回退方案: 模拟分析)
支付	模拟支付系统
应用功能
用户系统

用户注册/登录（JWT 身份认证）
密码加密存储（bcrypt）
免费区域

每位用户 3 次免费股票分析机会
基础技术分析（趋势判断、均线系统、支撑阻力位）
支持热门股票一键选择
付费区域

无限次专业深度分析
全面技术指标（RSI、MACD、KD、BOLL、成交量）
基本面分析（估值、盈利能力、成长性）
市场情绪与资金面研判
AI 智能投资策略建议
支付功能

月度会员 ¥29.99 / 年度会员 ¥299.99
模拟信用卡支付（输入任意测试卡号即可）
交易记录查询
会员到期自动检测
当前运行状态
服务	地址
后端 API	http://localhost:8000
API 文档	http://localhost:8000/docs
前端页面	http://localhost:5173
如何启动
# 后端
cd H:/stock_analyzer/backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 前端
cd H:/stock_analyzer/frontend
npx vite --host 0.0.0.0 --port 5173
项目文件结构
H:\stock_analyzer\
├── backend/
│   └── app/
│       ├── main.py              # FastAPI 主入口
│       ├── config.py            # 配置（数据库、定价等）
│       ├── database.py          # 数据库连接
│       ├── models.py            # 数据模型（User/Payment/AnalysisHistory）
│       ├── schemas.py           # Pydantic 数据校验
│       ├── auth.py              # JWT 认证
│       ├── routers/
│       │   ├── auth.py          # 登录注册接口
│       │   ├── stock.py         # 股票分析接口（免费/付费）
│       │   └── payment.py       # 支付接口
│       └── services/
│           ├── llm_service.py   # 大模型分析服务（支持 Ollama + 回退）
│           └── payment_service.py # 支付处理
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # 路由配置
│   │   ├── main.tsx             # 入口文件
│   │   ├── api/client.ts        # Axios API 客户端
│   │   ├── contexts/AuthContext.tsx  # 认证上下文
│   │   └── pages/
│   │       ├── LoginPage.tsx     # 登录页面
│   │       ├── RegisterPage.tsx  # 注册页面
│   │       ├── HomePage.tsx      # 首页
│   │       ├── FreeAnalysisPage.tsx  # 免费分析
│   │       ├── PaidAnalysisPage.tsx  # 付费分析
│   │       ├── PaymentPage.tsx   # 支付/会员升级
│   │       └── HistoryPage.tsx   # 分析历史
│   └── vite.config.ts           # Vite 配置（含 API 代理）
└── start.sh                     # 一键启动脚本
Ollama 集成说明
系统默认使用 qwen2.5:7b 模型调用 Ollama API。如果未安装 Ollama，系统会自动使用模拟分析回退方案。您可以修改 backend/app/config.py 中的 OLLAMA_MODEL 来更换模型。

新增功能：美股支持 + yfinance 实时数据
后端改动
新增文件

services/stock_data_service.py — 股票数据获取服务
数据获取架构

主要接口: yfinance (免费，无需API Key)
   ↓ 失败时自动回退
备用接口: Alpha Vantage (付费，需配置 ALPHA_VANTAGE_API_KEY)
   ↓ 都失败则走
模拟回退: 本地随机生成
已修改文件

config.py — 新增 ALPHA_VANTAGE_API_KEY 环境变量
schemas.py — StockAnalysisRequest 新增 market 字段；响应新增 market / stock_data
llm_service.py — 分析请求带上实时行情数据，支持 A股/美股不同分析语境
routers/stock.py — 免费/付费分析前先拉取 yfinance 数据
前端改动
FreeAnalysisPage.tsx — 新增 A股/美股切换，内置 A股6支 + 美股8支热门股票
PaidAnalysisPage.tsx — 同上 + 美股10支热门股
api/client.ts — 分析请求添加 market 参数
市场切换说明
市场	股票代码格式	示例	yfinance 映射
A股	6位数字	600519	600519.SS / 000858.SZ
美股	字母代码	AAPL	直接使用
备用付费接口配置
设置环境变量即可启用 Alpha Vantage 回退：

export ALPHA_VANTAGE_API_KEY="your_key_here"
获取免费 API Key: alphavantage.co/support/#api-key

验证结果
贵州茅台 (600519.SS) → ¥1,332.95 | RSI 29.04 ✅
Apple (AAPL)         → $300.23   | RSI 76.21 ✅
Microsoft (MSFT)     → $421.92   | RSI 58.22 ✅


已完成支付宝和微信扫码支付功能。请刷新 http://localhost:5173 查看。

新增功能
现在每个套餐下方都有三种支付方式：

支付方式	按钮颜色	说明
银行卡	蓝色	弹出表单输入卡号（任意测试卡号即可）
支付宝	蓝色	弹出二维码，8秒后自动模拟支付完成
微信支付	绿色	同上，显示微信二维码
流程
选择套餐（月度/年度）
选择支付方式 → 点击对应按钮
银行卡：填写卡号等信息 → 确认支付
支付宝/微信：弹出二维码窗口 → 显示模拟二维码和步骤进度 → 8秒后自动完成
所有支付均为模拟，不涉及真实资金交易。支付宝/微信的二维码内容为模拟订单号，扫码不会产生真实扣款。

一、模拟模式（默认，无需配置）
PAYMENT_MODE=simulated 是默认值，不需要任何商户账号。所有支付流程在前端模拟完成。
二、支付宝商家配置
1. 注册开放平台账号
访问 支付宝开放平台
用企业/个人支付宝账号登录
个人也能接入，需要有营业执照可选「自研」
2. 创建应用并获取 APPID
控制台 → 创建应用 → 网页/移动应用
填写应用名称（如"AI股票分析"），提交审核
审核通过后获得 ALIPAY_APP_ID
3. 配置接口加签（最重要的一步）

# 生成 RSA2 密钥对（2048位）
openssl genrsa -out app_private_key.pem 2048
openssl rsa -in app_private_key.pem -pubout -out app_public_key.pem
在开放平台「开发设置」→ 接口加签方式 → 选择「公钥」
上传 app_public_key.pem 的内容
支付宝会返回「支付宝公钥」字符串
将 app_private_key.pem 的内容填入 ALIPAY_APP_PRIVATE_KEY
将支付宝返回的公钥填入 ALIPAY_PUBLIC_KEY
4. 开通支付产品
在应用详情页 → 产品列表 → 添加「电脑网站支付」「手机网站支付」
等待审核（通常即时通过）
5. 配置 Notify URL
ALIPAY_NOTIFY_URL 必须是 外网可访问的地址
开发测试用 ngrok 内网穿透：ngrok http 8000
将 ngrok 地址填入支付宝开放平台的「开发设置」→ 授权回调地址
正式环境使用你的域名地址
6. 沙箱测试（推荐先测试）
访问 沙箱环境
使用沙箱 APPID（在沙箱页面直接查看）
使用沙箱买家账号登录支付宝 APP 测试支付
沙箱支付不会产生真实扣款
启动命令
# Windows PowerShell
$env:PAYMENT_MODE="alipay"
$env:ALIPAY_APP_ID="你的APPID"
$env:ALIPAY_APP_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\n..."
$env:ALIPAY_PUBLIC_KEY="支付宝公钥字符串"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000


三、微信支付商家配置
1. 注册商户号
登录 微信支付商户平台
需要 营业执照（个体工商户或企业）
提交资料审核，通常 1-3 个工作日
2. 获取商户号
审核通过后获得 WECHAT_MCH_ID（商户号，10位数字）
3. 关联 APPID
商户平台 → 产品中心 → APPID 授权管理
关联公众号/小程序的 APPID（WECHAT_APP_ID）
需要公众号/小程序管理员的确认
4. 设置 API v3 密钥
商户平台 → 账户中心 → API 安全 → 设置 API v3 密钥
设置一个 32 位随机字符串
填入 WECHAT_API_KEY 和 WECHAT_API_V3_KEY
5. 下载商户证书
在 API 安全页面下载商户证书（p12 或 pem 格式）
放在 backend/certs/ 目录下
用于 API 请求签名
6. 开通 Native 支付
商户平台 → 产品中心 → Native 支付 → 开通
7. 配置 Notify URL
同支付宝，需要外网可访问地址（ngrok 或域名）
四、Stripe 国际信用卡配置
1. 注册 Stripe 账户
访问 Stripe Dashboard
支持中国证件和银行账户
激活账户需要补充银行信息
2. 获取 API 密钥
Dashboard → Developers → API Keys
复制 STRIPE_SECRET_KEY（sk_test_xxx）和 STRIPE_PUBLISHABLE_KEY（pk_test_xxx）
3. 配置 Webhook（可选，用于异步通知）
Dashboard → Developers → Webhooks → Add endpoint
URL: https://your-domain.com/api/payment/stripe/webhook
监听事件: payment_intent.succeeded
复制签名密钥 STRIPE_WEBHOOK_SECRET（whsec_xxx）
4. 测试卡号
成功: 4242 4242 4242 4242
需 3D 验证: 4000 0025 0000 3155
被拒: 4000 0000 0000 0002
代码变更总结
文件	变更
payment.py	create-order 支持调用支付宝/微信 SDK 创建真实二维码；新增支付宝/微信/Stripe 异步通知回调端点；新增订单状态轮询端点
.env.example	完整的支付配置模板，包含详细申请步骤注释
client.ts	新增 getOrderStatus API 方法
PaymentPage.tsx	QR 支付流程区分模拟/真实模式：模拟=8秒自动完成，真实=轮询后端订单状态
main.py	启动时自动加载 .env 文件
requirements.txt	添加 python-dotenv
准备好对应商户账号后，将 .env.example 复制为 .env，填入密钥，设置 PAYMENT_MODE=alipay（或 wechat/stripe），然后安装对应 SDK 即可开通真实收款。

改动的文件
文件	改动
schemas.py	StockAnalysisRequest 新增 model 字段，空字符串表示用后端默认模型
llm_service.py	call_ollama()、get_free_analysis()、get_paid_analysis() 增加 model 参数，传空字符串时使用 OLLAMA_MODEL 配置
stock.py	免费和付费分析端点都传 data.model 给 LLM 服务
client.ts	freeAnalyze、paidAnalyze 类型增加可选的 model 参数
config.ts	新增 LLM_MODELS 常量，包含 8 个可用模型选项
FreeAnalysisPage.tsx	左侧栏增加模型选择下拉框，API 调用时传 model
PaidAnalysisPage.tsx	同上
使用方式
后端的模型选择由 OLLAMA_MODEL 环境变量决定（默认 qwen2.5:7b）。

如果用户改"默认"选项，传空字符串给后端，由 OLLAMA_MODEL 决定，不会报错。

注意
你需要本地 Ollama 已经 pull 了你选择的模型，否则会报错。比如要支持列表里的所有模型：

ollama pull qwen2.5:7b
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
ollama pull deepseek-r1:7b
# 等等...

如何写一个自定义分析模型
架构
用户选择 "自定义策略 v1 (大笨蛋)"
  → 前端传 model: "bigbendan-v1"
  → 后端 llm_service.py 检测到自定义模型名
  → 路由到 custom_analysis.py → bigbendan_analysis(stock_data)
  → 返回分析结果，跳过 Ollama
新增文件
custom_analysis.py — 你的策略写在这里

CUSTOM_MODELS = {
    "bigbendan-v1": bigbendan_analysis,   # 注册你的函数
}

def bigbendan_analysis(stock_data: dict) -> str:
    """你的分析逻辑，返回 markdown 文本"""
    # stock_data 包含: current_price, rsi_14, macd_bar,
    #   ma5, ma20, ma60, bb_upper, bb_lower, volume_ratio,
    #   pe_ratio, market_cap, change_pct ... 等几十个字段
    # 写你的公式、评分、信号...
    return "分析结果..."
如何添加你自己的策略
在 custom_analysis.py 里写一个新函数，接收 stock_data: dict 返回 str
在 CUSTOM_MODELS 字典里注册它
在前端 config.ts 的 PAID_MODELS（或 FREE_MODELS）加一个选项，value 与字典 key 一致
stock_data 可用字段
来自 stock_data_service.py 的返回：

字段	说明
current_price	最新价
ma5, ma20, ma60	均线
rsi_14	RSI 指标
macd_dif, macd_dea, macd_bar	MACD
bb_upper, bb_mid, bb_lower	布林带
volume, avg_volume, volume_ratio	成交量
change, change_pct	涨跌幅
pe_ratio, market_cap	基本面
year_high, year_low	52周高低

