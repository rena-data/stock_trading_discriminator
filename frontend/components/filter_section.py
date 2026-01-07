"""
필터 섹션 컴포넌트
신호 선택, 신뢰도, 정렬, 투자성향, 업종 필터
"""

import streamlit as st


def render_filters():
    """
    필터 UI 렌더링 및 필터 값 반환

    Returns:
        dict: 필터 설정값
            - show_buy, show_sell, show_hold: 신호 필터
            - min_confidence: 최소 신뢰도
            - sort_by: 정렬 기준
            - investment_style: 투자 성향
            - sectors: 선택된 업종 리스트
    """
    st.markdown("### ⚙️ 필터 옵션")

    col_f1, col_f2, col_f3, col_f4, col_f5 = st.columns([2, 2, 2, 2, 2])

    with col_f1:
        with st.expander("📌 신호선택"):
            show_buy = st.checkbox("🟢 매수", value=True, key="filter_buy")
            show_sell = st.checkbox("🔴 매도", value=True, key="filter_sell")
            show_hold = st.checkbox("⚪ 보류", value=False, key="filter_hold")

    with col_f2:
        with st.expander("🎯 신뢰도"):
            min_confidence = st.radio(
                "최소 신뢰도",
                [70, 75, 80, 85, 90, 95],
                index=1,
                key="filter_confidence",
                format_func=lambda x: f"{x}% 이상"
            )

    with col_f3:
        with st.expander("📊 정렬기준"):
            sort_by = st.radio(
                "정렬",
                ["신뢰도 높은 순", "신뢰도 낮은 순", "수익률 높은 순", "종목명 순"],
                index=0,
                key="filter_sort"
            )

    with col_f4:
        with st.expander("📈 투자성향"):
            investment_style = st.radio(
                "성향",
                ["🔵 보수적", "⭐ 중립적", "🔥 공격적"],
                index=1,
                key="filter_investment_style"
            )

    with col_f5:
        with st.expander("🏢 업종필터"):
            show_semiconductor = st.checkbox("💎 반도체", value=True, key="sector_semiconductor")
            show_battery = st.checkbox("🔋 2차전지", value=True, key="sector_battery")
            show_bio = st.checkbox("💊 바이오", value=True, key="sector_bio")
            show_internet = st.checkbox("🌐 인터넷", value=True, key="sector_internet")
            show_finance = st.checkbox("💰 금융", value=True, key="sector_finance")

    st.markdown("<br>", unsafe_allow_html=True)

    # 선택된 업종 리스트 생성
    sectors = []
    if show_semiconductor:
        sectors.append("반도체")
    if show_battery:
        sectors.append("2차전지")
    if show_bio:
        sectors.append("바이오")
    if show_internet:
        sectors.append("인터넷")
    if show_finance:
        sectors.append("금융")

    return {
        "show_buy": show_buy,
        "show_sell": show_sell,
        "show_hold": show_hold,
        "min_confidence": min_confidence,
        "sort_by": sort_by,
        "investment_style": investment_style,
        "sectors": sectors
    }
