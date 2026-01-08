"""
실제 모델 데이터 서비스
모델 예측 결과 및 백테스팅 결과를 불러와 Streamlit에 제공
"""

import pandas as pd
import os
import sys
from pathlib import Path

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.database.db_setup import get_session
from src.database.models import KRStock


def load_latest_predictions():
    """
    최신 예측 결과 불러오기

    Returns:
        pd.DataFrame: 예측 결과 데이터프레임
    """
    predictions_path = project_root / 'src' / 'ml' / 'predictions' / 'latest_predictions.csv'

    if not predictions_path.exists():
        raise FileNotFoundError(f"예측 결과 파일이 없습니다: {predictions_path}")

    df = pd.read_csv(predictions_path)
    return df


def load_backtest_results():
    """
    백테스팅 결과 불러오기

    Returns:
        pd.DataFrame: 백테스팅 요약 결과
    """
    backtest_path = project_root / 'src' / 'ml' / 'backtests' / 'backtest_summary.csv'

    if not backtest_path.exists():
        return None

    df = pd.read_csv(backtest_path)
    return df


def get_latest_stock_data(ticker):
    """
    데이터베이스에서 최신 주가 데이터 조회

    Args:
        ticker: 종목 코드

    Returns:
        dict: 최신 주가 정보 (open, high, low, close, volume, date)
    """
    try:
        session = get_session(db_type='sqlite')
        latest_stock = session.query(KRStock).filter_by(ticker=ticker).order_by(KRStock.date.desc()).first()
        session.close()

        if latest_stock:
            return {
                'open': latest_stock.open,
                'high': latest_stock.high,
                'low': latest_stock.low,
                'close': latest_stock.close,
                'volume': latest_stock.volume,
                'date': latest_stock.date
            }
        return None
    except Exception as e:
        print(f"데이터 로드 실패 ({ticker}): {e}")
        return None


def generate_real_signals():
    """
    실제 모델 예측 결과를 Streamlit 포맷으로 변환

    Returns:
        pd.DataFrame: Streamlit에서 사용 가능한 신호 데이터프레임
    """
    # 1. 예측 결과 로드
    df_predictions = load_latest_predictions()

    # 2. 백테스팅 결과 로드
    df_backtest = load_backtest_results()

    # 3. 섹터 매핑 (실제로는 DB에서 가져와야 함)
    sector_mapping = {
        '005930': '반도체',
        '000660': '반도체',
        '042700': '반도체',
        '039030': '반도체',
        '000990': '반도체',
        '011070': '반도체',
        '403870': '반도체',
    }

    # 4. 데이터 변환
    signals = []

    for _, row in df_predictions.iterrows():
        ticker = row['ticker']

        # 최신 주가 데이터 조회
        stock_data = get_latest_stock_data(ticker)
        if stock_data is None:
            current_price = row['latest_price']
        else:
            current_price = stock_data['close']

        # 신호 변환 (1: BUY, 0: SELL)
        signal_type = "BUY" if row['signal'] == 1 else "SELL"
        confidence = row['confidence']
        probability = row['probability']

        # 백테스팅 결과 조회
        backtest_info = None
        if df_backtest is not None:
            backtest_row = df_backtest[df_backtest['ticker'] == ticker]
            if len(backtest_row) > 0:
                backtest_info = backtest_row.iloc[0]

        # 목표가 및 손절가 계산
        if signal_type == "BUY":
            # 매수 신호: 목표가는 현재가 대비 +10%, 손절가는 -5%
            target_price = int(current_price * 1.10)
            stop_loss = int(current_price * 0.95)

            # 매수 이유 (신뢰도 기반)
            if confidence >= 0.7:
                reason = "AI 모델 강한 상승 신호 감지 (신뢰도 높음)"
            elif confidence >= 0.4:
                reason = "AI 모델 상승 신호 감지 (중간 신뢰도)"
            else:
                reason = "AI 모델 약한 상승 신호 (주의 필요)"
        else:
            # 매도 신호: 목표가는 현재가 대비 -5%, 손절가는 +3%
            target_price = int(current_price * 0.95)
            stop_loss = int(current_price * 1.03)
            reason = "AI 모델 하락 신호 감지"

        # 리스크 점수 (신뢰도 기반: 신뢰도 낮을수록 리스크 높음)
        risk_score = int((1 - confidence) * 10)  # 0~10 범위
        risk_score = max(1, min(10, risk_score))  # 1~10 범위로 클램핑

        # 과거 성공률 (백테스팅 결과 사용)
        if backtest_info is not None:
            past_success_rate = backtest_info['win_rate']
            past_total_signals = int(backtest_info['total_trades'])
            past_success_count = int(past_total_signals * past_success_rate / 100)
        else:
            past_success_rate = confidence * 100  # 신뢰도를 성공률로 근사
            past_total_signals = 1
            past_success_count = 1 if signal_type == "BUY" else 0

        # 진입가
        if signal_type == "BUY":
            entry_price_recommended = int(current_price * 0.995)  # 현재가 대비 -0.5%
            entry_price_max = int(current_price * 1.01)  # 현재가 대비 +1%
        else:
            entry_price_recommended = int(current_price * 1.005)  # 현재가 대비 +0.5%
            entry_price_max = int(current_price * 0.99)  # 현재가 대비 -1%

        # 투자 비중 (1000만원 기준)
        base_portfolio = 10000000
        if signal_type == "BUY":
            if confidence >= 0.7:
                conservative_pct = 8
                moderate_pct = 12
                aggressive_pct = 18
            elif confidence >= 0.4:
                conservative_pct = 5
                moderate_pct = 10
                aggressive_pct = 15
            else:
                conservative_pct = 3
                moderate_pct = 5
                aggressive_pct = 8
        else:
            # 매도 신호: 보유 중이면 전량 매도 추천
            conservative_pct = 0
            moderate_pct = 0
            aggressive_pct = 0

        conservative_amount = int(base_portfolio * conservative_pct / 100)
        moderate_amount = int(base_portfolio * moderate_pct / 100)
        aggressive_amount = int(base_portfolio * aggressive_pct / 100)

        # 예상 수익률
        change_percent = ((target_price - current_price) / current_price) * 100
        expected_return_min = change_percent * 0.7
        expected_return_max = change_percent * 1.3

        # RSI, MACD, 거래량 비율 (실제 계산 필요, 여기서는 더미값)
        rsi = 50
        macd = 0
        volume_ratio = 1.0

        signals.append({
            "ticker": ticker,
            "name": row['ticker_name'],
            "sector": sector_mapping.get(ticker, "기타"),
            "signal": signal_type,
            "confidence": confidence,
            "current_price": int(current_price),
            "target_price": target_price,
            "stop_loss": stop_loss,
            "change_percent": change_percent,
            "reason": reason,
            "rsi": rsi,
            "macd": macd,
            "volume_ratio": volume_ratio,
            "risk_score": risk_score,
            "past_success_rate": past_success_rate,
            "past_total_signals": past_total_signals,
            "past_success_count": past_success_count,
            "entry_price_recommended": entry_price_recommended,
            "entry_price_max": entry_price_max,
            "conservative_amount": conservative_amount,
            "moderate_amount": moderate_amount,
            "aggressive_amount": aggressive_amount,
            "conservative_pct": conservative_pct,
            "moderate_pct": moderate_pct,
            "aggressive_pct": aggressive_pct,
            "expected_return_min": expected_return_min,
            "expected_return_max": expected_return_max,
        })

    return pd.DataFrame(signals)


def get_model_info():
    """
    모델 정보 반환

    Returns:
        dict: 모델 정보 (버전, 성능 지표 등)
    """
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


def get_backtest_summary():
    """
    백테스팅 요약 통계 반환

    Returns:
        dict: 백테스팅 요약 통계
    """
    df_backtest = load_backtest_results()

    if df_backtest is None or len(df_backtest) == 0:
        return None

    return {
        "avg_return": df_backtest['total_return'].mean(),
        "avg_sharpe": df_backtest['sharpe_ratio'].mean(),
        "avg_mdd": df_backtest['max_drawdown'].mean(),
        "win_rate": (df_backtest['win_rate'] > 0).sum() / len(df_backtest) * 100,
        "total_stocks": len(df_backtest),
        "profitable_stocks": (df_backtest['total_return'] > 0).sum()
    }
