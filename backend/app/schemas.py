from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ----- Auth Schemas -----

class UserRegister(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    email: str = Field(..., max_length=120)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    is_paid: bool
    paid_until: Optional[datetime] = None
    free_analysis_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ----- Stock Schemas -----

class StockAnalysisRequest(BaseModel):
    stock_code: str = Field(..., description="Stock code, e.g. 600519 or AAPL")
    stock_name: str = Field("", description="Stock name, e.g. 贵州茅台 or Apple")
    market: str = Field("cn", description="Market: cn (A股) or us (美股)")
    model: str = Field("", description="LLM model name, empty = server default")


class StockAnalysisResponse(BaseModel):
    id: str
    analysis: str
    analysis_type: str
    market: str
    stock_data: Optional[dict] = None
    created_at: datetime


# ----- Payment Schemas -----

class CreatePaymentRequest(BaseModel):
    plan_type: str = Field(..., pattern="^(monthly|yearly)$")


class PaymentResponse(BaseModel):
    id: str
    amount_cents: int
    plan_type: str
    status: str
    transaction_id: str
    created_at: datetime
    expires_at: datetime


class PaymentInfo(BaseModel):
    """Simulated payment card info"""
    card_number: str
    card_holder: str
    expiry_date: str
    cvv: str
