"""
Stock Trading Discriminator - Streamlit 프로토타입 v2.0
한국 주식 AI 매매 신호 예측 시스템 (Enhanced UI)
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random
import numpy as np

# 페이지 설정
st.set_page_config(
    page_title="오늘 주식, 살까? 말까?",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 커스텀 CSS (더욱 Fancy하게)
st.markdown("""
<style>
    /* 메인 배경 그라데이션 */
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        background-attachment: fixed;
    }

    /* 메인 컨텐츠 영역 전체를 흰색 박스로 */
    .main .block-container {
        background: white;
        border-radius: 20px;
        padding: 2rem;
        margin: 1rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        max-width: 1400px;
    }

    /* 기본 텍스트 색상 보장 */
    .main .block-container p,
    .main .block-container h1,
    .main .block-container h2,
    .main .block-container h3,
    .main .block-container h4,
    .main .block-container span,
    .main .block-container div {
        color: #1f2937;
    }

    /* Streamlit 기본 위젯 텍스트 */
    .stMarkdown,
    .stText {
        color: #1f2937 !important;
    }

    /* 헤더 스타일 */
    .main-header {
        font-size: 3rem;
        font-weight: 900;
        background: linear-gradient(45deg, #667eea, #764ba2, #f093fb);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1rem 0;
        animation: glow 2s ease-in-out infinite alternate;
    }

    @keyframes glow {
        from { opacity: 0.8; }
        to { opacity: 1; }
    }

    .sub-header {
        font-size: 1.3rem;
        color: #667eea;
        text-align: center;
        padding-bottom: 0.5rem;
        font-weight: 600;
    }

    /* 신호 카드 스타일 */
    .signal-card {
        background: white;
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
        border-left: 6px solid;
    }

    .signal-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 24px rgba(0,0,0,0.15);
    }

    .buy-card {
        border-left-color: #10b981;
        background: linear-gradient(135deg, #ffffff 0%, #d1fae5 100%);
    }

    .sell-card {
        border-left-color: #ef4444;
        background: linear-gradient(135deg, #ffffff 0%, #fee2e2 100%);
    }

    .hold-card {
        border-left-color: #6b7280;
        background: linear-gradient(135deg, #ffffff 0%, #f3f4f6 100%);
    }

    /* 메트릭 카드 */
    .metric-card {
        background: white;
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }

    .metric-card:hover {
        transform: scale(1.05);
        box-shadow: 0 8px 12px rgba(0,0,0,0.15);
    }

    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0.5rem 0;
    }

    .metric-label {
        font-size: 0.9rem;
        color: #6b7280;
        font-weight: 600;
    }

    /* 프로그레스 바 커스텀 */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    }

    /* 탭 스타일 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
        background-color: #f3f4f6;
        border-radius: 10px;
        padding: 0.5rem;
    }

    .stTabs [data-baseweb="tab"] {
        height: 50px;
        background-color: transparent;
        border-radius: 8px;
        color: #667eea;
        font-weight: 600;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }

    /* 배지 스타일 */
    .badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
        margin: 0 0.3rem;
    }

    .badge-buy {
        background: #10b981;
        color: white;
    }

    .badge-sell {
        background: #ef4444;
        color: white;
    }

    .badge-hold {
        background: #6b7280;
        color: white;
    }

    .badge-high {
        background: #fbbf24;
        color: white;
    }

    /* 사이드바 스타일 */
    .css-1d391kg {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }

    /* 사이드바 텍스트 흰색 유지 */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }

    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {
        color: white !important;
    }

    /* 알림 박스 */
    .info-box {
        background: white;
        color: #667eea;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
        font-weight: 600;
        border: 2px solid #667eea;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }

    /* 시장 지수 카드 */
    .market-index-card {
        background: white;
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
        border-left: 5px solid;
    }

    .market-index-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 20px rgba(0,0,0,0.15);
    }

    .market-index-card.up {
        border-left-color: #dc2626;
        background: linear-gradient(135deg, #ffffff 0%, #fee2e2 100%);
    }

    .market-index-card.down {
        border-left-color: #2563eb;
        background: linear-gradient(135deg, #ffffff 0%, #dbeafe 100%);
    }

    .market-index-name {
        font-size: 1.1rem;
        font-weight: 700;
        color: #374151;
        margin-bottom: 0.5rem;
    }

    .market-index-value {
        font-size: 2rem;
        font-weight: 900;
        margin: 0.5rem 0;
    }

    .market-index-value.up {
        color: #dc2626;
    }

    .market-index-value.down {
        color: #2563eb;
    }

    .market-index-change {
        font-size: 1rem;
        font-weight: 600;
    }

    .market-index-change.up {
        color: #dc2626;
    }

    .market-index-change.down {
        color: #2563eb;
    }

    /* 장 상태 표시 */
    .market-status {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        padding: 0.8rem 1.5rem;
        border-radius: 25px;
        display: inline-block;
        font-weight: 700;
        font-size: 1rem;
        box-shadow: 0 4px 10px rgba(16, 185, 129, 0.3);
        animation: pulse 2s ease-in-out infinite;
    }

    .market-status.closed {
        background: linear-gradient(135deg, #6b7280 0%, #4b5563 100%);
        box-shadow: 0 4px 10px rgba(107, 114, 128, 0.3);
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.8; }
    }

    /* 리스크 점수 */
    .risk-score {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 10px;
        font-weight: 700;
        font-size: 1.1rem;
    }

    .risk-low {
        background: #d1fae5;
        color: #065f46;
    }

    .risk-medium {
        background: #fef3c7;
        color: #92400e;
    }

    .risk-high {
        background: #fee2e2;
        color: #991b1b;
    }

    /* 성공률 배지 */
    .success-badge {
        background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%);
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.9rem;
        display: inline-block;
        box-shadow: 0 2px 8px rgba(251, 191, 36, 0.4);
    }

    /* 투자 비중 카드 */
    .investment-card {
        background: #f9fafb;
        border: 2px solid #e5e7eb;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
        transition: all 0.3s ease;
    }

    .investment-card:hover {
        border-color: #667eea;
        background: #f3f4f6;
    }

    .investment-card.recommended {
        border-color: #10b981;
        background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.2);
    }

    .investment-label {
        font-weight: 700;
        font-size: 1rem;
        color: #374151;
    }

    .investment-amount {
        font-size: 1.5rem;
        font-weight: 900;
        color: #667eea;
        margin: 0.3rem 0;
    }

    /* 가격 정보 강조 */
    .price-info {
        background: #f9fafb;
        border-left: 4px solid #667eea;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }

    .price-label {
        font-size: 0.85rem;
        color: #6b7280;
        font-weight: 600;
    }

    .price-value {
        font-size: 1.3rem;
        font-weight: 700;
        color: #1f2937;
    }
</style>
""", unsafe_allow_html=True)


# 장 상태 확인 함수
def get_market_status():
    """현재 시각 기준 장 상태 확인"""
    now = datetime.now()
    current_time = now.time()
    weekday = now.weekday()  # 0=월요일, 6=일요일

    # 주말 체크
    if weekday >= 5:  # 토요일, 일요일
        return {
            "is_open": False,
            "status": "장 마감",
            "message": "주말에는 거래가 없습니다",
            "next_open": "다음 월요일 09:00 개장"
        }

    # 장 시간 (09:00 ~ 15:30)
    from datetime import time
    market_open = time(9, 0)
    market_close = time(15, 30)

    if current_time < market_open:
        return {
            "is_open": False,
            "status": "장 시작 전",
            "message": f"오늘 {market_open.strftime('%H:%M')} 개장 예정",
            "next_open": f"오늘 {market_open.strftime('%H:%M')}"
        }
    elif current_time > market_close:
        return {
            "is_open": False,
            "status": "장 마감",
            "message": "오늘 거래가 종료되었습니다",
            "next_open": "내일 09:00 개장"
        }
    else:
        # 마감까지 남은 시간
        close_datetime = datetime.combine(now.date(), market_close)
        time_left = close_datetime - now
        minutes_left = int(time_left.total_seconds() / 60)

        return {
            "is_open": True,
            "status": "정규장 진행 중",
            "message": f"마감까지 {minutes_left}분 남음",
            "next_open": ""
        }


# 시장 지수 데이터 생성 (가짜 데이터)
def generate_market_indices():
    """코스피, 코스닥 지수 생성 (프로토타입용 가짜 데이터)"""
    # 실제로는 pykrx나 API로 실시간 데이터를 받아야 함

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


# 가격 차트 생성 함수
def create_price_chart(ticker_name, current_price):
    """간단한 가격 차트 (가짜 데이터)"""
    # 최근 30일 가격 데이터 생성
    dates = pd.date_range(end=datetime.now(), periods=30, freq='D')

    # 현재가 기준으로 랜덤 워크 생성
    np.random.seed(hash(ticker_name) % 1000)  # 종목별 고유 시드
    returns = np.random.normal(0.001, 0.02, 29)
    prices = [current_price]

    for ret in returns:
        prices.append(prices[-1] * (1 + ret))

    prices = prices[::-1]  # 역순으로 (과거 → 현재)

    # Plotly 차트
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=dates,
        y=prices,
        mode='lines',
        name='가격',
        line=dict(color='#667eea', width=2),
        fill='tozeroy',
        fillcolor='rgba(102, 126, 234, 0.1)'
    ))

    fig.update_layout(
        title=f"{ticker_name} 최근 30일 추이",
        xaxis_title="날짜",
        yaxis_title="가격 (₩)",
        height=250,
        margin=dict(l=0, r=0, t=40, b=0),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(size=10),
        showlegend=False
    )

    return fig


# 가짜 데이터 생성 함수 (개선)
def generate_mock_data():
    """리얼한 가짜 데이터 생성 v2"""

    stocks = [
        {"ticker": "005930", "name": "삼성전자", "sector": "반도체"},
        {"ticker": "000660", "name": "SK하이닉스", "sector": "반도체"},
        {"ticker": "042700", "name": "한미반도체", "sector": "반도체"},
        {"ticker": "039030", "name": "이오테크닉스", "sector": "반도체장비"},
        {"ticker": "000990", "name": "DB하이텍", "sector": "반도체"},
        {"ticker": "011070", "name": "LG이노텍", "sector": "전자부품"},
        {"ticker": "403870", "name": "HPSP", "sector": "반도체"},
    ]

    signals = []
    for stock in stocks:
        # ticker 기반 seed 설정으로 일관된 데이터 생성 (FastAPI에서 DB 조회 시뮬레이션)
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

        # 랜덤 신호 (ticker 기반 seed로 일관성 유지)
        signal_type = random.choice(["BUY", "SELL", "HOLD"])
        confidence = random.uniform(0.7, 0.95)

        # 기술적 지표 (가짜)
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

        # 리스크 점수 (1-10, 신뢰도와 변동성 기반)
        if signal_type == "HOLD":
            risk_score = random.randint(4, 7)
        elif confidence > 0.85:
            risk_score = random.randint(3, 6)  # 고신뢰도 = 저리스크
        else:
            risk_score = random.randint(5, 9)  # 저신뢰도 = 고리스크

        # 과거 성공률 (신뢰도 ±10% 범위)
        past_success_rate = min(95, max(65, confidence * 100 + random.uniform(-10, 10)))
        past_total_signals = random.randint(15, 35)
        past_success_count = int(past_total_signals * past_success_rate / 100)

        # 진입가 (현재가 ±2% 범위)
        if signal_type == "BUY":
            entry_price_recommended = int(current_price * random.uniform(0.985, 0.995))
            entry_price_max = int(current_price * 1.01)
        elif signal_type == "SELL":
            entry_price_recommended = int(current_price * random.uniform(1.005, 1.015))
            entry_price_max = int(current_price * 0.99)
        else:
            entry_price_recommended = current_price
            entry_price_max = current_price

        # 투자 비중 (1000만원 기준)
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

        # 예상 수익률 범위 (목표가 기준)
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
            # 새로 추가된 필드들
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

    # seed 리셋 (다른 랜덤 생성에 영향 주지 않도록)
    random.seed()
    np.random.seed(None)

    return pd.DataFrame(signals)


# 메인 앱
def main():
    # 헤더
    st.markdown('<div class="main-header">📊 오늘 주식, 살까? 말까?</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">🇰🇷 한국 주식 AI 매매 신호 예측 시스템</div>', unsafe_allow_html=True)

    # 업데이트 시간 & 장 상태
    now = datetime.now()
    market_status = get_market_status()

    col_time, col_status = st.columns([2, 1])
    with col_time:
        st.markdown(f'<div class="info-box">⏰ 마지막 업데이트: {now.strftime("%Y년 %m월 %d일 %H:%M:%S")} | 📡 실시간 AI 분석 중</div>', unsafe_allow_html=True)
    with col_status:
        status_class = "" if market_status["is_open"] else "closed"
        status_icon = "🟢" if market_status["is_open"] else "⚪"
        st.markdown(f'<div class="market-status {status_class}">{status_icon} {market_status["status"]}<br><small>{market_status["message"]}</small></div>', unsafe_allow_html=True)

    # 시장 지수 표시 (코스피, 코스닥)
    st.markdown("---")
    st.markdown("### 📈 시장 현황")

    market_indices = generate_market_indices()

    col_kospi, col_kosdaq = st.columns(2)

    with col_kospi:
        kospi = market_indices["KOSPI"]
        direction_class = "up" if kospi["is_up"] else "down"
        icon = "📈" if kospi["is_up"] else "📉"
        sign = "+" if kospi["is_up"] else ""

        st.markdown(f"""
        <div class="market-index-card {direction_class}">
            <div class="market-index-name">{icon} KOSPI (코스피)</div>
            <div class="market-index-value {direction_class}">{kospi["current"]:.2f}</div>
            <div class="market-index-change {direction_class}">
                {sign}{kospi["change"]:.2f} ({sign}{kospi["change_pct"]:.2f}%)
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_kosdaq:
        kosdaq = market_indices["KOSDAQ"]
        direction_class = "up" if kosdaq["is_up"] else "down"
        icon = "📈" if kosdaq["is_up"] else "📉"
        sign = "+" if kosdaq["is_up"] else ""

        st.markdown(f"""
        <div class="market-index-card {direction_class}">
            <div class="market-index-name">{icon} KOSDAQ (코스닥)</div>
            <div class="market-index-value {direction_class}">{kosdaq["current"]:.2f}</div>
            <div class="market-index-change {direction_class}">
                {sign}{kosdaq["change"]:.2f} ({sign}{kosdaq["change_pct"]:.2f}%)
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # 오늘의 주요 이슈 / 뉴스
    st.markdown("### 📰 오늘의 주요 이슈")

    news_col1, news_col2, news_col3 = st.columns(3)

    with news_col1:
        st.info("""
        **[15:30] SK하이닉스 HBM3E 공급 확대**

        SK하이닉스가 HBM3E 제품 공급을 확대한다고 발표. 외국인 순매수 급증.

        🔥 관련 종목: SK하이닉스
        """)

    with news_col2:
        st.info("""
        **[오늘] 삼성전자 목표주가 상향**

        KB증권이 삼성전자 목표주가를 23만원에서 25만원으로 상향 조정.

        ⭐ 관련 종목: 삼성전자
        """)

    with news_col3:
        st.info("""
        **[어제] AI 반도체 수요 급증**

        글로벌 AI 반도체 수요가 전년 대비 300% 증가. 한국 HBM 관련주 수혜 전망.

        💎 관련 섹터: 반도체
        """)

    st.markdown("---")

    # 사이드바
    with st.sidebar:
        st.markdown("## 👤 개인화 설정")
        st.markdown("---")

        # 포트폴리오 금액 설정
        portfolio_amount = st.number_input(
            "💰 투자 가능 금액 (원)",
            min_value=100000,
            max_value=100000000,
            value=10000000,
            step=100000,
            help="투자 비중 계산 기준 금액 (10만원 단위, +/- 버튼 사용 가능)",
            key="portfolio_number_input"
        )

        # 천단위 콤마로 표시
        st.markdown(f"**현재 설정**: ₩{portfolio_amount:,}")

        # 안내 메시지
        if portfolio_amount == 100000:
            st.info("💡 최소 금액입니다")
        elif portfolio_amount == 100000000:
            st.info("💡 최대 금액입니다")

        investment_style = st.radio(
            "📈 투자 성향",
            ["🔵 보수적", "⭐ 중립적", "🔥 공격적"],
            index=1,
            help="선택한 성향에 맞는 투자 비중을 추천합니다"
        )

        st.markdown("---")

        st.markdown("## ⚙️ 필터 설정")
        st.markdown("---")

        # 신호 필터
        st.markdown("### 📌 신호 선택")
        show_buy = st.checkbox("🟢 매수 신호", value=True)
        show_sell = st.checkbox("🔴 매도 신호", value=True)
        show_hold = st.checkbox("⚪ 보류 신호", value=False)

        st.markdown("---")

        # 신뢰도 필터
        st.markdown("### 🎯 신뢰도 필터")
        min_confidence = st.slider(
            "최소 신뢰도 (%)",
            min_value=70,
            max_value=95,
            value=75,
            step=5,
            help="선택한 신뢰도 이상의 신호만 표시합니다"
        )

        st.markdown("---")

        # 정렬 옵션
        st.markdown("### 📊 정렬 기준")
        sort_by = st.selectbox(
            "정렬",
            ["신뢰도 높은 순", "신뢰도 낮은 순", "수익률 높은 순", "종목명 순"],
            index=0
        )

        st.markdown("---")

        # 대상 종목
        st.markdown("### 📌 대상 종목 (HBM/AI)")
        st.info("""
        🔹 삼성전자
        🔹 SK하이닉스
        🔹 한미반도체
        🔹 이오테크닉스
        🔹 DB하이텍
        🔹 LG이노텍
        🔹 HPSP
        """)

        st.markdown("---")

        # 용어 설명
        with st.expander("📖 용어 설명"):
            st.markdown("""
            **골든크로스**: 단기 이동평균선이 장기 이동평균선을 상향 돌파하는 신호. 주가 상승 시작을 의미.

            **RSI (Relative Strength Index)**: 0~100 사이 값. 70 이상은 과매수 (조정 가능성), 30 이하는 과매도 (반등 가능성).

            **MACD**: 이동평균 수렴확산 지표. 양수면 상승 추세, 음수면 하락 추세.

            **진입가**: 매수를 시작하기 좋은 가격대.

            **손절가**: 손실을 제한하기 위해 반드시 팔아야 하는 가격.
            """)

        st.markdown("---")

        # 피드백 / 커뮤니티
        st.markdown("### 💬 피드백")
        user_feedback = st.text_area(
            "의견을 남겨주세요",
            placeholder="개선 아이디어, 버그 리포트, 원하는 기능 등...",
            height=100
        )
        if st.button("📤 피드백 보내기"):
            if user_feedback:
                st.success("피드백이 전송되었습니다! 감사합니다 🙏")
            else:
                st.warning("내용을 입력해주세요.")

        st.markdown("---")
        st.info("""
        ### ℹ️ 프로토타입 안내

        **현재 단계**: UI/UX 프로토타입 (Mock 데이터)

        **실제 운영 환경 (예정)**:
        - 📊 PostgreSQL에서 실시간 데이터 조회
        - 🚀 FastAPI로 REST API 제공
        - 🤖 LSTM/Transformer 모델로 예측
        - ⚡ Redis 캐싱으로 성능 최적화

        **개발 일정**:
        - Week 3: PostgreSQL & FastAPI 연동
        - Week 5: ML 모델 적용
        - Week 9: 실전 배포
        """)

    # 데이터 로드 (FastAPI 호출을 모방 - 실제 환경에서는 /api/stocks/top10 호출)
    # 프로토타입이므로 매번 generate_mock_data() 호출
    df = generate_mock_data()

    # 필터 적용
    filtered_signals = []
    if show_buy:
        filtered_signals.append("BUY")
    if show_sell:
        filtered_signals.append("SELL")
    if show_hold:
        filtered_signals.append("HOLD")

    df_filtered = df[
        (df['signal'].isin(filtered_signals)) &
        (df['confidence'] >= min_confidence / 100)
    ]

    # 정렬
    if sort_by == "신뢰도 높은 순":
        df_filtered = df_filtered.sort_values('confidence', ascending=False)
    elif sort_by == "신뢰도 낮은 순":
        df_filtered = df_filtered.sort_values('confidence', ascending=True)
    elif sort_by == "수익률 높은 순":
        df_filtered = df_filtered.sort_values('change_percent', ascending=False)
    else:
        df_filtered = df_filtered.sort_values('name')

    # 통계 카드 (4개, 더 크고 화려하게)
    col1, col2, col3, col4 = st.columns(4)

    buy_count = len(df[df['signal'] == 'BUY'])
    sell_count = len(df[df['signal'] == 'SELL'])
    hold_count = len(df[df['signal'] == 'HOLD'])
    avg_confidence = df['confidence'].mean() * 100

    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">🟢 매수 신호</div>
            <div class="metric-value" style="color: #10b981;">{buy_count}</div>
            <div class="metric-label">개 종목</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">🔴 매도 신호</div>
            <div class="metric-value" style="color: #ef4444;">{sell_count}</div>
            <div class="metric-label">개 종목</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">⚪ 보류 신호</div>
            <div class="metric-value" style="color: #6b7280;">{hold_count}</div>
            <div class="metric-label">개 종목</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">📊 평균 신뢰도</div>
            <div class="metric-value" style="color: #667eea;">{avg_confidence:.1f}%</div>
            <div class="metric-label">AI 정확도</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # 섹터별 비교 테이블
    st.markdown("### 💎 반도체 섹터 비교")

    # 매수 신호가 있는 종목만 비교
    df_buy_comp = df[df['signal'] == 'BUY'].sort_values('confidence', ascending=False)

    if len(df_buy_comp) > 0:
        comparison_data = []
        for idx, row in df_buy_comp.iterrows():
            comparison_data.append({
                "종목": row['name'],
                "신호": "🟢 매수",
                "신뢰도": f"{row['confidence']*100:.0f}%",
                "예상수익률": f"+{row['expected_return_max']:.1f}%",
                "리스크": f"{row['risk_score']}/10",
                "거래량": f"{row['volume_ratio']:.1f}x",
                "추천": "🔥" if row['confidence'] > 0.9 else ("⭐" if row['confidence'] > 0.85 else "")
            })

        if comparison_data:
            df_comp = pd.DataFrame(comparison_data)
            st.dataframe(df_comp, use_container_width=True, hide_index=True)
        else:
            st.info("현재 매수 추천 종목이 없습니다.")
    else:
        st.info("현재 매수 추천 종목이 없습니다.")

    st.markdown("<br>", unsafe_allow_html=True)

    # 탭으로 구분
    tab1, tab2, tab3 = st.tabs(["📋 전체 신호", "🟢 매수 추천", "🔴 매도 추천"])

    with tab1:
        st.markdown("### 📊 AI 예측 신호 전체 보기")

        if len(df_filtered) == 0:
            st.warning("⚠️ 필터 조건에 맞는 신호가 없습니다. 필터 설정을 조정해주세요.")
        else:
            # 신호 카드 표시 (Expander로 접기/펼치기)
            for idx, row in df_filtered.iterrows():
                # 카드 클래스
                if row['signal'] == "BUY":
                    card_class = "buy-card"
                    icon = "🟢"
                    badge_class = "badge-buy"
                elif row['signal'] == "SELL":
                    card_class = "sell-card"
                    icon = "🔴"
                    badge_class = "badge-sell"
                else:
                    card_class = "hold-card"
                    icon = "⚪"
                    badge_class = "badge-hold"

                # 리스크 레벨
                if row['risk_score'] <= 4:
                    risk_class = "risk-low"
                    risk_label = "저위험"
                elif row['risk_score'] <= 7:
                    risk_class = "risk-medium"
                    risk_label = "중위험"
                else:
                    risk_class = "risk-high"
                    risk_label = "고위험"

                # Expander 제목에 성공률 배지 추가
                success_badge_html = f'<span class="success-badge">🏆 과거 성공률 {row["past_success_rate"]:.0f}%</span>'

                # 시뮬레이션이 활성화된 경우 Expander를 열린 상태로 유지
                # idx는 매번 달라질 수 있으므로 ticker만 사용
                sim_key = f"sim_result_{row['ticker']}"
                if sim_key not in st.session_state:
                    st.session_state[sim_key] = None

                # 시뮬레이션이 활성화되어 있으면 Expander를 열림
                is_expanded = st.session_state[sim_key] is not None

                # Expander로 접기/펼치기
                with st.expander(f"{icon} **{row['name']}** ({row['ticker']}) - {row['signal']} {row['confidence']*100:.1f}%", expanded=is_expanded):
                    # 상단: 리스크 점수 & 과거 성공률
                    st.markdown(f"""
                    <div style="display: flex; gap: 1rem; align-items: center; margin-bottom: 1rem;">
                        <span class="risk-score {risk_class}">⚠️ 리스크: {row['risk_score']}/10 ({risk_label})</span>
                        {success_badge_html}
                    </div>
                    """, unsafe_allow_html=True)

                    st.markdown(f"**과거 성적 (최근 30일)**: {row['past_success_count']}건 성공 / {row['past_total_signals']}건 총 신호 ({row['past_success_rate']:.1f}%)")
                    st.markdown("---")

                    col1, col2 = st.columns([3, 2])

                    with col1:
                        # 가격 정보 (개선된 UI)
                        st.markdown("### 💰 가격 정보 & 진입 전략")

                        if row['signal'] == "BUY":
                            st.markdown(f"""
                            <div class="price-info">
                                <div class="price-label">현재가</div>
                                <div class="price-value">₩{row['current_price']:,}</div>
                            </div>
                            <div class="price-info" style="border-left-color: #10b981;">
                                <div class="price-label">✅ 추천 진입가</div>
                                <div class="price-value" style="color: #10b981;">₩{row['entry_price_recommended']:,} 이하</div>
                            </div>
                            <div class="price-info" style="border-left-color: #f59e0b;">
                                <div class="price-label">⚠️ 최대 진입가</div>
                                <div class="price-value" style="color: #f59e0b;">₩{row['entry_price_max']:,} 까지</div>
                            </div>
                            <div class="price-info" style="border-left-color: #10b981;">
                                <div class="price-label">🎯 목표가</div>
                                <div class="price-value" style="color: #10b981;">₩{row['target_price']:,} ({row['change_percent']:+.1f}%)</div>
                            </div>
                            <div class="price-info" style="border-left-color: #ef4444;">
                                <div class="price-label">🛑 손절가</div>
                                <div class="price-value" style="color: #ef4444;">₩{row['stop_loss']:,}</div>
                            </div>
                            """, unsafe_allow_html=True)

                            st.markdown("### 💼 추천 투자 비중 (1,000만원 기준)")
                            st.markdown(f"""
                            <div class="investment-card">
                                <div class="investment-label">🔵 보수적</div>
                                <div class="investment-amount">₩{row['conservative_amount']:,}</div>
                                <div class="price-label">포트폴리오 {row['conservative_pct']}%</div>
                            </div>
                            <div class="investment-card recommended">
                                <div class="investment-label">⭐ 중립적 (추천)</div>
                                <div class="investment-amount">₩{row['moderate_amount']:,}</div>
                                <div class="price-label">포트폴리오 {row['moderate_pct']}%</div>
                            </div>
                            <div class="investment-card">
                                <div class="investment-label">🔥 공격적</div>
                                <div class="investment-amount">₩{row['aggressive_amount']:,}</div>
                                <div class="price-label">포트폴리오 {row['aggressive_pct']}%</div>
                            </div>
                            """, unsafe_allow_html=True)

                            st.markdown(f"**💡 예상 수익률**: {row['expected_return_min']:+.1f}% ~ {row['expected_return_max']:+.1f}%")

                        elif row['signal'] == "SELL":
                            st.markdown(f"""
                            <div class="price-info">
                                <div class="price-label">현재가</div>
                                <div class="price-value">₩{row['current_price']:,}</div>
                            </div>
                            <div class="price-info" style="border-left-color: #ef4444;">
                                <div class="price-label">🎯 목표 매도가</div>
                                <div class="price-value" style="color: #ef4444;">₩{row['target_price']:,} ({row['change_percent']:+.1f}%)</div>
                            </div>
                            """, unsafe_allow_html=True)
                            st.warning("⚠️ 매도 신호: 보유 중이라면 청산 고려")

                        else:  # HOLD
                            st.markdown(f"""
                            <div class="price-info">
                                <div class="price-label">현재가</div>
                                <div class="price-value">₩{row['current_price']:,}</div>
                            </div>
                            """, unsafe_allow_html=True)
                            st.info("💡 관망 추천: 추세가 명확해질 때까지 대기")

                        # 신뢰도 프로그레스 바
                        st.markdown("### 🎯 AI 신뢰도")
                        st.progress(row['confidence'])
                        st.caption(f"{row['confidence']*100:.1f}% 신뢰도")

                        # 예측 근거
                        st.markdown("### 📝 예측 근거")
                        st.info(row['reason'])

                        # 기술적 지표
                        st.markdown("### 📊 기술적 지표")
                        col_a, col_b, col_c = st.columns(3)
                        with col_a:
                            st.metric("RSI", row['rsi'])
                        with col_b:
                            st.metric("MACD", row['macd'])
                        with col_c:
                            st.metric("거래량 비율", f"{row['volume_ratio']:.1f}x")

                    with col2:
                        # 가격 차트
                        fig = create_price_chart(row['name'], row['current_price'])
                        st.plotly_chart(fig, use_container_width=True)

                        # 배지
                        st.markdown(f'<span class="badge {badge_class}">{row["signal"]}</span>', unsafe_allow_html=True)
                        st.markdown(f'<span class="badge" style="background: #8b5cf6; color: white;">{row["sector"]}</span>', unsafe_allow_html=True)

                        # Quick Action 버튼
                        st.markdown("---")
                        st.markdown("**⚡ 빠른 행동**")

                        # 빠른 행동 버튼들
                        watchlist_key = f"watchlist_{row['ticker']}"
                        alert_key = f"alert_{row['ticker']}"

                        # 세션 상태 초기화
                        if watchlist_key not in st.session_state:
                            st.session_state[watchlist_key] = False
                        if alert_key not in st.session_state:
                            st.session_state[alert_key] = False

                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.session_state[watchlist_key]:
                                # 이미 추가된 경우
                                st.button(f"✅ 관심종목 추가됨", key=f"watchlist_btn_{row['ticker']}_{idx}", disabled=True, use_container_width=True)
                            else:
                                # 추가 버튼
                                if st.button(f"📌 관심종목", key=f"watchlist_btn_{row['ticker']}_{idx}", use_container_width=True):
                                    st.session_state[watchlist_key] = True
                                    st.rerun()

                        with col_btn2:
                            if st.session_state[alert_key]:
                                # 이미 설정된 경우
                                st.button(f"🔔 알림 설정됨", key=f"alert_btn_{row['ticker']}_{idx}", disabled=True, use_container_width=True)
                            else:
                                # 설정 버튼
                                if st.button(f"🔔 알림설정", key=f"alert_btn_{row['ticker']}_{idx}", use_container_width=True):
                                    st.session_state[alert_key] = True
                                    st.rerun()

                        # 시뮬레이션 버튼 및 결과 표시
                        st.markdown("---")

                        if row['signal'] == "BUY":
                            # 시뮬레이션 결과가 있으면 먼저 표시
                            if st.session_state[sim_key] and st.session_state[sim_key]['type'] == 'BUY':
                                result = st.session_state[sim_key]
                                st.info(f"""
**💰 매수 시뮬레이션 결과**
- 종목: {result['name']}
- 추천 진입가: ₩{result['entry_price']:,} 이하
- 투자 금액: ₩{result['amount']:,} (중립적 배분)
- 예상 수익: ₩{result['expected_profit']:,} (+{result['expected_return']:.1f}%)
- 예상 총액: ₩{result['amount'] + result['expected_profit']:,}

✅ 시뮬레이션 완료! 실제 매매는 신중하게 결정하세요.
                                """)
                                # 닫기 버튼
                                if st.button("❌ 닫기", key=f"close_sim_{row['ticker']}_{idx}"):
                                    st.session_state[sim_key] = None
                                    st.rerun()
                            else:
                                # 시뮬레이션 버튼
                                if st.button(f"💰 매수 시뮬레이션", key=f"sim_{row['ticker']}_{idx}", use_container_width=True):
                                    st.session_state[sim_key] = {
                                        'type': 'BUY',
                                        'name': row['name'],
                                        'entry_price': row['entry_price_recommended'],
                                        'amount': row['moderate_amount'],
                                        'expected_profit': int(row['moderate_amount'] * row['expected_return_max'] / 100),
                                        'expected_return': row['expected_return_max']
                                    }
                                    st.rerun()

                        elif row['signal'] == "SELL":
                            # 시뮬레이션 결과가 있으면 먼저 표시
                            if st.session_state[sim_key] and st.session_state[sim_key]['type'] == 'SELL':
                                result = st.session_state[sim_key]
                                st.warning(f"""
**💵 매도 시뮬레이션 결과**
- 종목: {result['name']}
- 현재가: ₩{result['current_price']:,}
- 목표 매도가: ₩{result['target_price']:,}
- 예상 손실: {result['change_percent']:.1f}%

⚠️ 보유 중이라면 ₩{result['current_price']:,} 근처에서 청산을 고려하세요.
                                """)
                                # 닫기 버튼
                                if st.button("❌ 닫기", key=f"close_sim_{row['ticker']}_{idx}"):
                                    st.session_state[sim_key] = None
                                    st.rerun()
                            else:
                                # 시뮬레이션 버튼
                                if st.button(f"💵 매도 시뮬레이션", key=f"sim_{row['ticker']}_{idx}", use_container_width=True):
                                    st.session_state[sim_key] = {
                                        'type': 'SELL',
                                        'name': row['name'],
                                        'current_price': row['current_price'],
                                        'target_price': row['target_price'],
                                        'change_percent': row['change_percent']
                                    }
                                    st.rerun()

    with tab2:
        st.markdown("### 🟢 매수 추천 종목")
        df_buy = df_filtered[df_filtered['signal'] == 'BUY']

        if len(df_buy) == 0:
            st.info("현재 매수 신호가 없습니다.")
        else:
            for idx, row in df_buy.iterrows():
                with st.expander(f"🟢 **{row['name']}** - 신뢰도 {row['confidence']*100:.1f}%", expanded=True):
                    col1, col2 = st.columns([2, 1])

                    with col1:
                        st.markdown(f"**현재가**: ₩{row['current_price']:,}")
                        st.markdown(f"**목표가**: ₩{row['target_price']:,} ({row['change_percent']:+.1f}%)")
                        st.progress(row['confidence'])
                        st.info(row['reason'])

                    with col2:
                        fig = create_price_chart(row['name'], row['current_price'])
                        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.markdown("### 🔴 매도 추천 종목")
        df_sell = df_filtered[df_filtered['signal'] == 'SELL']

        if len(df_sell) == 0:
            st.info("현재 매도 신호가 없습니다.")
        else:
            for idx, row in df_sell.iterrows():
                with st.expander(f"🔴 **{row['name']}** - 신뢰도 {row['confidence']*100:.1f}%", expanded=True):
                    col1, col2 = st.columns([2, 1])

                    with col1:
                        st.markdown(f"**현재가**: ₩{row['current_price']:,}")
                        st.markdown(f"**목표가**: ₩{row['target_price']:,} ({row['change_percent']:+.1f}%)")
                        st.progress(row['confidence'])
                        st.warning(row['reason'])

                    with col2:
                        fig = create_price_chart(row['name'], row['current_price'])
                        st.plotly_chart(fig, use_container_width=True)

    # 푸터
    st.markdown("---")
    st.markdown("### 📌 주의사항")
    st.warning("""
    ⚠️ **투자 경고**
    - 이 시스템은 참고용이며, 투자 손실에 대한 책임은 투자자 본인에게 있습니다.
    - 실제 매매 전 반드시 추가 검증을 하시기 바랍니다.
    - 프로토타입 단계로 가짜 데이터를 사용 중입니다.
    """)

    st.markdown("---")
    st.markdown('<p style="text-align: center; color: #667eea; font-size: 0.9rem; font-weight: 500;">© 2026 Stock Trading Discriminator | Made with Streamlit 💜</p>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
