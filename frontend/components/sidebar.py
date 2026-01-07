"""
사이드바 컴포넌트
개인화 설정, 관심종목, 알림, 피드백 등
"""

import streamlit as st
import pandas as pd


def render_sidebar(df: pd.DataFrame):
    """
    사이드바 렌더링

    Args:
        df: 신호 데이터프레임 (관심종목 조회용)
    """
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

        # 관심종목 목록
        _render_watchlist(df)

        # 알림 설정 목록
        _render_alerts(df)

        st.markdown("---")

        # 대상 업종
        st.markdown("### 📌 대상 업종")
        st.info("""
        💎 **반도체** (6종목)
        🔋 **2차전지** (4종목)
        💊 **바이오** (3종목)
        🌐 **인터넷** (3종목)
        💰 **금융** (2종목)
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

        # 피드백
        _render_feedback_section()

        st.markdown("---")

        # 프로토타입 안내
        st.info("""
        ### ℹ️ 프로토타입 안내

        **현재 단계**: UI/UX 프로토타입 (Mock 데이터)

        **실제 운영 환경 (예정)**:
        - 📊 PostgreSQL에서 실시간 데이터 조회
        - 🚀 FastAPI로 REST API 제공
        - 🤖 LSTM/Transformer 모델로 예측
        - ⚡ Redis 캐싱으로 성능 최적화
        - 🔔 **알림 기능**: 이메일/푸시 알림 (매수/매도 신호 발생 시)
        - 📌 **관심종목**: PostgreSQL DB 저장 및 마이페이지 제공

        **개발 일정**:
        - Week 3: PostgreSQL & FastAPI 연동
        - Week 5: ML 모델 적용
        - Week 7: 알림 시스템 (이메일/푸시)
        - Week 9: 실전 배포
        """)


def _render_watchlist(df: pd.DataFrame):
    """관심종목 렌더링"""
    st.markdown("## 📌 내 관심종목")
    watchlist_items = [key.replace("watchlist_", "") for key in st.session_state.keys()
                      if key.startswith("watchlist_") and st.session_state[key] == True]

    if len(watchlist_items) > 0:
        for ticker in watchlist_items:
            # df에서 종목명 찾기
            stock_info = df[df['ticker'] == ticker]
            stock_name = stock_info['name'].values[0] if len(stock_info) > 0 else ticker

            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{stock_name}**")
                st.caption(f"📌 {ticker}")
            with col2:
                if st.button("🗑️", key=f"remove_watchlist_{ticker}"):
                    st.session_state[f"watchlist_{ticker}"] = False
                    st.rerun()
    else:
        st.info("관심종목이 없습니다")


def _render_alerts(df: pd.DataFrame):
    """알림 설정 렌더링"""
    st.markdown("## 🔔 알림 설정 종목")
    alert_items = [key.replace("alert_", "") for key in st.session_state.keys()
                  if key.startswith("alert_") and st.session_state[key] == True]

    if len(alert_items) > 0:
        for ticker in alert_items:
            # df에서 종목명 찾기
            stock_info = df[df['ticker'] == ticker]
            stock_name = stock_info['name'].values[0] if len(stock_info) > 0 else ticker

            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{stock_name}**")
                st.caption(f"🔔 {ticker}")
            with col2:
                if st.button("🗑️", key=f"remove_alert_{ticker}"):
                    st.session_state[f"alert_{ticker}"] = False
                    st.rerun()

        st.caption("💡 실제 운영 시: 매수/매도 신호 발생 시 이메일/푸시 알림")
    else:
        st.info("알림 설정된 종목이 없습니다")


def _render_feedback_section():
    """피드백 섹션 렌더링"""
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
