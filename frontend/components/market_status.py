"""
시장 현황 컴포넌트
코스피, 코스닥 지수 카드 표시
"""

import streamlit as st


def render_market_indices(market_indices: dict):
    """
    시장 지수 카드 렌더링 (코스피, 코스닥)

    Args:
        market_indices: 시장 지수 딕셔너리
            - KOSPI: {current, change, change_pct, is_up}
            - KOSDAQ: {current, change, change_pct, is_up}
    """
    st.markdown("---")
    st.markdown("### 📈 시장 현황")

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
