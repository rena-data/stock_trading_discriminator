"""
신호 관련 스키마
"""

from pydantic import BaseModel, Field
from typing import List, Literal
from datetime import datetime


class SignalResponse(BaseModel):
    """단일 신호 응답 스키마"""
    ticker: str = Field(..., description="종목 코드")
    name: str = Field(..., description="종목명")
    sector: str = Field(..., description="섹터")
    signal: Literal["BUY", "SELL", "HOLD"] = Field(..., description="신호 유형")
    confidence: float = Field(..., ge=0, le=1, description="신뢰도 (0~1)")
    probability: float = Field(..., ge=0, le=1, description="예측 확률 (0~1)")
    current_price: int = Field(..., description="현재가")
    target_price: int = Field(..., description="목표가")
    stop_loss: int = Field(..., description="손절가")
    change_percent: float = Field(..., description="예상 변동률 (%)")
    reason: str = Field(..., description="신호 이유")
    risk_score: int = Field(..., ge=1, le=10, description="리스크 점수 (1~10)")

    # 추가 정보
    past_success_rate: float = Field(..., description="과거 성공률 (%)")
    past_total_signals: int = Field(..., description="과거 총 신호 수")

    # 진입가
    entry_price_recommended: int = Field(..., description="권장 진입가")
    entry_price_max: int = Field(..., description="최대 진입가")

    # 투자 비중
    conservative_pct: float = Field(..., description="보수 투자 비중 (%)")
    moderate_pct: float = Field(..., description="중도 투자 비중 (%)")
    aggressive_pct: float = Field(..., description="공격 투자 비중 (%)")

    # 예상 수익률
    expected_return_min: float = Field(..., description="최소 예상 수익률 (%)")
    expected_return_max: float = Field(..., description="최대 예상 수익률 (%)")

    created_at: datetime = Field(default_factory=datetime.now, description="생성 시각")

    class Config:
        json_schema_extra = {
            "example": {
                "ticker": "005930",
                "name": "삼성전자",
                "sector": "반도체",
                "signal": "BUY",
                "confidence": 0.68,
                "probability": 0.72,
                "current_price": 70000,
                "target_price": 77000,
                "stop_loss": 66500,
                "change_percent": 10.0,
                "reason": "AI 모델 강한 상승 신호 감지",
                "risk_score": 3,
                "past_success_rate": 68.5,
                "past_total_signals": 10,
                "entry_price_recommended": 69650,
                "entry_price_max": 70700,
                "conservative_pct": 8.0,
                "moderate_pct": 12.0,
                "aggressive_pct": 18.0,
                "expected_return_min": 7.0,
                "expected_return_max": 13.0,
                "created_at": "2026-01-08T10:00:00"
            }
        }


class SignalListResponse(BaseModel):
    """신호 리스트 응답 스키마"""
    total: int = Field(..., description="전체 신호 개수")
    signals: List[SignalResponse] = Field(..., description="신호 리스트")
    model_version: str = Field(..., description="모델 버전")
    generated_at: datetime = Field(default_factory=datetime.now, description="생성 시각")

    class Config:
        json_schema_extra = {
            "example": {
                "total": 7,
                "signals": [],
                "model_version": "v2.0",
                "generated_at": "2026-01-08T10:00:00"
            }
        }
