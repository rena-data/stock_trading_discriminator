"""
헤더 컴포넌트
메인 헤더, 서브 헤더, 업데이트 시간 표시
"""

import streamlit as st
from datetime import datetime


def render_header():
    """메인 헤더 렌더링"""
    st.markdown('<div class="main-header">📊 오늘 주식, 살까? 말까?</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">🇰🇷 한국 주식 AI 매매 신호 예측 시스템</div>', unsafe_allow_html=True)


def render_update_time_and_status(market_status: dict):
    """
    업데이트 시간 및 장 상태 렌더링

    Args:
        market_status: 시장 상태 딕셔너리
            - is_open: 장 개장 여부
            - status: 장 상태
            - message: 상세 메시지
    """
    now = datetime.now()

    col_time, col_status = st.columns([2, 1])

    with col_time:
        st.markdown(
            f'<div class="info-box">⏰ 마지막 업데이트: {now.strftime("%Y년 %m월 %d일 %H:%M:%S")} | 📡 실시간 AI 분석 중</div>',
            unsafe_allow_html=True
        )

    with col_status:
        status_class = "" if market_status["is_open"] else "closed"
        status_icon = "🟢" if market_status["is_open"] else "⚪"
        st.markdown(
            f'<div class="market-status {status_class}">{status_icon} {market_status["status"]}<br><small>{market_status["message"]}</small></div>',
            unsafe_allow_html=True
        )
