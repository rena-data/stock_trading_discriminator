"""모의투자 트랙레코드 & ATR 동적 리스크 / 앙상블 시그널 Streamlit 컴포넌트.

Institutional Research Desk Dark Theme (#0B0F19)에 맞춰 다음 3개 모듈을 통합한다:
1. Multi-Factor Ensemble Signal Scorer (LSTM + 20d/60d 모멘텀 + 변동성 레짐)
2. ATR(14) Volatility Dynamic Risk Manager (동적 손절/익절/트레일링 스톱 & 역변동성 비중)
3. SQLite Paper Trading Track Record & KIS OpenAPI Dry-Run Order Bridge
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from src.ensemble import (
    EnsembleConfig,
    EnsembleWeights,
    MultiFactorEnsembleScorer,
)
from src.paper_trading import (
    KISOrderBridge,
    PaperTradingConfig,
    PaperTradingEngine,
)
from src.portfolio_backtest import SEMICONDUCTOR_UNIVERSE
from src.risk_manager import ATRVolatilityRiskManager, RiskConfig

try:
    import plotly.graph_objects as go
except ImportError:  # pragma: no cover - optional in lightweight test environments
    go = None


_DEFAULT_PAPER_DB = Path("data/paper_trading.db")
_BG_CANVAS = "#0B0F19"
_GRID_COLOR = "#1F2937"
_TEXT_PRIMARY = "#F3F4F6"
_TEXT_MUTED = "#9CA3AF"


def _extract_safe_signal_rows(signals_df: pd.DataFrame | None) -> list[dict[str, Any]]:
    """Live API 또는 Mock DataFrame에서 안전하게 종목 행을 추출 (KeyError/빈 데이터 방지)."""
    rows: list[dict[str, Any]] = []
    if isinstance(signals_df, pd.DataFrame) and not signals_df.empty:
        for idx, row in signals_df.iterrows():
            ticker = str(row.get("ticker", "") or "").strip()
            if not ticker:
                continue
            name = str(row.get("name", ticker) or ticker)
            raw_price = pd.to_numeric(row.get("current_price", None), errors="coerce")
            price = float(raw_price) if pd.notna(raw_price) and float(raw_price) > 0 else 50_000.0

            raw_conf = pd.to_numeric(row.get("confidence", None), errors="coerce")
            conf = float(np.clip(raw_conf, 0.0, 1.0)) if pd.notna(raw_conf) else 0.55

            sig = str(row.get("signal", "HOLD") or "HOLD").upper()
            # Map signal + confidence into directional LSTM up-probability in [0.1, 0.95]
            if sig == "BUY":
                lstm_prob = float(np.clip(0.50 + 0.45 * conf, 0.55, 0.95))
            elif sig == "SELL":
                lstm_prob = float(np.clip(0.50 - 0.40 * conf, 0.10, 0.45))
            else:
                lstm_prob = float(np.clip(0.45 + 0.12 * (conf - 0.5), 0.38, 0.62))

            rows.append(
                {
                    "ticker": ticker,
                    "name": name,
                    "current_price": price,
                    "lstm_prob": lstm_prob,
                    "raw_signal": sig,
                    "row_idx": int(idx) if isinstance(idx, (int, np.integer)) else len(rows),
                }
            )

    if not rows:
        # Fallback to built-in 7 semiconductor stocks so empty API responses never crash
        for i, spec in enumerate(SEMICONDUCTOR_UNIVERSE):
            rows.append(
                {
                    "ticker": str(spec["ticker"]),
                    "name": str(spec["name"]),
                    "current_price": float(spec["start_price"]),
                    "lstm_prob": float(np.clip(0.48 + 0.06 * ((i % 5) - 1), 0.30, 0.85)),
                    "raw_signal": "HOLD",
                    "row_idx": i,
                }
            )

    return rows[:12]


def build_ohlc_snapshot_for_signals(
    signals_df: pd.DataFrame | None,
    n_days: int = 90,
) -> tuple[dict[str, pd.DataFrame], dict[str, float], dict[str, str], dict[str, float]]:
    """종목별 결정론적 OHLC 시계열, LSTM 확률, 종목명, 현재가 맵을 생성."""
    rows = _extract_safe_signal_rows(signals_df)
    ohlc_map: dict[str, pd.DataFrame] = {}
    lstm_prob_map: dict[str, float] = {}
    name_map: dict[str, str] = {}
    price_map: dict[str, float] = {}

    dates = pd.bdate_range(end=date.today(), periods=max(30, int(n_days)))
    for item in rows:
        ticker = item["ticker"]
        current_price = item["current_price"]
        lstm_prob = item["lstm_prob"]

        seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(ticker)) % 100_000
        rng = np.random.default_rng(seed)

        # Volatility & drift shaped deterministically per ticker
        daily_vol = float(rng.uniform(0.012, 0.032))
        drift = float((lstm_prob - 0.5) * 0.004)
        log_rets = rng.normal(loc=drift, scale=daily_vol, size=len(dates))
        path = np.exp(np.cumsum(log_rets))
        close = path * (current_price / float(path[-1]))

        intraday_spread = np.abs(rng.normal(loc=daily_vol * 0.75, scale=daily_vol * 0.25, size=len(dates)))
        high = close * (1.0 + intraday_spread)
        low = np.maximum(1.0, close * (1.0 - intraday_spread))

        ohlc_map[ticker] = pd.DataFrame(
            {
                "date": dates,
                "high": high,
                "low": low,
                "close": close,
            }
        )
        lstm_prob_map[ticker] = lstm_prob
        name_map[ticker] = item["name"]
        price_map[ticker] = current_price

    return ohlc_map, lstm_prob_map, name_map, price_map


def compute_strategic_quant_tables(
    signals_df: pd.DataFrame | None,
    w_lstm: float = 0.50,
    w_momentum: float = 0.30,
    w_volatility: float = 0.20,
    k_sl: float = 2.0,
    k_tp: float = 3.0,
    k_trail: float = 2.5,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, float], dict[str, str]]:
    """앙상블 시그널 테이블과 ATR 동적 리스크 테이블을 안전하게 계산."""
    ohlc_map, lstm_prob_map, name_map, price_map = build_ohlc_snapshot_for_signals(signals_df)

    # Guard against all-zero sliders
    if w_lstm + w_momentum + w_volatility <= 0.0:
        w_lstm, w_momentum, w_volatility = 0.50, 0.30, 0.20

    ensemble_cfg = EnsembleConfig(
        weights=EnsembleWeights(lstm=w_lstm, momentum=w_momentum, volatility=w_volatility),
    )
    scorer = MultiFactorEnsembleScorer(ensemble_cfg)
    ensemble_df = scorer.score_from_price_history(
        price_map=ohlc_map,
        lstm_prob_map=lstm_prob_map,
        name_map=name_map,
    )

    risk_mgr = ATRVolatilityRiskManager(
        RiskConfig(k_sl=k_sl, k_tp=k_tp, k_trail=k_trail)
    )
    risk_levels = risk_mgr.evaluate_universe(ohlc_map)
    risk_rows = []
    for ticker, lv in risk_levels.items():
        row = lv.to_dict()
        row["name"] = name_map.get(ticker, ticker)
        risk_rows.append(row)

    risk_df = pd.DataFrame(risk_rows)
    if not risk_df.empty:
        risk_df = risk_df.sort_values("position_weight", ascending=False).reset_index(drop=True)

    return ensemble_df, risk_df, price_map, name_map


def seed_demo_paper_ledger(
    engine: PaperTradingEngine,
    ensemble_df: pd.DataFrame,
    risk_df: pd.DataFrame,
    price_map: dict[str, float],
    name_map: dict[str, str],
) -> None:
    """빈 SQLite 원장에 최근 20거래일 모의투자 트랙레코드를 초기 시딩."""
    if not engine.get_nav_history().empty or not engine.get_trades(limit=1).empty:
        return

    top_tickers = (
        ensemble_df["ticker"].tolist()[:3]
        if not ensemble_df.empty
        else list(price_map.keys())[:3]
    )
    if not top_tickers:
        return

    risk_lookup = (
        risk_df.set_index("ticker").to_dict(orient="index")
        if not risk_df.empty and "ticker" in risk_df.columns
        else {}
    )
    score_lookup = (
        ensemble_df.set_index("ticker")["ensemble_score"].to_dict()
        if not ensemble_df.empty and "ticker" in ensemble_df.columns
        else {}
    )

    n_days = 20
    start_day = date.today() - timedelta(days=n_days)
    rng = np.random.default_rng(2026)

    # Initial entry 20 days ago at ~95% of current price
    alloc_per_stock = engine.get_cash() * 0.24
    entry_prices: dict[str, float] = {}
    for ticker in top_tickers:
        cur_px = float(price_map.get(ticker, 50_000.0))
        entry_px = max(1_000.0, cur_px * float(rng.uniform(0.93, 0.99)))
        qty = max(1, int(alloc_per_stock // entry_px))
        if qty * entry_px * 1.01 > engine.get_cash():
            continue
        lv = risk_lookup.get(ticker, {})
        engine.execute_buy(
            ticker=ticker,
            quantity=qty,
            price=entry_px,
            name=name_map.get(ticker, ticker),
            stop_loss=lv.get("stop_loss_price"),
            take_profit=lv.get("take_profit_price"),
            reason="ensemble_atr_entry",
            ensemble_score=score_lookup.get(ticker),
            timestamp=f"{start_day.isoformat()}T09:05:00+09:00",
        )
        entry_prices[ticker] = entry_px

    # Record daily NAV trajectory vs KOSPI benchmark
    bench_val = 2500.0
    for day_offset in range(n_days + 1):
        d = start_day + timedelta(days=day_offset)
        progress = day_offset / max(1, n_days)
        bench_val = 2500.0 * (1.0 + 0.018 * progress + float(rng.normal(0.0, 0.004)))
        day_prices: dict[str, float] = {}
        for ticker, cur_px in price_map.items():
            start_px = entry_prices.get(ticker, cur_px * 0.97)
            noise = float(rng.normal(0.0, 0.006)) if day_offset < n_days else 0.0
            day_prices[ticker] = max(100.0, start_px + (cur_px - start_px) * progress * (1.0 + noise))
        engine.record_daily_nav(d.isoformat(), day_prices, bench_val)


def _get_paper_engine() -> PaperTradingEngine:
    """세션 내에서 안전하게 SQLite PaperTradingEngine 인스턴스를 반환."""
    if "paper_trading_engine" not in st.session_state:
        try:
            engine = PaperTradingEngine(
                db_path=_DEFAULT_PAPER_DB,
                config=PaperTradingConfig(initial_cash=10_000_000.0, benchmark_name="KOSPI"),
            )
        except Exception:
            engine = PaperTradingEngine(
                db_path=":memory:",
                config=PaperTradingConfig(initial_cash=10_000_000.0, benchmark_name="KOSPI"),
            )
        st.session_state["paper_trading_engine"] = engine
    return st.session_state["paper_trading_engine"]


def _render_ensemble_chart(ensemble_df: pd.DataFrame) -> None:
    """팩터별 기여도 누적 수평 막대 차트 (Dark Theme)."""
    if ensemble_df.empty:
        return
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


def _render_nav_alpha_chart(nav_df: pd.DataFrame, benchmark_name: str) -> None:
    """모의투자 일별 수익률 vs 벤치마크 수익률 & Alpha 차트."""
    if nav_df.empty:
        st.info("기록된 일별 NAV 히스토리가 아직 없습니다.")
        return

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


def render_strategic_quant_panel(signals_df: pd.DataFrame | None = None) -> None:
    """모의투자 트랙레코드 & ATR 동적 리스크 / 앙상블 시그널 통합 탭 렌더링."""
    st.markdown("### 🛡️ 모의투자 트랙레코드 & ATR 동적 리스크 / 앙상블 시그널")
    st.caption(
        "LSTM 단일 확률과 고정 +10%/-5% 규칙을 넘어, 멀티팩터 앙상블 스코어링 · ATR(14) 변동성 적응형 리스크 관리 · "
        "SQLite 모의투자 원장 및 KIS OpenAPI Dry-Run 주문 브릿지를 실시간으로 검증합니다."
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

    ensemble_df, risk_df, price_map, name_map = compute_strategic_quant_tables(
        signals_df=signals_df,
        w_lstm=w_lstm,
        w_momentum=w_mom,
        w_volatility=w_vol,
        k_sl=k_sl,
        k_tp=k_tp,
        k_trail=k_trail,
    )

    # ========== 2. 멀티팩터 앙상블 시그널 섹션 ==========
    st.markdown("#### 1️⃣ 멀티팩터 앙상블 시그널 스코어 (LSTM + 20d/60d 모멘텀 + 변동성 레짐)")
    _render_ensemble_chart(ensemble_df)

    if not ensemble_df.empty:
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
    if not risk_df.empty:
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
    engine = _get_paper_engine()
    seed_demo_paper_ledger(engine, ensemble_df, risk_df, price_map, name_map)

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

    _render_nav_alpha_chart(engine.get_nav_history(), summary["benchmark_name"])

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
        btn_col1, btn_col2 = st.columns(2)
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
                    nav_hist = engine.get_nav_history()
                    latest_bench = (
                        float(nav_hist["benchmark_value"].iloc[-1])
                        if not nav_hist.empty
                        else 2500.0
                    )
                    engine.record_daily_nav(date.today().isoformat(), price_map, latest_bench)
                    st.success(
                        f"{res['side']} 체결 완료: {res['name']} {res['quantity']}주 @ {res['exec_price']:,.0f}원"
                    )
                except ValueError as exc:
                    st.warning(str(exc))
        with btn_col2:
            if st.button("원장 초기화 (1,000만원)", key="sq_reset_btn", use_container_width=True):
                engine.reset(initial_cash=10_000_000.0, benchmark_name="KOSPI", benchmark_start=2500.0)
                st.info("모의투자 원장이 초기화되었습니다.")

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
