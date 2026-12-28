"""
헤더 컴포넌트
기관 리서치 데스크 스타일 메인 헤더, 업데이트 시간 및 장 상태 배너
"""

import html
from datetime import datetime

import streamlit as st


def render_header():
    """메인 헤더 렌더링"""
    st.markdown(
        '<div class="terminal-hero">'
        '<div class="terminal-hero-eyebrow">'
        '<span class="terminal-pulse-dot"></span>'
        'QUANT RESEARCH TERMINAL · KRX SEMICONDUCTOR AI'
        '</div>'
        '<div class="main-header">Stock Signal AI · 오늘 주식, 살까? 말까?</div>'
        '<div class="sub-header">'
        'PyTorch LSTM · 멀티팩터 앙상블 · ATR 동적 리스크 관리 기반 한국 반도체 AI 매매 신호 데스크'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )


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
    is_open = bool(market_status.get("is_open"))
    status_text = html.escape(str(market_status.get("status", "")))
    message_text = html.escape(str(market_status.get("message", "")))
    status_class = "" if is_open else "closed"
    dot_class = "is-open" if is_open else "is-closed"

    col_time, col_status = st.columns([2.2, 1])

    with col_time:
        st.markdown(
            f'<div class="info-box">'
            f'<span class="info-box-tag">LIVE FEED</span>'
            f'<span>마지막 업데이트 <strong>{now.strftime("%Y.%m.%d %H:%M:%S")}</strong></span>'
            f'<span class="info-box-sep">·</span>'
            f'<span>실시간 AI 퀀트 시그널 엔진 가동 중</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with col_status:
        st.markdown(
            f'<div class="market-status {status_class}">'
            f'<div class="market-status-head">'
            f'<span class="market-status-dot {dot_class}"></span>'
            f'<span>{status_text}</span>'
            f'</div>'
            f'<small>{message_text}</small>'
            f'</div>',
            unsafe_allow_html=True,
        )
