"""
백테스팅 관련 스키마
"""

from typing import Optional

from pydantic import BaseModel, Field


class BacktestResponse(BaseModel):
    """백테스팅 응답 스키마 (개별 종목)"""
    ticker: str = Field(..., description="종목 코드")
    ticker_name: str = Field(..., description="종목명")
    initial_capital: float = Field(..., description="초기 자본")
    final_value: float = Field(..., description="최종 자산")
    total_return: float = Field(..., description="총 수익률 (%)")
    sharpe_ratio: Optional[float] = Field(None, description="샤프 비율")
    max_drawdown: Optional[float] = Field(None, description="최대 낙폭 (%)")
    total_trades: int = Field(..., description="총 거래 횟수")
    win_rate: float = Field(..., description="승률 (%)")
    avg_profit: float = Field(..., description="평균 수익")
    avg_loss: float = Field(..., description="평균 손실")

    class Config:
        json_schema_extra = {
            "example": {
                "ticker": "005930",
                "ticker_name": "삼성전자",
                "initial_capital": 10000000.0,
                "final_value": 19506920.0,
                "total_return": 95.07,
                "sharpe_ratio": 1.03,
                "max_drawdown": -43.12,
                "total_trades": 1,
                "win_rate": 100.0,
                "avg_profit": 9506920.0,
                "avg_loss": 0.0
            }
        }


class BacktestSummaryResponse(BaseModel):
    """백테스팅 요약 응답 스키마 (전체)"""
    total_stocks: int = Field(..., description="총 종목 수")
    avg_return: Optional[float] = Field(None, description="평균 수익률 (%)")
    avg_sharpe: Optional[float] = Field(None, description="평균 샤프 비율")
    avg_mdd: Optional[float] = Field(None, description="평균 MDD (%)")
    profitable_stocks: int = Field(..., description="수익 종목 수")
    win_rate: float = Field(..., description="승률 (%)")

    class Config:
        json_schema_extra = {
            "example": {
                "total_stocks": 7,
                "avg_return": 189.86,
                "avg_sharpe": 0.73,
                "avg_mdd": -55.07,
                "profitable_stocks": 6,
                "win_rate": 85.7
            }
        }
