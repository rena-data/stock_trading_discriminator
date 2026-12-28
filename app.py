"""
오늘 주식, 살까? 말까? - Streamlit 프론트엔드 v3.0 (리팩토링)
한국 주식 AI 매매 신호 예측 시스템

컴포넌트 기반 아키텍처
- frontend/components: UI 컴포넌트
- frontend/utils: 유틸리티 함수
- frontend/services: API 클라이언트 (향후 FastAPI 연동)
"""

import html

import pandas as pd
import streamlit as st

from frontend.components.backtest_simulator import render_backtest_simulator
from frontend.components.comparison_table import render_comparison_table
from frontend.components.filter_section import render_filters
from frontend.components.footer import render_footer

# 컴포넌트 import
from frontend.components.header import render_header, render_update_time_and_status
from frontend.components.market_status import render_market_indices
from frontend.components.metrics_cards import render_metrics_cards
from frontend.components.news_section import render_news_section
from frontend.components.portfolio_backtest_panel import render_portfolio_backtest_panel
from frontend.components.sidebar import render_sidebar
from frontend.components.signal_card import render_signal_cards
from frontend.components.strategic_quant_panel import render_strategic_quant_panel

# 유틸리티 import
from frontend.utils.market_utils import get_market_status
from frontend.utils.mock_data import generate_market_indices, generate_mock_signals
from frontend.utils.model_data_service import (
    generate_real_signals,
    get_backtest_summary,
    get_model_info,
)

# ========== 페이지 설정 ==========
st.set_page_config(
    page_title="오늘 주식, 살까? 말까?",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ========== CSS 로드 ==========
with open('frontend/assets/premium_dark_theme.css', 'r', encoding='utf-8') as f:
    css_content = f.read()

st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)


# ========== 메인 앱 ==========
def main():
    """메인 애플리케이션"""

    # 1. 헤더
    render_header()

    # 2. 업데이트 시간 & 장 상태
    market_status = get_market_status()
    render_update_time_and_status(market_status)

    # 3. 시장 지수
    market_indices = generate_market_indices()
    render_market_indices(market_indices)

    # 4. 뉴스 섹션
    render_news_section()

    # 5. 데이터 로드 (실제 모델 데이터 또는 Mock 데이터)
    try:
        df = generate_real_signals()
        if df is None or df.empty or "signal" not in df.columns:
            raise ValueError("백엔드 API 미연결 또는 빈 시그널 응답")
        data_source = "실제 모델 v2"

        # 모델 정보 및 백테스팅 요약
        model_info = get_model_info()
        backtest_summary = get_backtest_summary()

        _render_institutional_kpi_strip(model_info, backtest_summary, data_source)
    except Exception:
        df = generate_mock_signals()
        data_source = "로컬 시뮬레이션 (Mock)"
        _render_institutional_kpi_strip(
            {"version": "v2 (Demo)", "test_f1": 64.2, "test_recall": 78.5},
            None,
            data_source,
        )

    # 6. 사이드바
    render_sidebar(df)

    # 7. 필터 옵션
    filters = render_filters()

    # 8. 필터 적용
    df_filtered = apply_filters(df, filters)

    # 9. 통계 카드
    render_metrics_cards(df)

    # 10. 비교 테이블
    render_comparison_table(df)

    # 11. 탭으로 구분된 신호 카드
    kospi_current = market_indices.get("KOSPI", {}).get("current") if isinstance(market_indices, dict) else None
    render_tabs_with_signals(df_filtered, df_all=df, benchmark_value=kospi_current)

    # 12. 푸터
    render_footer()


def _render_institutional_kpi_strip(
    model_info: dict,
    backtest_summary: dict | None,
    data_source: str,
) -> None:
    """모델 메타데이터 및 백테스팅 핵심 지표를 단일 행 KPI 스트립으로 렌더링."""
    version_text = str(model_info.get("version", "-"))
    source_text = str(data_source)
    test_f1 = float(model_info.get("test_f1", 0.0))
    test_recall = float(model_info.get("test_recall", 0.0))

    items = [
        (
            "Model",
            version_text,
            "accent",
            source_text,
        ),
        (
            "Test F1 / Recall",
            f"{test_f1:.2f}%",
            "",
            f"Recall {test_recall:.1f}%",
        ),
    ]

    if backtest_summary:
        avg_return = float(backtest_summary.get("avg_return", 0.0))
        avg_sharpe = float(backtest_summary.get("avg_sharpe", 0.0))
        profitable = int(backtest_summary.get("profitable_stocks", 0))
        total = int(backtest_summary.get("total_stocks", 0))
        win_rate = float(backtest_summary.get("win_rate", 0.0))
        return_cls = "up" if avg_return >= 0 else "down"

        items.extend(
            [
                (
                    "1.5Y Avg Return",
                    f"{avg_return:+.2f}%",
                    return_cls,
                    "Backtest Mean",
                ),
                (
                    "Avg Sharpe",
                    f"{avg_sharpe:.2f}",
                    "",
                    "Risk-Adjusted",
                ),
                (
                    "Win Rate",
                    f"{win_rate:.1f}%",
                    "accent",
                    f"{profitable}/{total} stocks",
                ),
            ]
        )

    cells_html = "".join(
        (
            '<div class="kpi-strip-item">'
            f'<div class="kpi-strip-label">{html.escape(label)}</div>'
            f'<div class="kpi-strip-value {html.escape(value_cls)}">{html.escape(value)}</div>'
            f'<div class="kpi-strip-sub">{html.escape(sub)}</div>'
            "</div>"
        )
        for label, value, value_cls, sub in items
    )
    st.markdown(f'<div class="kpi-summary-strip">{cells_html}</div>', unsafe_allow_html=True)


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """
    필터 조건 적용

    Args:
        df: 전체 신호 데이터프레임
        filters: 필터 딕셔너리

    Returns:
        필터링된 데이터프레임
    """
    if df is None or df.empty or "signal" not in df.columns or "confidence" not in df.columns:
        return pd.DataFrame(columns=df.columns if df is not None else [])

    # 신호 필터
    filtered_signals = []
    if filters['show_buy']:
        filtered_signals.append("BUY")
    if filters['show_sell']:
        filtered_signals.append("SELL")
    if filters['show_hold']:
        filtered_signals.append("HOLD")

    df_filtered = df[
        (df['signal'].isin(filtered_signals)) &
        (df['confidence'] >= filters['min_confidence'] / 100.0)
    ]

    # 정렬
    if filters['sort_by'] == "신뢰도 높은 순":
        df_filtered = df_filtered.sort_values('confidence', ascending=False)
    elif filters['sort_by'] == "신뢰도 낮은 순":
        df_filtered = df_filtered.sort_values('confidence', ascending=True)
    elif filters['sort_by'] == "수익률 높은 순":
        df_filtered = df_filtered.sort_values('change_percent', ascending=False)
    else:
        df_filtered = df_filtered.sort_values('name')

    return df_filtered


def render_tabs_with_signals(
    df_filtered: pd.DataFrame,
    df_all: pd.DataFrame | None = None,
    benchmark_value: float | None = None,
):
    """
    탭으로 구분된 신호 카드 렌더링

    Args:
        df_filtered: 필터링된 데이터프레임
        df_all: 전체 원본 신호 데이터프레임 (모의투자/앙상블 탭용)
    """
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "📋 전체 신호",
            "🟢 매수 추천",
            "🔴 매도 추천",
            "🎛️ 실전 백테스트 시뮬레이터",
            "📊 7종목 포트폴리오 비교",
            "🛡️ 모의투자 & ATR·앙상블",
        ]
    )

    with tab1:
        render_signal_cards(df_filtered)

    with tab2:
        st.markdown("### 🟢 매수 추천 종목")
        df_buy = df_filtered[df_filtered['signal'] == 'BUY']

        if len(df_buy) == 0:
            st.info("현재 매수 신호가 없습니다.")
        else:
            from frontend.components.signal_card import render_signal_card
            # enumerate로 새로운 인덱스 생성 + 탭 접두사로 고유성 보장
            for new_idx, (idx, row) in enumerate(df_buy.iterrows()):
                render_signal_card(row, f"tab2_{new_idx}")

    with tab3:
        st.markdown("### 🔴 매도 추천 종목")
        df_sell = df_filtered[df_filtered['signal'] == 'SELL']

        if len(df_sell) == 0:
            st.info("현재 매도 신호가 없습니다.")
        else:
            from frontend.components.signal_card import render_signal_card
            # enumerate로 새로운 인덱스 생성 + 탭 접두사로 고유성 보장
            for new_idx, (idx, row) in enumerate(df_sell.iterrows()):
                render_signal_card(row, f"tab3_{new_idx}")

    with tab4:
        render_backtest_simulator()

    with tab5:
        render_portfolio_backtest_panel()

    with tab6:
        render_strategic_quant_panel(
            df_all if df_all is not None else df_filtered,
            benchmark_value=benchmark_value,
        )


if __name__ == "__main__":
    main()
