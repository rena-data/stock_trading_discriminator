"""
예측 관련 스키마
"""

from pydantic import BaseModel, Field
from typing import List


class PredictionRequest(BaseModel):
    """예측 요청 스키마"""
    tickers: List[str] = Field(..., description="예측할 종목 코드 리스트", min_length=1, max_length=10)

    class Config:
        json_schema_extra = {
            "example": {
                "tickers": ["005930", "000660", "042700"]
            }
        }


class PredictionResponse(BaseModel):
    """예측 응답 스키마"""
    ticker: str = Field(..., description="종목 코드")
    name: str = Field(..., description="종목명")
    signal: int = Field(..., description="예측 신호 (1: 매수, 0: 매도)")
    probability: float = Field(..., ge=0, le=1, description="예측 확률")
    confidence: float = Field(..., ge=0, le=1, description="신뢰도")
    latest_price: float = Field(..., description="최근 가격")

    class Config:
        json_schema_extra = {
            "example": {
                "ticker": "005930",
                "name": "삼성전자",
                "signal": 1,
                "probability": 0.72,
                "confidence": 0.68,
                "latest_price": 70000.0
            }
        }
