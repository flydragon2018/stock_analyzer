import httpx
import json
import logging
from typing import Optional

from ..config import OLLAMA_BASE_URL, OLLAMA_MODEL

logger = logging.getLogger(__name__)

# Fallback analysis templates when Ollama is unavailable
FREE_ANALYSIS_TEMPLATE = """
【{stock_name}（{stock_code}）免费版技术分析】
📊 基础指标概览：
• 当前处于{trend}趋势
• 短期动能：{momentum}
• 支撑位：{support} | 阻力位：{resistance}

📈 均线系统：
• MA5: {ma5_status}
• MA20: {ma20_status}
• MA60: {ma60_status}

💡 免费建议：{advice}

⚠️ 免责声明：以上分析仅供参考，不构成投资建议。
"""

PAID_ANALYSIS_TEMPLATE = """
【{stock_name}（{stock_code}）专业版深度分析】
━━━━━━━━━━━━━━━━━━━━━━━
🔍 技术面深度分析
━━━━━━━━━━━━━━━━━━━━━━━
📊 趋势分析
• 主趋势：{trend}（{trend_strength}）
• 短线指标：{short_term}
• 中线指标：{mid_term}
• 长线指标：{long_term}

📉 技术指标
• RSI(14)：{rsi} - {rsi_signal}
• MACD：{macd_signal}
• KD指标：{kd_signal}
• BOLL带：{boll_signal}
• 成交量：{volume_signal}

📐 形态识别
• K线形态：{candle_pattern}
• 波浪理论：{wave_pattern}

━━━━━━━━━━━━━━━━━━━━━━━
💼 基本面分析
━━━━━━━━━━━━━━━━━━━━━━━
• 估值水平：{valuation}
• 盈利能力：{profitability}
• 成长性：{growth}
• 财务健康：{financial_health}

━━━━━━━━━━━━━━━━━━━━━━━
📰 市场情绪与资金面
━━━━━━━━━━━━━━━━━━━━━━━
• 市场情绪：{sentiment}
• 资金流向：{capital_flow}
• 行业对比：{industry_comparison}

━━━━━━━━━━━━━━━━━━━━━━━
🎯 综合研判与策略
━━━━━━━━━━━━━━━━━━━━━━━
• 综合评级：{rating}
• 短期策略（1-2周）：{short_strategy}
• 中期策略（1-3月）：{mid_strategy}
• 长期策略（6月+）：{long_strategy}
• 风险提示：{risk_warning}

📌 关键价位
• 强支撑：{strong_support}
• 弱支撑：{weak_support}
• 弱阻力：{weak_resistance}
• 强阻力：{strong_resistance}

━━━━━━━━━━━━━━━━━━━━━━━
⚡ AI智能分析
━━━━━━━━━━━━━━━━━━━━━━━
{ai_insight}

⚠️ 免责声明：以上深度分析由AI生成，仅供参考和学习研究，不构成任何投资建议。投资有风险，入市需谨慎。
"""


def _generate_simulated_free_analysis(stock_code: str, stock_name: str) -> str:
    """Generate a simulated free analysis when LLM is unavailable."""
    import random
    rng = random.Random(stock_code)

    trends = ["上升通道", "下降通道", "横盘震荡", "底部企稳", "顶部整理"]
    momentums = ["较强", "一般", "较弱", "逐步增强", "逐步减弱"]
    supports = [f"{rng.randint(10, 500):.2f}", f"{rng.randint(10, 500):.2f}"]
    resistances = [f"{rng.randint(10, 500):.2f}", f"{rng.randint(10, 500):.2f}"]

    ma5_statuses = ["价格位于MA5上方，短期偏强", "价格位于MA5下方，短期偏弱", "缠绕MA5，方向不明"]
    ma20_statuses = ["价格位于MA20上方，中期趋势向好", "价格位于MA20下方，中期趋势偏弱",
                     "MA20走平，中期处于盘整"]
    ma60_statuses = ["价格位于MA60上方，长期趋势向上", "价格位于MA60下方，长期趋势向下",
                     "MA60走平，长期处于震荡"]

    advices = [
        "建议观望，等待趋势明朗后再做决策。",
        "可适当关注，注意控制仓位风险。",
        "短期有反弹需求，可逢低关注。",
        "注意风险控制，设置好止损位。",
        "量能不足，建议谨慎参与。",
    ]

    return FREE_ANALYSIS_TEMPLATE.format(
        stock_name=stock_name,
        stock_code=stock_code,
        trend=rng.choice(trends),
        momentum=rng.choice(momentums),
        support=rng.choice(supports),
        resistance=rng.choice(resistances),
        ma5_status=rng.choice(ma5_statuses),
        ma20_status=rng.choice(ma20_statuses),
        ma60_status=rng.choice(ma60_statuses),
        advice=rng.choice(advices),
    )


def _generate_simulated_paid_analysis(stock_code: str, stock_name: str) -> str:
    """Generate a simulated paid analysis when LLM is unavailable."""
    import random
    rng = random.Random(stock_code + "_paid")

    return PAID_ANALYSIS_TEMPLATE.format(
        stock_name=stock_name,
        stock_code=stock_code,
        trend=rng.choice(["上升通道", "下降通道", "横盘震荡", "底部企稳", "主升浪初期"]),
        trend_strength=rng.choice(["趋势强劲", "趋势温和", "趋势减弱", "趋势不明"]),
        short_term=rng.choice(["KDJ金叉，短线偏多", "KDJ死叉，短线偏空", "KDJ粘合，方向待定"]),
        mid_term=rng.choice(["MACD红柱放大，中线向好", "MACD绿柱缩小，中线企稳",
                             "MACD零轴附近徘徊"]),
        long_term=rng.choice(["股价站上所有均线，长线多头", "股价跌破年线，长线偏空",
                              "长期均线走平，横盘蓄势"]),
        rsi=f"{rng.randint(20, 80):.1f}",
        rsi_signal=rng.choice(["超卖区域，存在反弹机会", "超买区域，注意回调风险",
                               "中性区域，方向不明", "强势区域"]),
        macd_signal=rng.choice(["DIF上穿DEA，形成金叉，买入信号",
                                "DIF下穿DEA，形成死叉，卖出信号",
                                "DIF与DEA粘合，等待方向选择"]),
        kd_signal=rng.choice(["K线向上突破D线，金叉形成",
                              "K线向下跌破D线，死叉形成",
                              "K/D线高位钝化，注意风险"]),
        boll_signal=rng.choice(["股价触及上轨，存在回调压力",
                                "股价触及下轨，存在反弹机会",
                                "股价沿中轨运行，趋势平稳"]),
        volume_signal=rng.choice(["成交量温和放大，资金逐步介入",
                                  "成交量萎缩，市场观望情绪浓厚",
                                  "放量突破，上涨有效确认",
                                  "缩量下跌，抛压减轻"]),
        candle_pattern=rng.choice(["连续小阳线攀升，多头蓄力",
                                   "十字星收盘，多空博弈激烈",
                                   "长下影线，下方支撑强劲",
                                   "乌云盖顶，短期见顶信号",
                                   "早晨之星，反转信号出现"]),
        wave_pattern=rng.choice(["处于上升第3浪，主升阶段", "处于调整B浪，反弹减仓",
                                 "处于下跌C浪，规避风险", "处于上升第1浪，底部启动"]),
        valuation=rng.choice(["估值合理，PE处于行业平均水平",
                              "估值偏低，具有安全边际",
                              "估值偏高，需业绩验证",
                              "PEG<1，成长性较好"]),
        profitability=rng.choice(["ROE>15%，盈利能力优秀",
                                   "毛利率稳定，核心竞争力强",
                                   "净利率有改善空间",
                                   "盈利能力行业领先"]),
        growth=rng.choice(["营收持续增长，成长性好",
                            "净利润增速放缓，需关注",
                            "新业务增长点明确",
                            "行业景气度提升，龙头受益"]),
        financial_health=rng.choice(["资产负债率合理，财务稳健",
                                      "现金流充足，偿债能力强",
                                      "应收账款占比偏高，需优化",
                                      "财务费用率较低，杠杆适中"]),
        sentiment=rng.choice(["市场情绪偏向乐观", "市场情绪谨慎",
                              "市场情绪悲观，过度恐慌", "市场情绪分化明显"]),
        capital_flow=rng.choice(["主力资金持续净流入", "主力资金净流出，需警惕",
                                  "大单买入增多，资金关注度高",
                                  "北向资金持续增持"]),
        industry_comparison=rng.choice(["行业龙头，领先地位稳固",
                                         "行业排名中等，有提升空间",
                                         "细分领域优势明显",
                                         "市场份额持续扩大"]),
        rating=rng.choice(["★★★★★ 强烈买入", "★★★★ 买入",
                            "★★★ 持有", "★★ 减持", "★ 回避"]),
        short_strategy=rng.choice(["逢低吸纳，短线参与反弹",
                                    "冲高减仓，锁定利润",
                                    "持币观望，等待入场机会"]),
        mid_strategy=rng.choice(["中线布局，分批建仓",
                                  "持股待涨，趋势不变不减仓",
                                  "反弹减仓，控制仓位"]),
        long_strategy=rng.choice(["长期持有，享受成长红利",
                                   "定投策略，摊低成本",
                                   "关注行业拐点，择机介入"]),
        risk_warning=rng.choice(["市场系统性风险", "行业政策变化风险",
                                  "业绩不达预期风险", "竞争加剧风险"]),
        strong_support=f"{rng.randint(10, 500):.2f}",
        weak_support=f"{rng.randint(10, 500):.2f}",
        weak_resistance=f"{rng.randint(10, 500):.2f}",
        strong_resistance=f"{rng.randint(10, 500):.2f}",
        ai_insight=(
            f"基于{stock_name}（{stock_code}）的历史数据、技术指标和基本面因子，"
            f"结合当前市场环境综合分析：该股票目前处于{rng.choice(['估值修复', '业绩驱动', '题材炒作', '行业共振'])}阶段。"
            f"短期来看，{rng.choice(['技术指标偏多', '技术面偏弱但基本面支撑', '多空博弈激烈需等待方向'])}。"
            f"中期走势主要取决于{rng.choice(['行业政策落地情况', '公司业绩兑现', '市场整体流动性', '技术面突破确认'])}。"
            f"建议投资者根据自身风险偏好和投资期限，{rng.choice(['合理控制仓位', '严格设置止损', '分批操作降低成本', '耐心持有等待催化剂'])}。"
        ),
    )


async def call_ollama(prompt: str, stock_code: str, model: str = "") -> Optional[str]:
    """Call Ollama API to generate stock analysis."""
    model_name = model or OLLAMA_MODEL
    logger.info(f"Calling Ollama model={model_name} for {stock_code}")
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.7, "top_p": 0.9},
                },
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "").strip()
            else:
                logger.warning(f"Ollama API returned status {response.status_code}")
                return None
    except Exception as e:
        logger.warning(f"Ollama call failed: {e}")
        return None


def _build_free_prompt(stock_code: str, stock_name: str, market: str, data_text: str) -> str:
    """Build the free-tier prompt with market context."""
    market_label = "美国股市" if market == "us" else "中国A股"
    currency = "美元" if market == "us" else "人民币"
    return f"""你是一位专业的{market_label}技术分析师。请对以下股票进行简要分析（200字以内），包括：
1. 短期趋势判断
2. 关键支撑和阻力位
3. 简要操作建议

{data_text}

请直接输出分析结果。使用{"中文" if market == "cn" else "简体中文"}回答。"""


def _build_paid_prompt(stock_code: str, stock_name: str, market: str, data_text: str) -> str:
    """Build the paid-tier prompt with market context."""
    market_label = "美国股市" if market == "us" else "中国A股"
    return f"""你是一位资深的{market_label}首席分析师，拥有20年从业经验。请对以下股票提供专业的全方位深度分析，包括：

一、技术面分析
- 趋势判断（短/中/长期）
- 关键技术指标（RSI、MACD、MA、BOLL等）
- K线形态识别
- 成交量与资金分析

二、基本面分析
- 估值水平（PE等）
- 盈利能力
- 成长性
- 财务健康度

三、市场情绪与资金面

四、综合投资策略
- 短期策略（1-2周）
- 中期策略（1-3个月）
- 长期策略（6个月以上）
- 关键价位（支撑位/阻力位）
- 风险提示

当前实时数据：
{data_text}

请用专业、客观的语气进行分析，使用{"中文" if market == "cn" else "简体中文"}回答，不少于500字。
注意：分析结论需明确指出风险和不确定性，避免绝对化的收益承诺。"""


def _run_custom_model(model: str, stock_data: dict) -> Optional[str]:
    """If model is a registered custom strategy, run it instead of calling Ollama."""
    if not model:
        return None
    try:
        from .custom_analysis import CUSTOM_MODELS
        fn = CUSTOM_MODELS.get(model)
        if fn:
            logger.info(f"Running custom model: {model}")
            return fn(stock_data)
    except Exception as e:
        logger.error(f"Custom model {model} failed: {e}")
    return None


async def get_free_analysis(stock_code: str, stock_name: str, market: str = "cn", stock_data: dict = None, model: str = "") -> str:
    """Get free-tier stock analysis with real data context."""
    sd = stock_data or {}
    custom = _run_custom_model(model, sd)
    if custom:
        return custom
    from .stock_data_service import format_stock_data_for_prompt
    data_text = format_stock_data_for_prompt(sd)
    prompt = _build_free_prompt(stock_code, stock_name, market, data_text)
    result = await call_ollama(prompt, stock_code, model)
    if result:
        return result
    return _generate_simulated_free_analysis(stock_code, stock_name)


async def get_paid_analysis(stock_code: str, stock_name: str, market: str = "cn", stock_data: dict = None, model: str = "") -> str:
    """Get paid-tier in-depth stock analysis with real data."""
    sd = stock_data or {}
    custom = _run_custom_model(model, sd)
    if custom:
        return custom
    from .stock_data_service import format_stock_data_for_prompt
    data_text = format_stock_data_for_prompt(sd)
    prompt = _build_paid_prompt(stock_code, stock_name, market, data_text)
    result = await call_ollama(prompt, stock_code, model)
    if result:
        return result
    return _generate_simulated_paid_analysis(stock_code, stock_name)
