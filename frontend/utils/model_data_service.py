"""
모델 데이터 서비스 (FastAPI 연동)
FastAPI 백엔드를 통해 예측 결과 및 백테스팅 결과를 불러와 Streamlit에 제공
"""

import sys
from pathlib import Path

import pandas as pd

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# API 클라이언트 임포트
from frontend.services.api_client import api_client  # noqa: E402


def generate_real_signals():
    """
    FastAPI를 통해 실제 모델 예측 결과를 Streamlit 포맷으로 변환

    Returns:
        pd.DataFrame: Streamlit에서 사용 가능한 신호 데이터프레임
    """
    # FastAPI에서 신호 데이터 가져오기
    response = api_client.get_signals()

    if response is None:
        print("API 호출 실패, 빈 데이터프레임 반환")
        return pd.DataFrame()

    signals_data = response.get("signals", [])

    if not signals_data:
        print("신호 데이터가 비어 있습니다")
        return pd.DataFrame()

    # Streamlit 포맷으로 변환
    signals = []
    base_portfolio = 10000000  # 1000만원 기준

    for signal_data in signals_data:
        # 투자 비중 계산 (API는 %로 반환하므로 금액 계산)
        conservative_pct = signal_data.get("conservative_pct", 0)
        moderate_pct = signal_data.get("moderate_pct", 0)
        aggressive_pct = signal_data.get("aggressive_pct", 0)

        conservative_amount = int(base_portfolio * conservative_pct / 100)
        moderate_amount = int(base_portfolio * moderate_pct / 100)
        aggressive_amount = int(base_portfolio * aggressive_pct / 100)

        # past_success_count 계산
        past_success_rate = signal_data.get("past_success_rate", 0)
        past_total_signals = signal_data.get("past_total_signals", 0)
        past_success_count = int(past_total_signals * past_success_rate / 100)

        # RSI, MACD, 거래량 비율 (기본값)
        rsi = 50
        macd = 0
        volume_ratio = 1.0

        signals.append({
            "ticker": signal_data.get("ticker"),
            "name": signal_data.get("name"),
            "sector": signal_data.get("sector"),
            "signal": signal_data.get("signal"),
            "confidence": signal_data.get("confidence"),
            "probability": signal_data.get("probability"),
            "current_price": signal_data.get("current_price"),
            "target_price": signal_data.get("target_price"),
            "stop_loss": signal_data.get("stop_loss"),
            "change_percent": signal_data.get("change_percent"),
            "reason": signal_data.get("reason"),
            "rsi": rsi,
            "macd": macd,
            "volume_ratio": volume_ratio,
            "risk_score": signal_data.get("risk_score"),
            "past_success_rate": past_success_rate,
            "past_total_signals": past_total_signals,
            "past_success_count": past_success_count,
            "entry_price_recommended": signal_data.get("entry_price_recommended"),
            "entry_price_max": signal_data.get("entry_price_max"),
            "conservative_amount": conservative_amount,
            "moderate_amount": moderate_amount,
            "aggressive_amount": aggressive_amount,
            "conservative_pct": conservative_pct,
            "moderate_pct": moderate_pct,
            "aggressive_pct": aggressive_pct,
            "expected_return_min": signal_data.get("expected_return_min"),
            "expected_return_max": signal_data.get("expected_return_max"),
        })

    return pd.DataFrame(signals)


def get_model_info():
    """
    FastAPI를 통해 모델 정보 반환

    Returns:
        dict: 모델 정보 (버전, 성능 지표 등)
    """
    # FastAPI에서 health 정보 가져오기
    response = api_client.get_health()

    if response is None:
        # 폴백: 기본 정보 반환
        return {
            "version": "v2",
            "model_type": "LSTM (2층, 128 히든)",
            "test_f1": 64.20,
            "test_accuracy": 47.27,
            "test_recall": 100.0,
            "test_precision": 47.27,
            "threshold": 0.01,
            "loss_function": "WeightedBCELoss (pos_weight=6.0)"
        }

    # API 응답에서 모델 정보 추출
    return {
        "version": response.get("model_version", "v2"),
        "model_type": "LSTM (2층, 128 히든)",
        "models_loaded": response.get("models_loaded", 0),
        "status": response.get("status", "unknown"),
        "test_f1": 64.20,
        "test_accuracy": 47.27,
        "test_recall": 100.0,
        "test_precision": 47.27,
        "threshold": 0.01,
        "loss_function": "WeightedBCELoss (pos_weight=6.0)"
    }


def get_backtest_summary():
    """
    FastAPI를 통해 백테스팅 요약 통계 반환

    Returns:
        dict: 백테스팅 요약 통계
    """
    # FastAPI에서 백테스팅 요약 가져오기
    response = api_client.get_backtest_summary()

    if response is None:
        return None

    return {
        "avg_return": response.get("avg_return", 0),
        "avg_sharpe": response.get("avg_sharpe", 0),
        "avg_mdd": response.get("avg_mdd", 0),
        "win_rate": response.get("win_rate", 0),
        "total_stocks": response.get("total_stocks", 0),
        "profitable_stocks": response.get("profitable_stocks", 0)
    }


# 하위 호환성을 위한 레거시 함수들 (사용하지 않음)
def load_latest_predictions():
    """레거시 함수 - 사용하지 않음"""
    raise DeprecationWarning("이 함수는 더 이상 사용되지 않습니다. generate_real_signals()를 사용하세요.")


def load_backtest_results():
    """레거시 함수 - 사용하지 않음"""
    raise DeprecationWarning("이 함수는 더 이상 사용되지 않습니다. get_backtest_summary()를 사용하세요.")


def get_latest_stock_data(ticker):
    """레거시 함수 - 사용하지 않음"""
    raise DeprecationWarning("이 함수는 더 이상 사용되지 않습니다.")
