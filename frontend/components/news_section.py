"""
뉴스 섹션 컴포넌트
오늘의 주요 이슈 표시
"""

import streamlit as st


def render_news_section():
    """오늘의 주요 이슈 렌더링"""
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
