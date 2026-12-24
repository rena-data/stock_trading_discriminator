"""7종목 반도체 포트폴리오 백테스트 & 상관관계 히트맵 Streamlit 컴포넌트."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.portfolio_backtest import (
    SEMICONDUCTOR_UNIVERSE,
    build_semiconductor_demo_universe,
    run_portfolio_backtest,
)

try:
    import plotly.graph_objects as go
except ImportError:  # pragma: no cover - optional in lightweight test environments
    go = None


_BACKTEST_CSV_DIR = Path("src/ml/backtests")
_TICKER_NAME_MAP = {spec["ticker"]: spec["name"] for spec in SEMICONDUCTOR_UNIVERSE}

_WEIGHT_MODE_OPTIONS = {
    "동일비중": "equal",
    "역변동성 비중": "inverse_vol",
}

_REBALANCE_FREQ_OPTIONS = {
    "무조정": "none",
    "월간": "monthly",
    "분기": "quarterly",
}


def _load_portfolio_universe(n_days: int, seed: int) -> tuple[dict[str, pd.DataFrame], str]:
    """로컬 백테스트 CSV가 있으면 로드하고, 없으면 7종목 반도체 데모 유니버스를 생성."""
    if _BACKTEST_CSV_DIR.exists():
        loaded: dict[str, pd.DataFrame] = {}
        for csv_path in sorted(_BACKTEST_CSV_DIR.glob("*_backtest_results.csv")):
            ticker = csv_path.name.replace("_backtest_results.csv", "")
            try:
                raw_df = pd.read_csv(csv_path)
                price_col = "close" if "close" in raw_df.columns else "price"
                prob_col = "probability" if "probability" in raw_df.columns else "signal"
                if price_col in raw_df.columns and prob_col in raw_df.columns and len(raw_df) >= 2:
                    date_col = (
                        raw_df["date"] if "date" in raw_df.columns else pd.RangeIndex(len(raw_df))
                    )
                    label = (
                        f"{_TICKER_NAME_MAP[ticker]} ({ticker})"
                        if ticker in _TICKER_NAME_MAP
                        else ticker
                    )
                    loaded[label] = pd.DataFrame(
                        {
                            "date": date_col,
                            "close": pd.to_numeric(raw_df[price_col], errors="coerce"),
                            "probability": pd.to_numeric(raw_df[prob_col], errors="coerce").clip(
                                0.0, 1.0
                            ),
                        }
                    ).dropna()
            except Exception:
                continue
        if loaded:
            return loaded, f"로컬 CSV ({len(loaded)}종목)"

    return build_semiconductor_demo_universe(n_days=n_days, seed=seed), "내장 반도체 7종목 데모"


def _render_portfolio_kpis(result: dict) -> None:
    """포트폴리오 핵심 성과 KPI 렌더링."""
    metrics = result["metrics"]
    total_return = float(metrics.get("total_return_pct", 0.0))
    bench_return = float(metrics.get("benchmark_total_return_pct", 0.0))
    excess_return = float(metrics.get("excess_return_pct", 0.0))
    sharpe = float(metrics.get("sharpe_ratio", 0.0))
    bench_sharpe = float(metrics.get("benchmark_sharpe_ratio", 0.0))
    mdd = float(metrics.get("max_drawdown_pct", 0.0))
    bench_mdd = float(metrics.get("benchmark_max_drawdown_pct", 0.0))
    win_rate = float(metrics.get("win_rate_pct", 0.0))
    total_trades = int(metrics.get("total_trades", 0))

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            label="포트폴리오 수익률",
            value=f"{total_return:+.2f}%",
            delta=f"섹터 B&H {bench_return:+.2f}%",
        )
    with col2:
        st.metric(
            label="섹터 B&H 대비 초과수익",
            value=f"{excess_return:+.2f}%p",
        )
    with col3:
        st.metric(
            label="연환산 Sharpe Ratio",
            value=f"{sharpe:.2f}",
            delta=f"B&H {bench_sharpe:.2f}",
            delta_color="off",
        )
    with col4:
        st.metric(
            label="최대 낙폭 (MDD)",
            value=f"{mdd:.2f}%",
            delta=f"B&H {bench_mdd:.2f}%",
            delta_color="off",
        )
    with col5:
        st.metric(
            label="거래 승률",
            value=f"{win_rate:.1f}%",
            delta=f"총 {total_trades}건",
            delta_color="off",
        )


def _render_equity_curve_chart(equity_df: pd.DataFrame, weight_label: str) -> None:
    """포트폴리오 vs 동일비중 섹터 Buy & Hold 자산곡선 차트."""
    if go is not None:
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=equity_df["date"],
                y=equity_df["portfolio_value"],
                mode="lines",
                name=f"AI 포트폴리오 ({weight_label})",
                line=dict(color="#38BDF8", width=2.4),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=equity_df["date"],
                y=equity_df["benchmark_value"],
                mode="lines",
                name="섹터 동일비중 Buy & Hold",
                line=dict(color="#9CA3AF", width=1.8, dash="dash"),
            )
        )
        fig.update_layout(
            title=dict(
                text="📈 포트폴리오 vs 섹터 Buy & Hold 자산곡선 (원)",
                font=dict(color="#F3F4F6", size=14),
            ),
            xaxis_title="날짜",
            yaxis_title="평가금액 (원)",
            height=380,
            margin=dict(l=10, r=10, t=45, b=10),
            plot_bgcolor="#0B0F19",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#9CA3AF", size=11),
            xaxis=dict(gridcolor="#1F2937", zerolinecolor="#1F2937"),
            yaxis=dict(gridcolor="#1F2937", zerolinecolor="#374151"),
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#F3F4F6"),
            ),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        indexed = equity_df.set_index("date")
        st.markdown("#### 📈 포트폴리오 vs 섹터 Buy & Hold 자산곡선 (원)")
        st.line_chart(indexed[["portfolio_value", "benchmark_value"]])


def _render_correlation_heatmap(corr_df: pd.DataFrame) -> None:
    """종목 간 일별 수익률 상관관계 히트맵 (Plotly)."""
    if go is not None:
        labels = list(corr_df.columns)
        z_values = corr_df.to_numpy(dtype=float)
        text_values = [[f"{val:.2f}" for val in row] for row in z_values]

        heatmap_fig = go.Figure(
            data=go.Heatmap(
                z=z_values,
                x=labels,
                y=labels,
                zmin=-1.0,
                zmax=1.0,
                colorscale="RdBu_r",
                text=text_values,
                texttemplate="%{text}",
                textfont={"size": 11},
                colorbar=dict(title="상관계수"),
            )
        )
        heatmap_fig.update_layout(
            title=dict(
                text="🔥 종목 간 수익률 상관관계 히트맵 (Correlation Matrix)",
                font=dict(color="#F3F4F6", size=14),
            ),
            height=420,
            margin=dict(l=10, r=10, t=45, b=10),
            plot_bgcolor="#0B0F19",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#9CA3AF", size=11),
            xaxis=dict(gridcolor="#1F2937"),
            yaxis=dict(autorange="reversed", gridcolor="#1F2937"),
        )
        st.plotly_chart(heatmap_fig, use_container_width=True)
    else:
        st.markdown("#### 🔥 종목 간 수익률 상관관계 매트릭스")
        st.dataframe(corr_df.round(3), use_container_width=True)


def render_portfolio_backtest_panel() -> None:
    """7종목 반도체 포트폴리오 백테스트 & 상관관계 분석 탭 UI 렌더링."""
    st.markdown("### 📊 7종목 포트폴리오 비교 & 상관관계 분석")
    st.caption(
        "다종목 반도체 포트폴리오의 비중 배분(동일비중 vs 역변동성 리스크 패리티) 성과를 "
        "섹터 동일비중 Buy & Hold 벤치마크 및 종목 간 수익률 상관관계와 함께 비교합니다."
    )

    ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4, ctrl_col5 = st.columns([1.3, 1.3, 1.1, 0.9, 0.7])
    with ctrl_col1:
        weight_label = st.radio(
            "비중 배분 방식",
            options=list(_WEIGHT_MODE_OPTIONS.keys()),
            horizontal=True,
            key="pf_weight_mode",
        )
    with ctrl_col2:
        rebalance_label = st.radio(
            "리밸런싱 주기",
            options=list(_REBALANCE_FREQ_OPTIONS.keys()),
            horizontal=True,
            key="pf_rebalance_freq",
        )
    with ctrl_col3:
        default_capital = int(st.session_state.get("portfolio_number_input", 10_000_000))
        initial_capital = float(
            st.number_input(
                "초기 자본금 (원)",
                min_value=1_000_000,
                max_value=1_000_000_000,
                value=max(default_capital, 1_000_000),
                step=1_000_000,
                key="pf_initial_capital",
            )
        )
    with ctrl_col4:
        n_days = int(
            st.slider(
                "시뮬레이션 거래일",
                min_value=60,
                max_value=504,
                value=252,
                step=21,
                key="pf_n_days",
            )
        )
    with ctrl_col5:
        seed = int(
            st.number_input(
                "시드",
                min_value=1,
                max_value=9999,
                value=42,
                step=1,
                key="pf_seed",
            )
        )

    universe, data_source = _load_portfolio_universe(n_days=n_days, seed=seed)
    all_stocks = list(universe.keys())

    selected_stocks = st.multiselect(
        f"포트폴리오 구성 종목 선택 ({data_source})",
        options=all_stocks,
        default=all_stocks,
        key="pf_selected_stocks",
    )

    if not selected_stocks:
        st.warning("최소 1개 이상의 종목을 선택해주세요.")
        return

    with st.expander("⚙️ 거래비용 설정 (수수료 · 매도세 · 슬리피지)", expanded=False):
        c1, c2, c3 = st.columns(3)
        with c1:
            commission_pct = st.slider(
                "수수료 (%)",
                min_value=0.0,
                max_value=0.50,
                value=0.015,
                step=0.005,
                format="%.3f%%",
                key="pf_commission_pct",
            )
        with c2:
            tax_pct = st.slider(
                "매도세 (%)",
                min_value=0.0,
                max_value=0.50,
                value=0.18,
                step=0.01,
                format="%.2f%%",
                key="pf_tax_pct",
            )
        with c3:
            slippage_pct = st.slider(
                "슬리피지 (%)",
                min_value=0.0,
                max_value=0.50,
                value=0.05,
                step=0.01,
                format="%.2f%%",
                key="pf_slippage_pct",
            )

    selected_series = {ticker: universe[ticker] for ticker in selected_stocks}
    weight_mode = _WEIGHT_MODE_OPTIONS[weight_label]
    rebalance_freq = _REBALANCE_FREQ_OPTIONS[rebalance_label]

    result = run_portfolio_backtest(
        stock_series=selected_series,
        weight_mode=weight_mode,
        rebalance_freq=rebalance_freq,
        commission_rate=commission_pct / 100.0,
        tax_rate=tax_pct / 100.0,
        slippage_rate=slippage_pct / 100.0,
        initial_capital=initial_capital,
    )

    st.markdown("---")
    _render_portfolio_kpis(result)
    if rebalance_freq != "none":
        st.caption(
            f"🔄 리밸런싱 요약 ({rebalance_label}): "
            f"**{result['rebalance_count']}회** 실행 · "
            f"누적 회전율(Turnover) **{result['total_turnover'] * 100.0:.1f}%** · "
            f"리밸런싱 비용 **₩{result['rebalance_costs']:,.0f}**"
        )
    st.markdown("---")

    chart_col, heatmap_col = st.columns([1.2, 1.0])
    with chart_col:
        _render_equity_curve_chart(result["equity_curve"], weight_label)
    with heatmap_col:
        _render_correlation_heatmap(result["correlation_matrix"])

    st.markdown("#### 🧾 종목별 비중 및 수익 기여도")
    contrib_rows = [
        {
            "종목": ticker,
            "비중 (%)": round(stats["weight"] * 100.0, 2),
            "배정 자본 (원)": round(stats["allocated_capital"]),
            "최종 평가액 (원)": round(stats["final_value"]),
            "수익 기여도 (%p)": round(stats["contribution_pct"], 2),
            "종목 수익률 (%)": round(stats["stock_return_pct"], 2),
            "Sharpe": round(stats["sharpe_ratio"], 2),
            "MDD (%)": round(stats["max_drawdown_pct"], 2),
            "거래수": stats["total_trades"],
            "승률 (%)": round(stats["win_rate_pct"], 1),
        }
        for ticker, stats in result["per_stock_contribution"].items()
    ]
    st.dataframe(pd.DataFrame(contrib_rows), use_container_width=True, hide_index=True)
