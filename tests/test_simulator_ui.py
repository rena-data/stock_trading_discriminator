"""Unit tests for pure NumPy/Pandas backtest simulator UI helpers."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.backtesting import (
    BacktestConfig,
    build_demo_price_and_signals,
    build_equity_and_drawdown_df,
    run_realistic_backtest,
)


class TestBuildDemoPriceAndSignals:
    """Verify deterministic synthetic dataset generation for the simulator."""

    def test_default_shape_columns_and_bounds(self) -> None:
        df = build_demo_price_and_signals(n_days=252, seed=42)

        assert list(df.columns) == ["date", "close", "probability"]
        assert len(df) == 252
        assert (df["close"] > 0.0).all()
        assert np.isfinite(df["close"]).all()
        assert ((df["probability"] >= 0.0) & (df["probability"] <= 1.0)).all()
        assert df["date"].is_monotonic_increasing

    def test_deterministic_with_seed_and_varies_across_seeds(self) -> None:
        df_a = build_demo_price_and_signals(n_days=120, seed=7)
        df_b = build_demo_price_and_signals(n_days=120, seed=7)
        df_c = build_demo_price_and_signals(n_days=120, seed=99)

        pd.testing.assert_frame_equal(df_a, df_b)
        assert not np.allclose(df_a["close"].to_numpy(), df_c["close"].to_numpy())

    def test_invalid_arguments_raise_value_error(self) -> None:
        with pytest.raises(ValueError, match="n_days"):
            build_demo_price_and_signals(n_days=1)
        with pytest.raises(ValueError, match="start_price"):
            build_demo_price_and_signals(n_days=10, start_price=0.0)


class TestBuildEquityAndDrawdownDf:
    """Verify equity curve, cumulative return, and drawdown DataFrame construction."""

    def test_integration_with_demo_data_and_realistic_backtest(self) -> None:
        demo_df = build_demo_price_and_signals(n_days=252, seed=42)
        config = BacktestConfig(
            initial_capital=10_000_000.0,
            commission_rate=0.00015,
            sell_tax_rate=0.0018,
            slippage_rate=0.0005,
            stop_loss=-0.05,
            take_profit=0.10,
            trailing_stop=0.20,
        )

        result = run_realistic_backtest(
            prices=demo_df,
            probabilities=demo_df["probability"],
            config=config,
        )
        chart_df = build_equity_and_drawdown_df(result)

        required_cols = {
            "strategy_equity",
            "buy_hold_equity",
            "strategy_return_pct",
            "buy_hold_return_pct",
            "drawdown_pct",
        }
        assert required_cols.issubset(chart_df.columns)
        assert len(chart_df) == len(demo_df)
        assert np.isfinite(chart_df[list(required_cols)].to_numpy(dtype=float)).all()

        # Drawdown is always <= 0 and its minimum matches computed MDD
        assert (chart_df["drawdown_pct"] <= 1e-12).all()
        assert float(chart_df["drawdown_pct"].min()) == pytest.approx(
            float(result.metrics["max_drawdown_pct"])
        )

        # Final cumulative return matches metrics
        assert float(chart_df["strategy_return_pct"].iloc[-1]) == pytest.approx(
            float(result.metrics["total_return_pct"])
        )
        assert float(chart_df["buy_hold_return_pct"].iloc[-1]) == pytest.approx(
            float(result.metrics["benchmark_total_return_pct"])
        )

        # Demo dataset produces realistic trading activity
        assert result.metrics["total_trades"] > 0
        assert result.metrics["total_transaction_costs"] > 0.0

    def test_exact_drawdown_and_return_values_on_known_path(self) -> None:
        prices = [100.0, 120.0, 90.0, 110.0]
        probs = [0.9, 0.9, 0.9, 0.9]
        cfg = BacktestConfig(
            initial_capital=10_000.0,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
            allow_fractional_shares=True,
            force_close_end=True,
        )

        result = run_realistic_backtest(prices, probs, config=cfg)
        chart_df = build_equity_and_drawdown_df(result)

        # Strategy is 100% invested from day 0 with zero costs -> matches buy & hold
        np.testing.assert_allclose(
            chart_df["strategy_equity"].to_numpy(),
            np.array([10_000.0, 12_000.0, 9_000.0, 11_000.0]),
        )
        np.testing.assert_allclose(
            chart_df["buy_hold_equity"].to_numpy(),
            np.array([10_000.0, 12_000.0, 9_000.0, 11_000.0]),
        )
        np.testing.assert_allclose(
            chart_df["strategy_return_pct"].to_numpy(),
            np.array([0.0, 20.0, -10.0, 10.0]),
        )
        np.testing.assert_allclose(
            chart_df["buy_hold_return_pct"].to_numpy(),
            np.array([0.0, 20.0, -10.0, 10.0]),
        )
        # Peak is 12,000 on day 1 -> day 2 drop to 9,000 is -25%, day 3 at 11,000 is -8.3333%
        np.testing.assert_allclose(
            chart_df["drawdown_pct"].to_numpy(),
            np.array([0.0, 0.0, -25.0, (11_000.0 - 12_000.0) / 12_000.0 * 100.0]),
        )

    def test_empty_equity_curve_raises_value_error(self) -> None:
        empty_result = run_realistic_backtest([100.0, 105.0], [0.8, 0.2])
        empty_result.equity_curve = pd.DataFrame()
        with pytest.raises(ValueError, match="non-empty"):
            build_equity_and_drawdown_df(empty_result)
