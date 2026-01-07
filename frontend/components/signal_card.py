"""
신호 카드 컴포넌트
개별 주식 신호 카드 렌더링 (매수/매도/보류)
"""

import streamlit as st
from frontend.utils.chart_generator import create_price_chart


def render_signal_card(row, idx: int):
    """
    단일 신호 카드 렌더링

    Args:
        row: pandas Series (신호 데이터 행)
        idx: 인덱스 (고유 키 생성용)
    """
    # 카드 클래스 결정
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

    # 리스크 레벨 결정
    if row['risk_score'] <= 4:
        risk_class = "risk-low"
        risk_label = "저위험"
    elif row['risk_score'] <= 7:
        risk_class = "risk-medium"
        risk_label = "중위험"
    else:
        risk_class = "risk-high"
        risk_label = "고위험"

    # 시뮬레이션 결과 세션 키
    sim_key = f"sim_result_{row['ticker']}"
    if sim_key not in st.session_state:
        st.session_state[sim_key] = None

    # 시뮬레이션이 활성화되어 있으면 Expander 열림
    is_expanded = st.session_state[sim_key] is not None

    # Expander로 접기/펼치기
    with st.expander(f"{icon} **{row['name']}** ({row['ticker']}) - {row['signal']} {row['confidence']*100:.1f}%", expanded=is_expanded):
        # 상단: 리스크 점수 & 과거 성공률
        success_badge_html = f'<span class="success-badge">🏆 과거 성공률 {row["past_success_rate"]:.0f}%</span>'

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
            _render_price_info(row)
            _render_confidence(row)
            _render_reason(row)
            _render_technical_indicators(row)

        with col2:
            _render_chart_and_badges(row, badge_class)
            _render_quick_actions(row, idx)


def _render_price_info(row):
    """가격 정보 및 진입 전략 렌더링"""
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


def _render_confidence(row):
    """신뢰도 프로그레스 바 렌더링"""
    st.markdown("### 🎯 AI 신뢰도")
    st.progress(row['confidence'])
    st.caption(f"{row['confidence']*100:.1f}% 신뢰도")


def _render_reason(row):
    """예측 근거 렌더링"""
    st.markdown("### 📝 예측 근거")
    st.info(row['reason'])


def _render_technical_indicators(row):
    """기술적 지표 렌더링"""
    st.markdown("### 📊 기술적 지표")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.metric("RSI", row['rsi'])
    with col_b:
        st.metric("MACD", row['macd'])
    with col_c:
        st.metric("거래량 비율", f"{row['volume_ratio']:.1f}x")


def _render_chart_and_badges(row, badge_class):
    """차트 및 배지 렌더링"""
    # 가격 차트
    fig = create_price_chart(row['name'], row['current_price'])
    st.plotly_chart(fig, use_container_width=True)

    # 배지
    st.markdown(f'<span class="badge {badge_class}">{row["signal"]}</span>', unsafe_allow_html=True)
    st.markdown(f'<span class="badge" style="background: #8b5cf6; color: white;">{row["sector"]}</span>', unsafe_allow_html=True)


def _render_quick_actions(row, idx):
    """빠른 행동 버튼 렌더링 (관심종목, 알림, 시뮬레이션)"""
    st.markdown("---")
    st.markdown("**⚡ 빠른 행동**")

    # 세션 키
    watchlist_key = f"watchlist_{row['ticker']}"
    alert_key = f"alert_{row['ticker']}"
    sim_key = f"sim_result_{row['ticker']}"

    # 세션 초기화
    if watchlist_key not in st.session_state:
        st.session_state[watchlist_key] = False
    if alert_key not in st.session_state:
        st.session_state[alert_key] = False

    # 관심종목 & 알림 버튼
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.session_state[watchlist_key]:
            st.button(f"✅ 관심종목 추가됨", key=f"watchlist_btn_{row['ticker']}_{idx}", disabled=True, use_container_width=True)
        else:
            if st.button(f"📌 관심종목", key=f"watchlist_btn_{row['ticker']}_{idx}", use_container_width=True):
                st.session_state[watchlist_key] = True
                st.rerun()

    with col_btn2:
        if st.session_state[alert_key]:
            st.button(f"🔔 알림 설정됨", key=f"alert_btn_{row['ticker']}_{idx}", disabled=True, use_container_width=True)
        else:
            if st.button(f"🔔 알림설정", key=f"alert_btn_{row['ticker']}_{idx}", use_container_width=True):
                st.session_state[alert_key] = True
                st.rerun()

    # 시뮬레이션 버튼
    st.markdown("---")

    if row['signal'] == "BUY":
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
            if st.button("❌ 닫기", key=f"close_sim_{row['ticker']}_{idx}"):
                st.session_state[sim_key] = None
                st.rerun()
        else:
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
            if st.button("❌ 닫기", key=f"close_sim_{row['ticker']}_{idx}"):
                st.session_state[sim_key] = None
                st.rerun()
        else:
            if st.button(f"💵 매도 시뮬레이션", key=f"sim_{row['ticker']}_{idx}", use_container_width=True):
                st.session_state[sim_key] = {
                    'type': 'SELL',
                    'name': row['name'],
                    'current_price': row['current_price'],
                    'target_price': row['target_price'],
                    'change_percent': row['change_percent']
                }
                st.rerun()


def render_signal_cards(df_filtered):
    """
    전체 신호 카드 리스트 렌더링

    Args:
        df_filtered: 필터링된 신호 데이터프레임
    """
    st.markdown("### 📊 AI 예측 신호 전체 보기")

    if len(df_filtered) == 0:
        st.warning("⚠️ 필터 조건에 맞는 신호가 없습니다. 필터 설정을 조정해주세요.")
    else:
        for idx, row in df_filtered.iterrows():
            render_signal_card(row, idx)
