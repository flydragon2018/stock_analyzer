from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, AnalysisHistory
from ..schemas import StockAnalysisRequest, StockAnalysisResponse
from ..auth import get_current_user
from ..services.llm_service import get_free_analysis, get_paid_analysis
from ..services.stock_data_service import get_stock_data
from ..services.payment_service import check_user_paid
from ..config import FREE_ANALYSIS_LIMIT

router = APIRouter(prefix="/api/stock", tags=["Stock Analysis"])


@router.post("/analyze/free", response_model=StockAnalysisResponse)
async def analyze_free(
    data: StockAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.free_analysis_count >= FREE_ANALYSIS_LIMIT:
        raise HTTPException(
            status_code=403,
            detail=f"免费分析次数已达上限（{FREE_ANALYSIS_LIMIT}次），请升级到付费版获取更多分析",
        )

    # Fetch real stock data
    stock_data = get_stock_data(data.stock_code, data.stock_name, data.market)

    analysis = await get_free_analysis(
        data.stock_code, data.stock_name, data.market, stock_data, data.model
    )

    record = AnalysisHistory(
        user_id=current_user.id,
        stock_code=data.stock_code,
        stock_name=data.stock_name,
        analysis_type="free",
        result=analysis,
    )
    current_user.free_analysis_count += 1
    db.add(record)
    db.commit()
    db.refresh(record)

    return StockAnalysisResponse(
        id=record.id,
        analysis=analysis,
        analysis_type="free",
        market=data.market,
        stock_data=_sanitize_stock_data(stock_data),
        created_at=record.created_at,
    )


@router.post("/analyze/paid", response_model=StockAnalysisResponse)
async def analyze_paid(
    data: StockAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not check_user_paid(current_user):
        raise HTTPException(
            status_code=403,
            detail="请先购买付费会员后再使用专业分析功能",
        )

    # Fetch real stock data
    stock_data = get_stock_data(data.stock_code, data.stock_name, data.market)

    analysis = await get_paid_analysis(
        data.stock_code, data.stock_name, data.market, stock_data, data.model
    )

    record = AnalysisHistory(
        user_id=current_user.id,
        stock_code=data.stock_code,
        stock_name=data.stock_name,
        analysis_type="paid",
        result=analysis,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return StockAnalysisResponse(
        id=record.id,
        analysis=analysis,
        analysis_type="paid",
        market=data.market,
        stock_data=_sanitize_stock_data(stock_data),
        created_at=record.created_at,
    )


def _sanitize_stock_data(data: dict) -> dict:
    """Remove large fields, keep only display-friendly data."""
    if not data:
        return {}
    return {
        "ticker": data.get("ticker"),
        "company_name": data.get("company_name"),
        "market": data.get("market"),
        "current_price": data.get("current_price"),
        "change": data.get("change"),
        "change_pct": data.get("change_pct"),
        "high_day": data.get("high_day"),
        "low_day": data.get("low_day"),
        "volume": data.get("volume"),
        "ma5": data.get("ma5"),
        "ma20": data.get("ma20"),
        "ma60": data.get("ma60"),
        "rsi_14": data.get("rsi_14"),
        "pe_ratio": data.get("pe_ratio"),
        "market_cap": data.get("market_cap"),
        "source": data.get("source"),
    }


@router.get("/history")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == current_user.id)
        .order_by(AnalysisHistory.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "stock_code": r.stock_code,
            "stock_name": r.stock_name,
            "analysis_type": r.analysis_type,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]
