"""
푸터 컴포넌트
주의사항 및 저작권 정보
"""

import streamlit as st


def render_footer():
    """푸터 렌더링 (주의사항 + 저작권)"""
    st.markdown("---")
    st.markdown("### 📌 주의사항")
    st.warning("""
    ⚠️ **투자 경고**
    - 이 시스템은 참고용이며, 투자 손실에 대한 책임은 투자자 본인에게 있습니다.
    - 실제 매매 전 반드시 추가 검증을 하시기 바랍니다.
    - 프로토타입 단계로 가짜 데이터를 사용 중입니다.
    """)

    st.markdown("---")
    st.markdown(
        '<p style="text-align: center; color: #667eea; font-size: 0.9rem; font-weight: 500;">© 2026 Stock Trading Discriminator | Made with Streamlit 💜</p>',
        unsafe_allow_html=True
    )
