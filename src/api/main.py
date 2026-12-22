"""
FastAPI 메인 애플리케이션
주식 매매 신호 예측 API 서버
"""

from pathlib import Path
from typing import List

import pandas as pd
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from src.evaluation import safe_finite_mean, sanitize_optional_float

from .schemas import (
    BacktestResponse,
    BacktestSummaryResponse,
    HealthResponse,
    PredictionRequest,
    PredictionResponse,
    SignalListResponse,
    SignalResponse,
)
from .services.model_service import model_service

# FastAPI 앱 생성
app = FastAPI(
    title="Stock Trading Signal API",
    description="LSTM 딥러닝 기반 주식 매매 신호 예측 API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인만 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 프로젝트 루트 경로
project_root = Path(__file__).parent.parent.parent


# ========== 시작 이벤트 ==========
@app.on_event("startup")
async def startup_event():
    """서버 시작 시 모델 로드"""
    print("🚀 FastAPI 서버 시작")
    print("📦 모델 로딩 중...")
    model_service.load_models()
    print(f"✅ {model_service.get_loaded_models_count()}개 모델 로드 완료")


# ========== 헬스체크 ==========
@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """
    헬스체크 엔드포인트
    서비스 상태, 버전, 모델 정보를 반환합니다.
    """
    # DB 연결 테스트
    try:
        from src.database.db_setup import get_session
        session = get_session(db_type='sqlite')
        session.close()
        db_connected = True
    except Exception:
        db_connected = False

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        model_version="v2.0",
        models_loaded=model_service.get_loaded_models_count(),
        database_connected=db_connected
    )


# ========== 실시간 예측 ==========
@app.post("/api/predict", response_model=List[PredictionResponse], tags=["Prediction"])
async def predict(request: PredictionRequest):
    """
    실시간 예측 엔드포인트
    지정한 종목들에 대한 매매 신호를 예측합니다.
    """
    results = []
    for ticker in request.tickers:
        prediction = model_service.predict_ticker(ticker)
        if prediction:
            results.append(PredictionResponse(**prediction))
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"종목 {ticker}에 대한 예측 실패 (모델 없음 또는 데이터 부족)"
            )

    return results


# ========== 최신 신호 조회 ==========
@app.get("/api/signals", response_model=SignalListResponse, tags=["Signals"])
async def get_signals():
    """
    최신 신호 조회 엔드포인트
    모든 종목의 최신 매매 신호를 CSV 파일에서 읽어 반환합니다.
    """
    predictions_path = project_root / 'src' / 'ml' / 'predictions' / 'latest_predictions.csv'

    if not predictions_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="예측 결과 파일을 찾을 수 없습니다"
        )

    # CSV 로드 (ticker를 문자열로 읽기)
    df = pd.read_csv(predictions_path, dtype={'ticker': str})

    # 백테스팅 결과 로드
    backtest_path = project_root / 'src' / 'ml' / 'backtests' / 'backtest_summary.csv'
    df_backtest = None
    if backtest_path.exists():
        df_backtest = pd.read_csv(backtest_path, dtype={'ticker': str})
        df_backtest['ticker'] = df_backtest['ticker'].str.zfill(6)

    # 섹터 매핑
    sector_mapping = {
        '005930': '반도체', '000660': '반도체', '042700': '반도체',
        '039030': '반도체', '000990': '반도체', '011070': '반도체', '403870': '반도체',
    }

    # 신호 변환
    signals = []
    for _, row in df.iterrows():
        ticker = row['ticker']
        signal_type = "BUY" if row['signal'] == 1 else "SELL"
        confidence = row['confidence']
        probability = row['probability']
        current_price = int(row['latest_price'])

        # 목표가 및 손절가
        if signal_type == "BUY":
            target_price = int(current_price * 1.10)
            stop_loss = int(current_price * 0.95)
            reason = "AI 모델 상승 신호 감지" if confidence >= 0.4 else "AI 모델 약한 상승 신호"
        else:
            target_price = int(current_price * 0.95)
            stop_loss = int(current_price * 1.03)
            reason = "AI 모델 하락 신호 감지"

        # 리스크 점수
        risk_score = int((1 - confidence) * 10)
        risk_score = max(1, min(10, risk_score))

        # 백테스팅 정보
        if df_backtest is not None:
            backtest_row = df_backtest[df_backtest['ticker'] == ticker]
            if len(backtest_row) > 0:
                past_success_rate = backtest_row.iloc[0]['win_rate']
                past_total_signals = int(backtest_row.iloc[0]['total_trades'])
            else:
                past_success_rate = confidence * 100
                past_total_signals = 1
        else:
            past_success_rate = confidence * 100
            past_total_signals = 1

        # 진입가
        entry_price_recommended = int(current_price * 0.995) if signal_type == "BUY" else int(current_price * 1.005)
        entry_price_max = int(current_price * 1.01) if signal_type == "BUY" else int(current_price * 0.99)

        # 투자 비중
        if signal_type == "BUY":
            if confidence >= 0.7:
                conservative_pct, moderate_pct, aggressive_pct = 8, 12, 18
            elif confidence >= 0.4:
                conservative_pct, moderate_pct, aggressive_pct = 5, 10, 15
            else:
                conservative_pct, moderate_pct, aggressive_pct = 3, 5, 8
        else:
            conservative_pct, moderate_pct, aggressive_pct = 0, 0, 0

        # 예상 수익률
        change_percent = ((target_price - current_price) / current_price) * 100
        expected_return_min = change_percent * 0.7
        expected_return_max = change_percent * 1.3

        signals.append(SignalResponse(
            ticker=str(ticker),
            name=str(row['ticker_name']),
            sector=str(sector_mapping.get(ticker, "기타")),
            signal=signal_type,
            confidence=float(confidence),
            probability=float(probability),
            current_price=current_price,
            target_price=target_price,
            stop_loss=stop_loss,
            change_percent=float(change_percent),
            reason=reason,
            risk_score=risk_score,
            past_success_rate=float(past_success_rate),
            past_total_signals=past_total_signals,
            entry_price_recommended=entry_price_recommended,
            entry_price_max=entry_price_max,
            conservative_pct=float(conservative_pct),
            moderate_pct=float(moderate_pct),
            aggressive_pct=float(aggressive_pct),
            expected_return_min=float(expected_return_min),
            expected_return_max=float(expected_return_max)
        ))

    return SignalListResponse(
        total=len(signals),
        signals=signals,
        model_version="v2.0"
    )


# ========== 백테스팅 결과 조회 ==========
@app.get("/api/backtest/{ticker}", response_model=BacktestResponse, tags=["Backtest"])
async def get_backtest(ticker: str):
    """
    개별 종목 백테스팅 결과 조회
    """
    backtest_path = project_root / 'src' / 'ml' / 'backtests' / 'backtest_summary.csv'

    if not backtest_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="백테스팅 결과 파일을 찾을 수 없습니다"
        )

    df = pd.read_csv(backtest_path, dtype={'ticker': str})
    # ticker를 6자리로 패딩
    df['ticker'] = df['ticker'].str.zfill(6)
    row = df[df['ticker'] == ticker]

    if len(row) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"종목 {ticker}에 대한 백테스팅 결과가 없습니다"
        )

    row = row.iloc[0]
    avg_profit = sanitize_optional_float(row.get('avg_profit'))
    avg_loss = sanitize_optional_float(row.get('avg_loss'))
    return BacktestResponse(
        ticker=str(row['ticker']),
        ticker_name=str(row['ticker_name']),
        initial_capital=float(row['initial_capital']),
        final_value=float(row['final_value']),
        total_return=float(row['total_return']),
        sharpe_ratio=sanitize_optional_float(row.get('sharpe_ratio')),
        max_drawdown=sanitize_optional_float(row.get('max_drawdown')),
        total_trades=int(row['total_trades']),
        win_rate=float(row['win_rate']),
        avg_profit=0.0 if avg_profit is None else avg_profit,
        avg_loss=0.0 if avg_loss is None else avg_loss,
    )


@app.get("/api/backtest", response_model=BacktestSummaryResponse, tags=["Backtest"])
async def get_backtest_summary():
    """
    전체 백테스팅 요약 조회
    """
    backtest_path = project_root / 'src' / 'ml' / 'backtests' / 'backtest_summary.csv'

    if not backtest_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="백테스팅 결과 파일을 찾을 수 없습니다"
        )

    df = pd.read_csv(backtest_path, dtype={'ticker': str})
    # ticker를 6자리로 패딩
    df['ticker'] = df['ticker'].str.zfill(6)

    total_stocks = len(df)
    profitable_stocks = int((df['total_return'] > 0).sum()) if total_stocks > 0 else 0
    win_rate = float(profitable_stocks / total_stocks * 100) if total_stocks > 0 else 0.0

    return BacktestSummaryResponse(
        total_stocks=total_stocks,
        avg_return=safe_finite_mean(df['total_return']),
        avg_sharpe=safe_finite_mean(df['sharpe_ratio']),
        avg_mdd=safe_finite_mean(df['max_drawdown']),
        profitable_stocks=profitable_stocks,
        win_rate=win_rate,
    )


# ========== 루트 ==========
@app.get("/", tags=["System"])
async def root():
    """
    API 루트 엔드포인트
    """
    return {
        "message": "Stock Trading Signal API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
