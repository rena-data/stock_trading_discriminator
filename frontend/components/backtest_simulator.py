"""실전 백테스트 & 리스크 시뮬레이터 Streamlit 컴포넌트."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.backtesting import (
    BacktestConfig,
    build_demo_price_and_signals,
    build_equity_and_drawdown_df,
    run_realistic_backtest,
)
from src.grid_search import run_stop_take_grid_search

try:
    import plotly.graph_objects as go
except ImportError:  # pragma: no cover - optional in lightweight test environments
    go = None


_BACKTEST_CSV_DIR = Path("src/ml/backtests")

STRATEGY_PRESETS: dict[str, dict[str, float | str]] = {
    "🛡️ 보수형": {
        "stop_loss_pct": 3.0,
        "take_profit_pct": 8.0,
        "trailing_stop_pct": 10.0,
        "description": "타이트한 손절(-3%)·익절(+8%)·트레일링(10%)으로 낙폭 최소화",
    },
    "⚖️ 균형형": {
        "stop_loss_pct": 5.0,
        "take_profit_pct": 12.0,
        "trailing_stop_pct": 15.0,
        "description": "표준 손절(-5%)·익절(+12%)·트레일링(15%) 균형 전략",
    },
    "🚀 공격형": {
        "stop_loss_pct": 8.0,
        "take_profit_pct": 20.0,
        "trailing_stop_pct": 25.0,
        "description": "넓은 손절(-8%)·높은 익절(+20%)·트레일링(25%) 추세 추종",
    },
}

_GRID_STOP_LOSSES: tuple[float, ...] = (-0.02, -0.03, -0.05, -0.07, -0.10)
_GRID_TAKE_PROFITS: tuple[float, ...] = (0.05, 0.08, 0.10, 0.15, 0.20)


def _apply_strategy_preset(preset_name: str) -> None:
    """1-click 전략 프리셋을 시뮬레이터 슬라이더 session_state에 반영."""
    preset = STRATEGY_PRESETS[preset_name]
    st.session_state["sim_stop_loss_pct"] = float(preset["stop_loss_pct"])
    st.session_state["sim_take_profit_pct"] = float(preset["take_profit_pct"])
    st.session_state["sim_trailing_stop_pct"] = float(preset["trailing_stop_pct"])
    st.session_state["sim_active_preset"] = preset_name


def _discover_local_backtest_csvs() -> dict[str, Path]:
    """로컬 백테스트 결과 CSV 파일 탐색 (없으면 빈 딕셔너리 반환)."""
    if not _BACKTEST_CSV_DIR.exists():
        return {}
    found: dict[str, Path] = {}
    for csv_path in sorted(_BACKTEST_CSV_DIR.glob("*_backtest_results.csv")):
        ticker = csv_path.name.replace("_backtest_results.csv", "")
        found[f"로컬 CSV · {ticker}"] = csv_path
    return found


def _load_simulator_dataset(source_label: str, local_csvs: dict[str, Path], n_days: int, seed: int) -> pd.DataFrame:
    """선택된 데이터 소스에서 (date, close, probability) DataFrame 로드."""
    if source_label in local_csvs:
        try:
            raw_df = pd.read_csv(local_csvs[source_label])
            price_col = "close" if "close" in raw_df.columns else "price"
            prob_col = "probability" if "probability" in raw_df.columns else "signal"
            if price_col in raw_df.columns and prob_col in raw_df.columns and len(raw_df) >= 2:
                date_col = raw_df["date"] if "date" in raw_df.columns else pd.RangeIndex(len(raw_df))
                return pd.DataFrame(
                    {
                        "date": date_col,
                        "close": pd.to_numeric(raw_df[price_col], errors="coerce"),
                        "probability": pd.to_numeric(raw_df[prob_col], errors="coerce").clip(0.0, 1.0),
                    }
                ).dropna()
        except Exception as exc:
            st.warning(f"로컬 CSV 로드 실패로 데모 데이터로 전환합니다: {exc}")

    return build_demo_price_and_signals(n_days=n_days, seed=seed)


def _render_kpi_cards(metrics: dict[str, float | int]) -> None:
    """백테스트 핵심 KPI 5종 렌더링."""
    total_return = float(metrics.get("total_return_pct", 0.0))
    excess_return = float(metrics.get("excess_return_pct", 0.0))
    bench_return = float(metrics.get("benchmark_total_return_pct", 0.0))
    sharpe = float(metrics.get("sharpe_ratio", 0.0))
    mdd = float(metrics.get("max_drawdown_pct", 0.0))
    bench_mdd = float(metrics.get("benchmark_max_drawdown_pct", 0.0))
    tx_costs = float(metrics.get("total_transaction_costs", 0.0))

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            label="총 수익률",
            value=f"{total_return:+.2f}%",
            delta=f"B&H {bench_return:+.2f}%",
        )
    with col2:
        st.metric(
            label="Buy & Hold 대비 초과수익",
            value=f"{excess_return:+.2f}%p",
        )
    with col3:
        st.metric(
            label="Sharpe Ratio",
            value=f"{sharpe:.2f}",
        )
    with col4:
        st.metric(
            label="MDD",
            value=f"{mdd:.2f}%",
            delta=f"B&H {bench_mdd:.2f}%",
            delta_color="off",
        )
    with col5:
        st.metric(
            label="총 거래비용",
            value=f"₩{tx_costs:,.0f}",
        )


def _render_charts(chart_df: pd.DataFrame) -> None:
    """전략 vs Buy&Hold 누적 수익률 차트 + Drawdown Underwater 차트 렌더링."""
    if go is not None:
        # 1. Strategy vs Buy & Hold Cumulative Return Overlay Chart
        return_fig = go.Figure()
        return_fig.add_trace(
            go.Scatter(
                x=chart_df["date"],
                y=chart_df["strategy_return_pct"],
                mode="lines",
                name="AI 전략 누적 수익률 (%)",
                line=dict(color="#38BDF8", width=2.4),
            )
        )
        return_fig.add_trace(
            go.Scatter(
                x=chart_df["date"],
                y=chart_df["buy_hold_return_pct"],
                mode="lines",
                name="Buy & Hold 누적 수익률 (%)",
                line=dict(color="#9CA3AF", width=1.8, dash="dash"),
            )
        )
        return_fig.add_hline(y=0.0, line_width=1, line_dash="dot", line_color="#374151")
        return_fig.update_layout(
            title=dict(text="📈 전략 vs Buy & Hold 누적 수익률 비교 (%)", font=dict(color="#F3F4F6", size=14)),
            xaxis_title="날짜",
            yaxis_title="누적 수익률 (%)",
            height=360,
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
        st.plotly_chart(return_fig, use_container_width=True)

        # 2. Drawdown Underwater Chart
        dd_fig = go.Figure()
        dd_fig.add_trace(
            go.Scatter(
                x=chart_df["date"],
                y=chart_df["drawdown_pct"],
                mode="lines",
                name="전략 낙폭 (Drawdown %)",
                line=dict(color="#3B82F6", width=1.8),
                fill="tozeroy",
                fillcolor="rgba(59, 130, 246, 0.18)",
            )
        )
        dd_fig.update_layout(
            title=dict(text="🌊 Drawdown (Underwater) 차트", font=dict(color="#F3F4F6", size=14)),
            xaxis_title="날짜",
            yaxis_title="고점 대비 낙폭 (%)",
            height=260,
            margin=dict(l=10, r=10, t=45, b=10),
            plot_bgcolor="#0B0F19",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#9CA3AF", size=11),
            xaxis=dict(gridcolor="#1F2937", zerolinecolor="#1F2937"),
            yaxis=dict(gridcolor="#1F2937", zerolinecolor="#374151"),
            hovermode="x unified",
            showlegend=False,
        )
        st.plotly_chart(dd_fig, use_container_width=True)
    else:
        indexed = chart_df.set_index("date")
        st.markdown("#### 📈 전략 vs Buy & Hold 누적 수익률 비교 (%)")
        st.line_chart(indexed[["strategy_return_pct", "buy_hold_return_pct"]])
        st.markdown("#### 🌊 Drawdown (Underwater) 차트")
        st.area_chart(indexed[["drawdown_pct"]])


def _render_grid_search_heatmap(
    sim_df: pd.DataFrame,
    base_config: BacktestConfig,
) -> None:
    """손절×익절 파라미터 그리드 서치 Sharpe 히트맵 렌더링."""
    with st.expander("🔥 손절 × 익절 Sharpe 히트맵 (파라미터 그리드 서치)", expanded=False):
        ctrl1, ctrl2 = st.columns([1.4, 1.0])
        with ctrl1:
            use_oos_split = st.checkbox(
                "Train/Test 분할 검증 (70% 학습 / 30% Out-of-Sample, Look-ahead 방지)",
                value=True,
                key="sim_grid_use_oos",
            )
        with ctrl2:
            objective_label = st.radio(
                "최적화 기준",
                options=["Sharpe Ratio", "총 수익률 (%)"],
                horizontal=True,
                key="sim_grid_objective",
            )

        objective = "sharpe_ratio" if objective_label == "Sharpe Ratio" else "total_return_pct"
        train_ratio = 0.7 if (use_oos_split and len(sim_df) >= 10) else None

        grid_res = run_stop_take_grid_search(
            sim_df,
            stop_losses=_GRID_STOP_LOSSES,
            take_profits=_GRID_TAKE_PROFITS,
            base_config=base_config,
            train_ratio=train_ratio,
            objective=objective,
        )

        best = grid_res["best_combo"]
        oos = grid_res["oos_evaluation"]

        info_cols = st.columns(4 if oos is not None else 3)
        with info_cols[0]:
            st.metric(
                "최적 손절 / 익절",
                f"{best['stop_loss'] * 100:.0f}% / +{best['take_profit'] * 100:.0f}%",
            )
        with info_cols[1]:
            st.metric(
                "최적 Sharpe (Train)" if oos is not None else "최적 Sharpe",
                f"{best['sharpe_ratio']:.2f}",
            )
        with info_cols[2]:
            st.metric(
                "최적 수익률 (Train)" if oos is not None else "최적 수익률",
                f"{best['total_return_pct']:+.2f}%",
            )
        if oos is not None:
            with info_cols[3]:
                st.metric(
                    "OOS 검증 Sharpe",
                    f"{oos['sharpe_ratio']:.2f}",
                    delta=f"OOS 수익률 {oos['total_return_pct']:+.2f}%",
                    delta_color="off",
                )

        sharpe_matrix = grid_res["sharpe_matrix"]
        return_matrix = grid_res["return_matrix"]
        x_labels = [f"+{tp * 100:.0f}%" for tp in sharpe_matrix.columns]
        y_labels = [f"{sl * 100:.0f}%" for sl in sharpe_matrix.index]

        if go is not None:
            z_values = sharpe_matrix.to_numpy(dtype=float)
            ret_values = return_matrix.to_numpy(dtype=float)
            text_values = [
                [
                    f"{z_values[i, j]:.2f}<br>({ret_values[i, j]:+.1f}%)"
                    for j in range(z_values.shape[1])
                ]
                for i in range(z_values.shape[0])
            ]
            fig = go.Figure(
                data=go.Heatmap(
                    z=z_values,
                    x=x_labels,
                    y=y_labels,
                    colorscale="RdYlGn",
                    text=text_values,
                    texttemplate="%{text}",
                    textfont={"size": 11},
                    colorbar=dict(title="Sharpe"),
                )
            )
            fig.update_layout(
                title=dict(
                    text="🔥 손절(Stop-Loss) × 익절(Take-Profit) Sharpe Ratio 히트맵",
                    font=dict(color="#F3F4F6", size=14),
                ),
                xaxis_title="익절라인 (Take-Profit)",
                yaxis_title="손절라인 (Stop-Loss)",
                height=360,
                margin=dict(l=10, r=10, t=45, b=10),
                plot_bgcolor="#0B0F19",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#9CA3AF", size=11),
                xaxis=dict(gridcolor="#1F2937"),
                yaxis=dict(gridcolor="#1F2937"),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            display_df = sharpe_matrix.copy()
            display_df.index = y_labels
            display_df.columns = x_labels
            st.dataframe(display_df.round(3), use_container_width=True)


def render_backtest_simulator() -> None:
    """실전 백테스트 & 리스크 시뮬레이터 탭 UI 렌더링."""
    st.markdown("### 🎛️ 실전 백테스트 시뮬레이터")
    st.caption(
        "수수료·매도세·슬리피지 및 손절/익절/트레일링 스탑 리스크 제어를 실시간으로 조정해 "
        "전략 성과와 Buy & Hold 벤치마크를 비교합니다."
    )

    local_csvs = _discover_local_backtest_csvs()
    source_options = ["데모 시뮬레이션 데이터 (내장)"] + list(local_csvs.keys())

    # 데이터 소스 & 기본 설정
    src_col1, src_col2, src_col3, src_col4 = st.columns([2, 1, 1, 1])
    with src_col1:
        source_label = st.selectbox(
            "데이터 소스",
            options=source_options,
            index=0,
            key="sim_data_source",
        )
    with src_col2:
        default_capital = int(st.session_state.get("portfolio_number_input", 10_000_000))
        initial_capital = float(
            st.number_input(
                "초기 자본금 (원)",
                min_value=1_000_000,
                max_value=1_000_000_000,
                value=max(default_capital, 1_000_000),
                step=1_000_000,
                key="sim_initial_capital",
            )
        )
    with src_col3:
        n_days = int(
            st.slider(
                "시뮬레이션 거래일",
                min_value=60,
                max_value=504,
                value=252,
                step=21,
                key="sim_n_days",
                disabled=(source_label in local_csvs),
            )
        )
    with src_col4:
        seed = int(
            st.number_input(
                "데모 시드",
                min_value=1,
                max_value=9999,
                value=42,
                step=1,
                key="sim_seed",
                disabled=(source_label in local_csvs),
            )
        )

    st.markdown("#### 🎯 1-Click 전략 프리셋")
    preset_cols = st.columns(len(STRATEGY_PRESETS))
    for col, (preset_name, preset_cfg) in zip(preset_cols, STRATEGY_PRESETS.items()):
        with col:
            st.button(
                preset_name,
                key=f"sim_preset_btn_{preset_name}",
                help=str(preset_cfg["description"]),
                use_container_width=True,
                on_click=_apply_strategy_preset,
                args=(preset_name,),
            )

    active_preset = st.session_state.get("sim_active_preset")
    if active_preset in STRATEGY_PRESETS:
        st.caption(f"적용된 프리셋: **{active_preset}** — {STRATEGY_PRESETS[active_preset]['description']}")

    st.markdown("#### ⚙️ 거래비용 및 리스크 제어 파라미터")
    cost_col, risk_col = st.columns(2)

    with cost_col:
        commission_pct = st.slider(
            "수수료 (%)",
            min_value=0.0,
            max_value=0.50,
            value=0.015,
            step=0.005,
            format="%.3f%%",
            help="매수/매도 체결 시 각각 적용되는 증권사 수수료율",
            key="sim_commission_pct",
        )
        sell_tax_pct = st.slider(
            "매도세 (%)",
            min_value=0.0,
            max_value=0.50,
            value=0.18,
            step=0.01,
            format="%.2f%%",
            help="KRX 증권거래세 (매도 시에만 부과)",
            key="sim_sell_tax_pct",
        )
        slippage_pct = st.slider(
            "슬리피지 (%)",
            min_value=0.0,
            max_value=0.50,
            value=0.05,
            step=0.01,
            format="%.2f%%",
            help="매수 시 불리한 상향 체결, 매도 시 불리한 하향 체결 비용",
            key="sim_slippage_pct",
        )

    with risk_col:
        stop_loss_pct = st.slider(
            "손절라인 Stop-Loss (%) · 0% 시 비활성화",
            min_value=0.0,
            max_value=20.0,
            value=5.0,
            step=0.5,
            format="%.1f%%",
            help="진입가 대비 설정 비율 이상 하락 시 즉시 청산",
            key="sim_stop_loss_pct",
        )
        take_profit_pct = st.slider(
            "익절라인 Take-Profit (%) · 0% 시 비활성화",
            min_value=0.0,
            max_value=50.0,
            value=10.0,
            step=1.0,
            format="%.1f%%",
            help="진입가 대비 설정 비율 이상 상승 시 수익 확정",
            key="sim_take_profit_pct",
        )
        trailing_stop_pct = st.slider(
            "트레일링 스탑 Trailing Stop (%) · 0% 시 비활성화",
            min_value=0.0,
            max_value=40.0,
            value=20.0,
            step=1.0,
            format="%.1f%%",
            help="진입 이후 최고가 대비 설정 비율 이상 하락 시 청산",
            key="sim_trailing_stop_pct",
        )

    sim_df = _load_simulator_dataset(source_label, local_csvs, n_days=n_days, seed=seed)

    config = BacktestConfig(
        initial_capital=initial_capital,
        commission_rate=commission_pct / 100.0,
        sell_tax_rate=sell_tax_pct / 100.0,
        slippage_rate=slippage_pct / 100.0,
        stop_loss=(-stop_loss_pct / 100.0) if stop_loss_pct > 0.0 else None,
        take_profit=(take_profit_pct / 100.0) if take_profit_pct > 0.0 else None,
        trailing_stop=(trailing_stop_pct / 100.0) if trailing_stop_pct > 0.0 else None,
    )

    result = run_realistic_backtest(
        prices=sim_df,
        probabilities=sim_df["probability"],
        config=config,
    )
    chart_df = build_equity_and_drawdown_df(result)

    st.markdown("---")
    _render_kpi_cards(result.metrics)
    st.markdown("---")
    _render_charts(chart_df)
    _render_grid_search_heatmap(sim_df, config)

    with st.expander(f"📋 체결 내역 상세 ({result.metrics['total_trades']}건)", expanded=False):
        if result.trades:
            trades_df = pd.DataFrame(result.trades)[
                [
                    "buy_date",
                    "sell_date",
                    "buy_price",
                    "sell_price",
                    "shares",
                    "total_transaction_costs",
                    "profit",
                    "profit_rate",
                    "reason",
                ]
            ]
            st.dataframe(trades_df, use_container_width=True)
        else:
            st.info("현재 조건에서 종료된 거래가 없습니다.")
