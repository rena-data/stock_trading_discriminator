"""모의투자 트랙레코드 & ATR 동적 리스크 / 앙상블 시그널 Streamlit 컴포넌트.

Institutional Research Desk Dark Theme (#0B0F19)에 맞춰 다음 3개 모듈을 통합한다:
1. Multi-Factor Ensemble Signal Scorer (LSTM + 20d/60d 모멘텀 + 변동성 레짐)
2. ATR(14) Volatility Dynamic Risk Manager (동적 손절/익절/트레일링 스톱 & 역변동성 비중)
3. SQLite Paper Trading Track Record & KIS OpenAPI Dry-Run Order Bridge

순수 계산 로직은 ``src/quant_panel_logic.py``에 분리되어 있으며, Streamlit/Plotly는
렌더링 시점에만 lazy-import 하므로 Streamlit이 없는 CI 환경에서도 안전하게 임포트된다.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.paper_trading import (
    KISOrderBridge,
    PaperTradingConfig,
    PaperTradingEngine,
)
from src.quant_panel_logic import (
    build_ohlc_snapshot_for_signals,
    compute_strategic_quant_tables,
    recover_model_probability,
    refresh_daily_nav,
    seed_demo_paper_ledger,
)

__all__ = [
    "build_ohlc_snapshot_for_signals",
    "compute_strategic_quant_tables",
    "recover_model_probability",
    "refresh_daily_nav",
    "render_strategic_quant_panel",
    "seed_demo_paper_ledger",
]

_DEFAULT_USER_PAPER_DB = Path("data/paper_trading.db")
_BG_CANVAS = "#0B0F19"
_GRID_COLOR = "#1F2937"
_TEXT_PRIMARY = "#F3F4F6"
_TEXT_MUTED = "#9CA3AF"


def _get_user_paper_engine(st: Any, benchmark_start: float = 2500.0) -> PaperTradingEngine:
    """실제 사용자 전용 SQLite 원장 (절대 데모 거래를 자동 시딩하지 않음)."""
    if "paper_trading_user_engine" not in st.session_state:
        cfg = PaperTradingConfig(
            initial_cash=10_000_000.0,
            benchmark_name="KOSPI",
            benchmark_start=float(benchmark_start),
        )
        try:
            engine = PaperTradingEngine(db_path=_DEFAULT_USER_PAPER_DB, config=cfg)
        except Exception:
            engine = PaperTradingEngine(db_path=":memory:", config=cfg)
        st.session_state["paper_trading_user_engine"] = engine
    return st.session_state["paper_trading_user_engine"]


def _get_isolated_demo_engine(st: Any) -> PaperTradingEngine:
    """격리된 인메모리 데모 전용 원장 (data/paper_trading.db와 완전히 분리)."""
    if "paper_trading_demo_engine" not in st.session_state:
        st.session_state["paper_trading_demo_engine"] = PaperTradingEngine(
            db_path=":memory:",
            config=PaperTradingConfig(initial_cash=10_000_000.0, benchmark_name="KOSPI"),
        )
    return st.session_state["paper_trading_demo_engine"]


def _render_ensemble_chart(st: Any, ensemble_df: pd.DataFrame) -> None:
    """팩터별 기여도 누적 수평 막대 차트 (Dark Theme)."""
    if ensemble_df.empty:
        return
    try:
        import plotly.graph_objects as go
    except ImportError:  # pragma: no cover
        go = None

    top_df = ensemble_df.head(8).iloc[::-1]
    labels = [f"{r['name']} ({r['ticker']})" for _, r in top_df.iterrows()]

    if go is not None:
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top_df["lstm_contrib"],
                name="LSTM 확률 기여",
                orientation="h",
                marker_color="#38BDF8",
            )
        )
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top_df["momentum_contrib"],
                name="20d/60d 모멘텀 기여",
                orientation="h",
                marker_color="#10B981",
            )
        )
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top_df["volatility_contrib"],
                name="변동성 레짐 기여",
                orientation="h",
                marker_color="#F59E0B",
            )
        )
        fig.add_vline(x=0.62, line_dash="dash", line_color="#10B981", annotation_text="BUY (0.62)")
        fig.add_vline(x=0.38, line_dash="dash", line_color="#EF4444", annotation_text="SELL (0.38)")
        fig.update_layout(
            barmode="stack",
            title=dict(
                text="멀티팩터 앙상블 스코어 기여도 분해 (Top 8)",
                font=dict(color=_TEXT_PRIMARY, size=14),
            ),
            xaxis=dict(title="Composite Score (0 ~ 1)", range=[0, 1.0], gridcolor=_GRID_COLOR),
            yaxis=dict(gridcolor=_GRID_COLOR),
            height=340,
            margin=dict(l=10, r=10, t=42, b=10),
            plot_bgcolor=_BG_CANVAS,
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=_TEXT_MUTED, size=11),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.bar_chart(
            top_df.set_index("name")[["lstm_contrib", "momentum_contrib", "volatility_contrib"]]
        )


def _render_nav_alpha_chart(st: Any, nav_df: pd.DataFrame, benchmark_name: str) -> None:
    """모의투자 일별 수익률 vs 벤치마크 수익률 & Alpha 차트."""
    if nav_df.empty:
        st.info("기록된 일별 NAV 히스토리가 아직 없습니다. 모의주문을 체결하거나 일별 NAV 최신화를 실행하세요.")
        return

    try:
        import plotly.graph_objects as go
    except ImportError:  # pragma: no cover
        go = None

    if go is not None:
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=nav_df["date"],
                y=nav_df["portfolio_return_pct"],
                mode="lines+markers",
                name="모의투자 포트폴리오 (%)",
                line=dict(color="#38BDF8", width=2.4),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=nav_df["date"],
                y=nav_df["benchmark_return_pct"],
                mode="lines",
                name=f"{benchmark_name} 벤치마크 (%)",
                line=dict(color="#9CA3AF", width=1.8, dash="dash"),
            )
        )
        fig.add_trace(
            go.Bar(
                x=nav_df["date"],
                y=nav_df["alpha_pct"],
                name="초과수익 Alpha (%p)",
                marker_color=[
                    "rgba(16, 185, 129, 0.35)" if v >= 0 else "rgba(239, 68, 68, 0.35)"
                    for v in nav_df["alpha_pct"]
                ],
            )
        )
        fig.update_layout(
            title=dict(
                text=f"SQLite 모의투자 일별 수익률 vs {benchmark_name} Alpha",
                font=dict(color=_TEXT_PRIMARY, size=14),
            ),
            xaxis_title="날짜",
            yaxis_title="누적 수익률 / Alpha (%)",
            height=340,
            margin=dict(l=10, r=10, t=42, b=10),
            plot_bgcolor=_BG_CANVAS,
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color=_TEXT_MUTED, size=11),
            xaxis=dict(gridcolor=_GRID_COLOR),
            yaxis=dict(gridcolor=_GRID_COLOR, zerolinecolor="#374151"),
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.line_chart(
            nav_df.set_index("date")[["portfolio_return_pct", "benchmark_return_pct"]]
        )


def render_strategic_quant_panel(
    signals_df: pd.DataFrame | None = None,
    benchmark_value: float | None = None,
) -> None:
    """모의투자 트랙레코드 & ATR 동적 리스크 / 앙상블 시그널 통합 탭 렌더링."""
    import streamlit as st

    st.markdown("### 🛡️ 모의투자 트랙레코드 & ATR 동적 리스크 / 앙상블 시그널")
    st.caption(
        "실제 관측 OHLC(stock_trading.db) 기반 ATR(14) 변동성 적응형 리스크 관리, "
        "캘리브레이션 보존 멀티팩터 앙상블 스코어링, 영구 SQLite 모의투자 원장 및 KIS Dry-Run 주문 브릿지를 제공합니다."
    )

    mode_col1, mode_col2 = st.columns([2, 3])
    with mode_col1:
        demo_mode = st.toggle(
            "🧪 데모 시뮬레이션 모드 (합성 OHLC + 격리 인메모리 원장)",
            value=False,
            key="sq_demo_mode",
            help="꺼짐 상태에서는 stock_trading.db의 실제 관측 OHLC와 영구 사용자 원장(data/paper_trading.db)만 사용합니다.",
        )

    # ========== 1. 앙상블 & ATR 파라미터 컨트롤 ==========
    with st.expander("⚙️ 앙상블 가중치 & ATR(14) 리스크 파라미터 설정", expanded=False):
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        with c1:
            w_lstm = st.slider("LSTM 비중", 0.0, 1.0, 0.50, 0.05, key="sq_w_lstm")
        with c2:
            w_mom = st.slider("모멘텀 비중", 0.0, 1.0, 0.30, 0.05, key="sq_w_mom")
        with c3:
            w_vol = st.slider("변동성 비중", 0.0, 1.0, 0.20, 0.05, key="sq_w_vol")
        with c4:
            k_sl = st.slider("손절 배수 (k_sl)", 1.0, 4.0, 2.0, 0.25, key="sq_k_sl")
        with c5:
            k_tp = st.slider("익절 배수 (k_tp)", 1.5, 6.0, 3.0, 0.25, key="sq_k_tp")
        with c6:
            k_trail = st.slider("트레일링 (k_trail)", 1.0, 4.5, 2.5, 0.25, key="sq_k_trail")

    ensemble_df, risk_df, price_map, name_map, ohlc_source = compute_strategic_quant_tables(
        signals_df=signals_df,
        w_lstm=w_lstm,
        w_momentum=w_mom,
        w_volatility=w_vol,
        k_sl=k_sl,
        k_tp=k_tp,
        k_trail=k_trail,
        demo_mode=demo_mode,
    )

    with mode_col2:
        source_labels = {
            "observed_db": "📡 OHLC 소스: stock_trading.db (실제 관측 시세)",
            "observed_db+csv": "📡 OHLC 소스: stock_trading.db + 로컬 CSV (실제 관측 시세)",
            "observed_csv": "📡 OHLC 소스: 로컬 CSV (실제 관측 시세)",
            "demo_synthetic": "🧪 OHLC 소스: 합성 데모 시계열 (Demo Mode)",
            "unavailable": "⚠️ 관측 OHLC 데이터 없음 (데모 모드를 켜거나 DB를 업데이트하세요)",
        }
        st.info(source_labels.get(ohlc_source, f"OHLC 소스: {ohlc_source}"))

    if ensemble_df.empty or risk_df.empty:
        st.warning(
            "현재 종목에 대한 실제 관측 OHLC 데이터가 없습니다. "
            "`data/stock_trading.db`를 업데이트하거나 상단의 데모 시뮬레이션 모드를 활성화하세요."
        )
        return

    # ========== 2. 멀티팩터 앙상블 시그널 섹션 ==========
    st.markdown("#### 1️⃣ 멀티팩터 앙상블 시그널 스코어 (LSTM + 20d/60d 모멘텀 + 변동성 레짐)")
    _render_ensemble_chart(st, ensemble_df)

    display_ens = pd.DataFrame(
        {
            "종목명": ensemble_df["name"],
            "티커": ensemble_df["ticker"],
            "시그널": ensemble_df["signal"],
            "앙상블 스코어": ensemble_df["ensemble_score"].map(lambda v: f"{v:.3f}"),
            "LSTM 확률": ensemble_df["lstm_prob"].map(lambda v: f"{v * 100:.1f}%"),
            "20일 수익률": ensemble_df["momentum_20d"].map(lambda v: f"{v * 100:+.1f}%"),
            "60일 수익률": ensemble_df["momentum_60d"].map(lambda v: f"{v * 100:+.1f}%"),
            "모멘텀 점수": ensemble_df["momentum_score"].map(lambda v: f"{v:.2f}"),
            "변동성 레짐": ensemble_df["volatility_regime"],
            "변동성 점수": ensemble_df["volatility_score"].map(lambda v: f"{v:.2f}"),
        }
    )
    st.dataframe(display_ens, use_container_width=True, hide_index=True)

    st.markdown("---")

    # ========== 3. ATR(14) 동적 리스크 관리 섹션 ==========
    st.markdown("#### 2️⃣ ATR(14) 변동성 적응형 리스크 관리 (고정 +10%/-5% 대체)")
    display_risk = pd.DataFrame(
        {
            "종목명": risk_df["name"],
            "티커": risk_df["ticker"],
            "진입가 (원)": risk_df["entry_price"].map(lambda v: f"{v:,.0f}"),
            "ATR(14)": risk_df["atr"].map(lambda v: f"{v:,.0f}"),
            "일변동성 (ATR%)": risk_df["atr_pct"].map(lambda v: f"{v * 100:.2f}%"),
            "동적 손절가": risk_df.apply(
                lambda r: f"{r['stop_loss_price']:,.0f} ({r['stop_loss_pct'] * 100:+.1f}%)",
                axis=1,
            ),
            "동적 익절가": risk_df.apply(
                lambda r: f"{r['take_profit_price']:,.0f} ({r['take_profit_pct'] * 100:+.1f}%)",
                axis=1,
            ),
            "트레일링 스톱": risk_df["trailing_stop_price"].map(lambda v: f"{v:,.0f}"),
            "손익비 (R:R)": risk_df["risk_reward_ratio"].map(lambda v: f"1 : {v:.2f}"),
            "역변동성 비중": risk_df["position_weight"].map(lambda v: f"{v * 100:.1f}%"),
            "레짐": risk_df["volatility_regime"],
        }
    )
    st.dataframe(display_risk, use_container_width=True, hide_index=True)

    st.markdown("---")

    # ========== 4. SQLite 모의투자 원장 & KIS Dry-Run 주문 브릿지 ==========
    st.markdown("#### 3️⃣ SQLite 모의투자 트랙레코드 & KIS OpenAPI 주문 브릿지 (Dry-Run)")
    current_bench = float(benchmark_value) if benchmark_value and benchmark_value > 0 else 2500.0

    if demo_mode:
        engine = _get_isolated_demo_engine(st)
        seed_demo_paper_ledger(engine, ensemble_df, risk_df, price_map, name_map)
        st.caption("🧪 격리된 인메모리 데모 원장을 표시 중입니다 (`data/paper_trading.db`에는 영향을 주지 않습니다).")
    else:
        engine = _get_user_paper_engine(st, benchmark_start=current_bench)
        # 수동 주문 여부와 무관하게 보유 포지션/거래가 있는 계좌의 당일 NAV & 최신 벤치마크를 자동 평가
        if not engine.get_positions().empty or not engine.get_trades(limit=1).empty:
            refresh_daily_nav(engine, market_prices=price_map, benchmark_value=current_bench)

    summary = engine.get_performance_summary(market_prices=price_map)
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric("총 평가자산 (NAV)", f"{summary['total_nav']:,.0f}원", f"{summary['total_return_pct']:+.2f}%")
    with m2:
        st.metric(
            f"{summary['benchmark_name']} 대비 Alpha",
            f"{summary['alpha_pct']:+.2f}%p",
            f"벤치마크 {summary['benchmark_return_pct']:+.2f}%",
        )
    with m3:
        st.metric("보유 현금", f"{summary['cash']:,.0f}원", f"포지션 {summary['open_positions_count']}종목")
    with m4:
        st.metric(
            "평가손익 / 실현손익",
            f"{summary['unrealized_pnl']:+,.0f}원",
            f"실현 {summary['realized_pnl']:+,.0f}원",
        )
    with m5:
        st.metric("체결 승률", f"{summary['win_rate_pct']:.1f}%", f"총 {summary['total_trades']}건")

    _render_nav_alpha_chart(st, engine.get_nav_history(), summary["benchmark_name"])

    # 모의 주문 실행 + KIS Dry-Run 페이로드 생성
    col_order, col_kis = st.columns([1, 1])
    available_tickers = list(price_map.keys())
    selected_ticker = available_tickers[0] if available_tickers else "005930"

    with col_order:
        st.markdown("##### 📝 모의주문 실행 (SQLite 원장 기록)")
        selected_ticker = st.selectbox(
            "종목 선택",
            options=available_tickers,
            format_func=lambda t: f"{name_map.get(t, t)} ({t}) - {price_map.get(t, 0):,.0f}원",
            key="sq_order_ticker",
        )
        o_col1, o_col2 = st.columns(2)
        with o_col1:
            order_side = st.selectbox("매매 구분", ["BUY", "SELL"], key="sq_order_side")
        with o_col2:
            order_qty = st.number_input("수량 (주)", min_value=1, max_value=10_000, value=5, step=1, key="sq_order_qty")

        exec_price = float(price_map.get(selected_ticker, 50_000.0))
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            if st.button("모의주문 체결", key="sq_exec_btn", use_container_width=True):
                try:
                    if order_side == "BUY":
                        res = engine.execute_buy(
                            ticker=selected_ticker,
                            quantity=int(order_qty),
                            price=exec_price,
                            name=name_map.get(selected_ticker, selected_ticker),
                            reason="manual_paper_order",
                        )
                    else:
                        res = engine.execute_sell(
                            ticker=selected_ticker,
                            quantity=int(order_qty),
                            price=exec_price,
                            reason="manual_paper_order",
                        )
                    refresh_daily_nav(engine, market_prices=price_map, benchmark_value=current_bench)
                    st.success(
                        f"{res['side']} 체결 완료: {res['name']} {res['quantity']}주 @ {res['exec_price']:,.0f}원"
                    )
                except ValueError as exc:
                    st.warning(str(exc))
        with btn_col2:
            if st.button("일별 NAV 최신화", key="sq_nav_refresh_btn", use_container_width=True):
                nav_res = refresh_daily_nav(
                    engine, market_prices=price_map, benchmark_value=current_bench
                )
                st.success(
                    f"NAV 평가 완료: {nav_res['nav']:,.0f}원 (Alpha {nav_res['alpha_pct']:+.2f}%p)"
                )
        with btn_col3:
            if st.button("원장 초기화", key="sq_reset_btn", use_container_width=True):
                engine.reset(
                    initial_cash=10_000_000.0,
                    benchmark_name="KOSPI",
                    benchmark_start=current_bench,
                )
                st.info("모의투자 원장이 초기화되었습니다 (빈 계좌 상태 유지).")

    with col_kis:
        st.markdown("##### 🔐 KIS OpenAPI 주문 브릿지 (`dry_run=True` 안전모드)")
        bridge = KISOrderBridge(is_virtual=True, dry_run=True)
        dry_res = bridge.submit_order(
            ticker=selected_ticker,
            side=order_side,
            quantity=int(order_qty),
            price=exec_price,
            order_type="00",
        )
        st.caption(dry_res["message"])
        st.code(json.dumps(dry_res["payload"], ensure_ascii=False, indent=2), language="json")

    # 보유 포지션 & 체결 내역 테이블
    pos_df = engine.get_positions()
    trades_df = engine.get_trades(limit=20)
    t_col1, t_col2 = st.columns(2)
    with t_col1:
        st.markdown("##### 📦 현재 보유 포지션")
        if pos_df.empty:
            st.info("현재 보유 중인 포지션이 없습니다.")
        else:
            st.dataframe(pos_df, use_container_width=True, hide_index=True)
    with t_col2:
        st.markdown("##### 📜 최근 체결 내역 (SQLite)")
        if trades_df.empty:
            st.info("최근 체결 내역이 없습니다.")
        else:
            cols = ["timestamp", "ticker", "name", "side", "quantity", "exec_price", "realized_pnl"]
            st.dataframe(trades_df[cols], use_container_width=True, hide_index=True)
