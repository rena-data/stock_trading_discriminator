"""
통계 카드 컴포넌트
매수/매도/보류 신호 개수, 평균 신뢰도 표시
"""

import streamlit as st
import pandas as pd


def render_metrics_cards(df: pd.DataFrame):
    """
    통계 카드 렌더링

    Args:
        df: 신호 데이터프레임 (전체 데이터)
    """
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
