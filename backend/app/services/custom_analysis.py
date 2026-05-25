"""
Custom stock analysis strategies.

Add your own analysis function here and register it in CUSTOM_MODELS.
Each function receives stock_data dict and returns a markdown analysis string.
"""

from typing import Callable, Dict

# ---------------------------------------------------------------------------
# Register your custom models here:
#   "model-name": analysis_function
# The model name is what users select in the frontend dropdown.
# ---------------------------------------------------------------------------
CUSTOM_MODELS: Dict[str, Callable] = {
    "bigbendan-v1": bigbendan_analysis,  # ← users added this one
}


# ============================================================
# Below are example/template strategies.
# Copy one, rename it, and implement your own logic.
# ============================================================


def bigbendan_analysis(stock_data: dict) -> str:
    """
    大笨蛋量化策略 v1
    ==================
    用户自定义的股票分析模板。
    基于技术指标给出综合评分和信号。
    """
    name = stock_data.get("company_name", stock_data.get("ticker", "未知"))
    ticker = stock_data.get("ticker", "")
    price = stock_data.get("current_price", 0)
    market = "美股" if stock_data.get("market") == "us" else "A股"
    currency = "$" if stock_data.get("market") == "us" else "¥"

    # --- 指标评分系统 ---
    score = 50  # 基础分
    signals = []
    reasons = []

    # 1. MA 趋势判断
    ma5 = stock_data.get("ma5")
    ma20 = stock_data.get("ma20")
    ma60 = stock_data.get("ma60")

    if ma5 and price:
        if price > ma5:
            score += 5
            signals.append("MA5✅")
            reasons.append("价格站在MA5上方，短期偏多")
        else:
            score -= 5
            signals.append("MA5❌")
            reasons.append("价格在MA5下方，短期偏弱")

    if ma20 and price:
        if price > ma20:
            score += 5
            signals.append("MA20✅")
            reasons.append("价格站在MA20上方，中期趋势向好")
        else:
            score -= 5
            signals.append("MA20❌")
            reasons.append("价格在MA20下方，中期趋势偏弱")

    # 2. RSI 判断
    rsi = stock_data.get("rsi_14")
    if rsi is not None:
        if rsi < 30:
            score += 10
            signals.append("RSI✅")
            reasons.append(f"RSI={rsi:.1f}处于超卖区域，存在反弹机会")
        elif rsi > 70:
            score -= 10
            signals.append("RSI❌")
            reasons.append(f"RSI={rsi:.1f}处于超买区域，注意回调风险")
        elif 40 <= rsi <= 60:
            score += 3
            signals.append("RSI➡️")
            reasons.append(f"RSI={rsi:.1f}处于中性区域")
        else:
            signals.append("RSI⚡")
            reasons.append(f"RSI={rsi:.1f}，方向不明")

    # 3. MACD 判断
    macd_bar = stock_data.get("macd_bar")
    if macd_bar is not None:
        if macd_bar > 0:
            score += 8
            signals.append("MACD✅")
            reasons.append("MACD柱为正，多头动能")
        else:
            score -= 8
            signals.append("MACD❌")
            reasons.append("MACD柱为负，空头动能")

    # 4. BOLL 判断
    bb_upper = stock_data.get("bb_upper")
    bb_lower = stock_data.get("bb_lower")
    if bb_upper and bb_lower and price:
        if price >= bb_upper:
            score -= 5
            reasons.append("价格触及布林上轨，存在回调压力")
        elif price <= bb_lower:
            score += 5
            reasons.append("价格触及布林下轨，存在反弹机会")

    # 5. 成交量判断
    volume_ratio = stock_data.get("volume_ratio")
    if volume_ratio is not None:
        if volume_ratio > 1.5:
            score += 5
            reasons.append(f"成交量放大至均量的{volume_ratio:.1f}倍，资金活跃")
        elif volume_ratio < 0.5:
            score -= 3
            reasons.append(f"成交量萎缩至均量的{volume_ratio:.1f}倍，市场观望")

    # 6. 涨跌幅情绪
    change_pct = stock_data.get("change_pct")
    if change_pct is not None:
        if change_pct > 3:
            reasons.append(f"当日大涨{change_pct:+.2f}%，多头强势")
        elif change_pct < -3:
            reasons.append(f"当日大跌{change_pct:+.2f}%，空头主导")

    # --- 综合评级 ---
    score = max(0, min(100, score))

    if score >= 75:
        rating = "★★★★★ 强烈买入"
        conclusion = "多数指标指向多头，建议积极关注。"
    elif score >= 60:
        rating = "★★★★ 买入"
        conclusion = "技术面偏多，可适当建仓。"
    elif score >= 40:
        rating = "★★★ 持有"
        conclusion = "多空平衡，建议观望或持有。"
    elif score >= 25:
        rating = "★★ 减持"
        conclusion = "技术面偏弱，考虑减仓控制风险。"
    else:
        rating = "★ 回避"
        conclusion = "多数指标指向空头，建议回避。"

    # --- 关键价位 ---
    support = stock_data.get("bb_lower", "N/A")
    resistance = stock_data.get("bb_upper", "N/A")

    # --- 输出 ---
    lines = [
        f"【{name}（{ticker}）{market}】大笨蛋量化策略 v1",
        "━" * 40,
        f"📊 综合评分：{score}/100",
        f"🏆 评级：{rating}",
        "",
        "📈 技术信号",
        "━" * 20,
    ]
    lines.extend(f"• {r}" for r in reasons)

    lines.extend([
        "",
        "📉 关键价位",
        "━" * 20,
        f"• 支撑位：{currency}{support}" if isinstance(support, (int, float)) else f"• 支撑位：{support}",
        f"• 阻力位：{currency}{resistance}" if isinstance(resistance, (int, float)) else f"• 阻力位：{resistance}",
        f"• 当前价格：{currency}{price:.2f}",
        "",
        "💡 策略建议",
        "━" * 20,
        f"• {conclusion}",
        "",
        "📋 原始数据",
        "━" * 20,
        f"• RSI(14)：{rsi}",
        f"• MACD BAR：{macd_bar}",
        f"• MA5：{ma5}  |  MA20：{ma20}",
        f"• 成交量比：{volume_ratio}",
        f"• 当日涨跌：{change_pct:+.2f}%" if change_pct is not None else "",
        "",
        "⚠️ 免责声明：以上分析由自定义量化策略生成，仅供参考，不构成投资建议。",
    ])

    return "\n".join(lines)
