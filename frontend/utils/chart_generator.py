"""
차트 생성 유틸리티
Plotly를 사용한 주식 차트 생성
"""

import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime


def create_price_chart(ticker_name: str, current_price: float, days: int = 30):
    """
    간단한 가격 차트 생성 (Mock 데이터)

    Args:
        ticker_name: 종목명
        current_price: 현재가
        days: 차트에 표시할 일수 (기본 30일)

    Returns:
        plotly Figure 객체
    """
    # 최근 N일 가격 데이터 생성
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')

    # 현재가 기준으로 랜덤 워크 생성
    np.random.seed(hash(ticker_name) % 1000)  # 종목별 고유 시드
    returns = np.random.normal(0.001, 0.02, days - 1)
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
        title=f"{ticker_name} 최근 {days}일 추이",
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
