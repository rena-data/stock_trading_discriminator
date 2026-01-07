"""
Mock 데이터 생성 유틸리티
실제 운영 시 FastAPI에서 데이터를 받아올 예정
"""

import pandas as pd
import random
import numpy as np


def generate_market_indices():
    """
    코스피, 코스닥 지수 생성 (프로토타입용 가짜 데이터)
    실제로는 pykrx나 API로 실시간 데이터를 받아야 함

    Returns:
        dict: KOSPI, KOSDAQ 지수 정보
    """
    # 코스피 (2400 ~ 2600 사이)
    kospi_current = random.uniform(2400, 2600)
    kospi_prev = kospi_current * random.uniform(0.98, 1.02)
    kospi_change = kospi_current - kospi_prev
    kospi_change_pct = (kospi_change / kospi_prev) * 100

    # 코스닥 (700 ~ 850 사이)
    kosdaq_current = random.uniform(700, 850)
    kosdaq_prev = kosdaq_current * random.uniform(0.97, 1.03)
    kosdaq_change = kosdaq_current - kosdaq_prev
    kosdaq_change_pct = (kosdaq_change / kosdaq_prev) * 100

    return {
        "KOSPI": {
            "current": kospi_current,
            "change": kospi_change,
            "change_pct": kospi_change_pct,
            "is_up": kospi_change >= 0
        },
        "KOSDAQ": {
            "current": kosdaq_current,
            "change": kosdaq_change,
            "change_pct": kosdaq_change_pct,
            "is_up": kosdaq_change >= 0
        }
    }


def generate_mock_signals():
    """
    리얼한 가짜 신호 데이터 생성
    실제 운영 시 FastAPI /api/v1/signals/top10 에서 받아올 예정

    Returns:
        pd.DataFrame: 주식 신호 데이터프레임
    """

    stocks = [
        # 반도체
        {"ticker": "005930", "name": "삼성전자", "sector": "반도체"},
        {"ticker": "000660", "name": "SK하이닉스", "sector": "반도체"},
        {"ticker": "042700", "name": "한미반도체", "sector": "반도체"},
        {"ticker": "039030", "name": "이오테크닉스", "sector": "반도체"},
        {"ticker": "000990", "name": "DB하이텍", "sector": "반도체"},
        {"ticker": "011070", "name": "LG이노텍", "sector": "반도체"},
        # 2차전지
        {"ticker": "373220", "name": "LG에너지솔루션", "sector": "2차전지"},
        {"ticker": "006400", "name": "삼성SDI", "sector": "2차전지"},
        {"ticker": "051910", "name": "LG화학", "sector": "2차전지"},
        {"ticker": "247540", "name": "에코프로비엠", "sector": "2차전지"},
        # 바이오
        {"ticker": "207940", "name": "삼성바이오로직스", "sector": "바이오"},
        {"ticker": "068270", "name": "셀트리온", "sector": "바이오"},
        {"ticker": "326030", "name": "SK바이오팜", "sector": "바이오"},
        # 인터넷
        {"ticker": "035720", "name": "카카오", "sector": "인터넷"},
        {"ticker": "035420", "name": "NAVER", "sector": "인터넷"},
        {"ticker": "376300", "name": "쿠팡", "sector": "인터넷"},
        # 금융
        {"ticker": "055550", "name": "신한지주", "sector": "금융"},
        {"ticker": "105560", "name": "KB금융", "sector": "금융"},
        {"ticker": "403870", "name": "HPSP", "sector": "반도체"},
    ]

    signals = []
    for stock in stocks:
        # ticker 기반 seed 설정으로 일관된 데이터 생성
        random.seed(hash(stock["ticker"]) % 10000)
        np.random.seed(hash(stock["ticker"]) % 10000)

        # 현재가
        if stock["ticker"] == "005930":
            current_price = 75000
        elif stock["ticker"] == "000660":
            current_price = 185000
        elif stock["ticker"] == "042700":
            current_price = 89000
        elif stock["ticker"] == "039030":
            current_price = 127000
        elif stock["ticker"] == "000990":
            current_price = 45000
        elif stock["ticker"] == "011070":
            current_price = 98000
        else:
            current_price = 32000

        # 랜덤 신호
        signal_type = random.choice(["BUY", "SELL", "HOLD"])
        confidence = random.uniform(0.7, 0.95)

        # 기술적 지표
        rsi = random.randint(20, 80)
        macd = random.randint(-500, 500)
        volume_ratio = random.uniform(0.5, 2.5)

        if signal_type == "BUY":
            target_price = int(current_price * random.uniform(1.05, 1.15))
            stop_loss = int(current_price * 0.97)
            reasons = [
                "골든크로스 발생, 외국인 3일 연속 순매수",
                "RSI 30 이하 과매도, 거래량 급증 200%",
                "이동평균선 정배열, 기관 대량 매수",
                "HBM 관련 호재 공시, 외국인 순매수 급증",
                "200일선 돌파, MACD 골든크로스"
            ]
        elif signal_type == "SELL":
            target_price = int(current_price * 0.97)
            stop_loss = int(current_price * random.uniform(1.03, 1.05))
            reasons = [
                "데드크로스 발생, 외국인 매도 전환",
                "RSI 70 이상 과매수, 거래량 감소 50%",
                "이동평균선 역배열, 기관 매도 증가",
                "악재 공시, 외국인 순매도 급증",
                "200일선 이탈, MACD 데드크로스"
            ]
        else:
            target_price = current_price
            stop_loss = current_price
            reasons = ["관망 추천, 추세 불명확", "횡보 구간, 돌파 대기"]

        # 리스크 점수
        if signal_type == "HOLD":
            risk_score = random.randint(4, 7)
        elif confidence > 0.85:
            risk_score = random.randint(3, 6)
        else:
            risk_score = random.randint(5, 9)

        # 과거 성공률
        past_success_rate = min(95, max(65, confidence * 100 + random.uniform(-10, 10)))
        past_total_signals = random.randint(15, 35)
        past_success_count = int(past_total_signals * past_success_rate / 100)

        # 진입가
        if signal_type == "BUY":
            entry_price_recommended = int(current_price * random.uniform(0.985, 0.995))
            entry_price_max = int(current_price * 1.01)
        elif signal_type == "SELL":
            entry_price_recommended = int(current_price * random.uniform(1.005, 1.015))
            entry_price_max = int(current_price * 0.99)
        else:
            entry_price_recommended = current_price
            entry_price_max = current_price

        # 투자 비중
        base_portfolio = 10000000
        if signal_type == "BUY":
            conservative_pct = 5
            moderate_pct = 10
            aggressive_pct = 15
        elif signal_type == "SELL":
            conservative_pct = 0
            moderate_pct = 0
            aggressive_pct = 0
        else:
            conservative_pct = 3
            moderate_pct = 5
            aggressive_pct = 8

        conservative_amount = int(base_portfolio * conservative_pct / 100)
        moderate_amount = int(base_portfolio * moderate_pct / 100)
        aggressive_amount = int(base_portfolio * aggressive_pct / 100)

        # 예상 수익률
        expected_return_min = ((target_price - current_price) / current_price) * 100 * 0.7
        expected_return_max = ((target_price - current_price) / current_price) * 100 * 1.3

        signals.append({
            "ticker": stock["ticker"],
            "name": stock["name"],
            "sector": stock["sector"],
            "signal": signal_type,
            "confidence": confidence,
            "current_price": current_price,
            "target_price": target_price,
            "stop_loss": stop_loss,
            "change_percent": ((target_price - current_price) / current_price) * 100,
            "reason": random.choice(reasons),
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

    # seed 리셋
    random.seed()
    np.random.seed(None)

    return pd.DataFrame(signals)
