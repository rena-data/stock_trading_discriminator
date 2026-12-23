"""Unit tests for stop-loss/take-profit grid search and portfolio rebalancing."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.backtesting import build_demo_price_and_signals
from src.evaluation import BacktestConfig, run_realistic_backtest
from src.grid_search import run_stop_take_grid_search
from src.portfolio_backtest import build_semiconductor_demo_universe, run_portfolio_backtest


def _make_stock_df(
    prices: list[float],
    probabilities: list[float] | None = None,
    dates: pd.DatetimeIndex | list[str] | None = None,
) -> pd.DataFrame:
    n = len(prices)
    if probabilities is None:
        probabilities = [0.9] * n
    if dates is None:
        dates = pd.bdate_range("2025-01-02", periods=n)
    return pd.DataFrame(
        {
            "date": dates,
            "close": prices,
            "probability": probabilities,
        }
    )


class TestStopTakeGridSearch:
    """Verify 2D stop-loss x take-profit grid search and leak-free train/test split."""

    def test_matrix_shapes_and_exact_match_with_single_backtest(self) -> None:
        df = build_demo_price_and_signals(n_days=160, seed=42)
        stop_losses = [-0.03, -0.05, -0.08]
        take_profits = [0.06, 0.12]
        base_cfg = BacktestConfig(
            initial_capital=10_000_000.0,
            commission_rate=0.00015,
            sell_tax_rate=0.0018,
            slippage_rate=0.0005,
            trailing_stop=0.20,
        )

        res = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            base_config=base_cfg,
        )

        assert res["sharpe_matrix"].shape == (3, 2)
        assert res["return_matrix"].shape == (3, 2)
        assert res["mdd_matrix"].shape == (3, 2)
        assert list(res["sharpe_matrix"].index) == stop_losses
        assert list(res["sharpe_matrix"].columns) == take_profits
        assert len(res["results_table"]) == 6
        assert res["oos_evaluation"] is None
        assert res["split_index"] is None

        # Cross-check one cell directly against run_realistic_backtest
        direct = run_realistic_backtest(
            prices=df,
            probabilities=df["probability"],
            config=base_cfg,
            stop_loss=-0.05,
            take_profit=0.12,
        )
        assert res["sharpe_matrix"].loc[-0.05, 0.12] == pytest.approx(
            float(direct.metrics["sharpe_ratio"])
        )
        assert res["return_matrix"].loc[-0.05, 0.12] == pytest.approx(
            float(direct.metrics["total_return_pct"])
        )
        assert res["mdd_matrix"].loc[-0.05, 0.12] == pytest.approx(
            float(direct.metrics["max_drawdown_pct"])
        )

    def test_best_combo_matches_objective_and_costs_reduce_returns(self) -> None:
        df = build_demo_price_and_signals(n_days=200, seed=7)
        stop_losses = [-0.03, -0.05, -0.10]
        take_profits = [0.05, 0.10, 0.20]

        sharpe_res = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            objective="sharpe_ratio",
        )
        assert sharpe_res["best_combo"]["sharpe_ratio"] == pytest.approx(
            float(sharpe_res["sharpe_matrix"].to_numpy().max())
        )

        return_res = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            objective="total_return_pct",
        )
        assert return_res["best_combo"]["total_return_pct"] == pytest.approx(
            float(return_res["return_matrix"].to_numpy().max())
        )

        zero_cost = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
        )
        high_cost = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            commission_rate=0.001,
            sell_tax_rate=0.003,
            slippage_rate=0.002,
        )
        assert float(high_cost["return_matrix"].to_numpy().mean()) < float(
            zero_cost["return_matrix"].to_numpy().mean()
        )

    def test_train_test_split_has_zero_lookahead_bias(self) -> None:
        df = build_demo_price_and_signals(n_days=180, seed=99)
        stop_losses = [-0.03, -0.05, -0.08]
        take_profits = [0.08, 0.15]

        baseline = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            train_ratio=0.7,
        )
        split_idx = baseline["split_index"]
        assert split_idx == int(len(df) * 0.7)
        assert baseline["oos_evaluation"] is not None
        assert baseline["oos_evaluation"]["test_rows"] == len(df) - split_idx

        # Severely mutate the test slice; train matrices & best_combo must be unchanged
        mutated_df = df.copy()
        mutated_df.loc[split_idx:, "close"] = mutated_df.loc[split_idx:, "close"] * 0.5
        mutated_df.loc[split_idx:, "probability"] = 0.95

        mutated = run_stop_take_grid_search(
            mutated_df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            train_ratio=0.7,
        )
        pd.testing.assert_frame_equal(baseline["sharpe_matrix"], mutated["sharpe_matrix"])
        pd.testing.assert_frame_equal(baseline["return_matrix"], mutated["return_matrix"])
        assert baseline["best_combo"] == mutated["best_combo"]

    def test_reverse_and_shuffled_dates_sorted_chronologically_before_split(self) -> None:
        df = build_demo_price_and_signals(n_days=120, seed=17)
        stop_losses = [-0.03, -0.06]
        take_profits = [0.08, 0.15]

        chronological = run_stop_take_grid_search(
            df,
            stop_losses=stop_losses,
            take_profits=take_profits,
            train_ratio=0.7,
        )
        reversed_res = run_stop_take_grid_search(
            df.iloc[::-1].reset_index(drop=True),
            stop_losses=stop_losses,
            take_profits=take_profits,
            train_ratio=0.7,
        )
        shuffled_res = run_stop_take_grid_search(
            df.sample(frac=1.0, random_state=7).reset_index(drop=True),
            stop_losses=stop_losses,
            take_profits=take_profits,
            train_ratio=0.7,
        )

        for candidate in (reversed_res, shuffled_res):
            pd.testing.assert_frame_equal(
                chronological["sharpe_matrix"], candidate["sharpe_matrix"]
            )
            pd.testing.assert_frame_equal(
                chronological["return_matrix"], candidate["return_matrix"]
            )
            assert chronological["best_combo"] == candidate["best_combo"]
            assert chronological["oos_evaluation"]["total_return_pct"] == pytest.approx(
                candidate["oos_evaluation"]["total_return_pct"]
            )

    def test_invalid_inputs_raise_value_error(self) -> None:
        df = build_demo_price_and_signals(n_days=30, seed=1)

        with pytest.raises(ValueError, match="non-empty"):
            run_stop_take_grid_search(pd.DataFrame(), [-0.05], [0.10])
        with pytest.raises(ValueError, match="stop_losses"):
            run_stop_take_grid_search(df, [], [0.10])
        with pytest.raises(ValueError, match="negative"):
            run_stop_take_grid_search(df, [0.05], [0.10])
        with pytest.raises(ValueError, match="positive"):
            run_stop_take_grid_search(df, [-0.05], [-0.10])
        with pytest.raises(ValueError, match="train_ratio"):
            run_stop_take_grid_search(df, [-0.05], [0.10], train_ratio=1.0)
        with pytest.raises(ValueError, match="objective"):
            run_stop_take_grid_search(df, [-0.05], [0.10], objective="invalid")  # type: ignore[arg-type]


class TestPortfolioRebalancing:
    """Verify periodic rebalancing frequencies, turnover math, and backward compatibility."""

    def test_default_none_is_backward_compatible(self) -> None:
        universe = build_semiconductor_demo_universe(n_days=120, seed=42)
        subset = {k: universe[k] for k in list(universe.keys())[:3]}

        default_res = run_portfolio_backtest(subset, weight_mode="equal")
        explicit_none = run_portfolio_backtest(subset, weight_mode="equal", rebalance_freq="none")

        assert default_res["rebalance_freq"] == "none"
        assert default_res["rebalance_count"] == 0
        assert default_res["total_turnover"] == pytest.approx(0.0)
        assert default_res["rebalance_costs"] == pytest.approx(0.0)
        pd.testing.assert_frame_equal(default_res["equity_curve"], explicit_none["equity_curve"])

    def test_exact_monthly_rebalance_turnover_and_cost_math(self) -> None:
        # 2 trading days in Jan 2025, 2 trading days in Feb 2025 -> 1 monthly rebalance on Feb 3
        dates = pd.DatetimeIndex(["2025-01-30", "2025-01-31", "2025-02-03", "2025-02-04"])
        # Stock A doubles by Feb 3 (100 -> 200), Stock B stays flat (100 -> 100)
        stock_a = _make_stock_df([100.0, 150.0, 200.0, 200.0], [0.9, 0.9, 0.9, 0.9], dates)
        stock_b = _make_stock_df([100.0, 100.0, 100.0, 100.0], [0.9, 0.9, 0.9, 0.9], dates)

        # Zero-cost rebalance check:
        # Initial: A=5M, B=5M. On Feb 3 before rebalance: A=10M, B=5M, Total=15M.
        # Weights before rebalance: A=2/3, B=1/3. Target: A=0.5, B=0.5.
        # One-way turnover = 0.5 * (|0.5 - 2/3| + |0.5 - 1/3|) = 1/6.
        zero_res = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            weight_mode="equal",
            rebalance_freq="monthly",
            commission_rate=0.0,
            tax_rate=0.0,
            slippage_rate=0.0,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        assert zero_res["rebalance_count"] == 1
        assert zero_res["total_turnover"] == pytest.approx(1.0 / 6.0, rel=1e-9)
        assert zero_res["rebalance_costs"] == pytest.approx(0.0)
        assert zero_res["equity_curve"]["portfolio_value"].iloc[-1] == pytest.approx(15_000_000.0)

        # With explicit costs: selling 2.5M of A, buying 2.5M of B
        # sell_cost = 2.5M * (0.001 + 0.002 + 0.001) = 10,000
        # buy_cost  = 2.5M * (0.001 + 0.001) = 5,000
        cost_res = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            weight_mode="equal",
            rebalance_freq="monthly",
            commission_rate=0.001,
            tax_rate=0.002,
            slippage_rate=0.001,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )
        assert cost_res["rebalance_count"] == 1
        assert cost_res["total_turnover"] > 0.0
        assert cost_res["rebalance_costs"] > 0.0
        assert (
            cost_res["equity_curve"]["portfolio_value"].iloc[-1]
            < zero_res["equity_curve"]["portfolio_value"].iloc[-1]
        )

    @pytest.mark.parametrize("weight_mode", ["equal", "inverse_vol"])
    @pytest.mark.parametrize("rebalance_freq", ["monthly", "quarterly"])
    def test_monthly_and_quarterly_on_demo_universe(
        self,
        weight_mode: str,
        rebalance_freq: str,
    ) -> None:
        universe = build_semiconductor_demo_universe(n_days=252, seed=42)
        res = run_portfolio_backtest(
            universe,
            weight_mode=weight_mode,
            rebalance_freq=rebalance_freq,
        )

        assert res["rebalance_freq"] == rebalance_freq
        assert res["rebalance_count"] > 0
        assert res["total_turnover"] >= 0.0
        assert res["rebalance_costs"] >= 0.0
        assert len(res["equity_curve"]) == 252
        assert np.isfinite(res["equity_curve"]["portfolio_value"].to_numpy()).all()

        contrib_sum = sum(
            item["contribution_pct"] for item in res["per_stock_contribution"].values()
        )
        assert contrib_sum == pytest.approx(res["total_return_pct"], rel=1e-6, abs=1e-6)

    def test_monthly_rebalances_more_frequently_than_quarterly(self) -> None:
        universe = build_semiconductor_demo_universe(n_days=252, seed=42)
        monthly = run_portfolio_backtest(universe, rebalance_freq="monthly")
        quarterly = run_portfolio_backtest(universe, rebalance_freq="quarterly")

        assert monthly["rebalance_count"] > quarterly["rebalance_count"] > 0

    def test_single_stock_rebalancing_has_zero_turnover(self) -> None:
        dates = pd.bdate_range("2025-01-02", periods=60)
        prices = (100.0 * np.cumprod(1.0 + np.full(60, 0.002))).tolist()
        stock = _make_stock_df(prices, [0.9] * 60, dates)

        res = run_portfolio_backtest({"ONLY": stock}, rebalance_freq="monthly")
        assert res["rebalance_count"] >= 2
        assert res["total_turnover"] == pytest.approx(0.0)
        assert res["rebalance_costs"] == pytest.approx(0.0)

    def test_invalid_rebalance_freq_raises_value_error(self) -> None:
        valid_df = _make_stock_df([100.0, 105.0, 110.0])
        with pytest.raises(ValueError, match="rebalance_freq"):
            run_portfolio_backtest({"A": valid_df}, rebalance_freq="weekly")

    def test_rebalance_preserves_day0_execution_costs(self) -> None:
        dates = pd.DatetimeIndex(["2025-01-30", "2025-01-31", "2025-02-03", "2025-02-04"])
        stock_a = _make_stock_df([100.0, 110.0, 120.0, 125.0], [0.9, 0.9, 0.9, 0.9], dates)
        stock_b = _make_stock_df([100.0, 100.0, 100.0, 100.0], [0.9, 0.9, 0.9, 0.9], dates)

        no_rebal = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            rebalance_freq="none",
            commission_rate=0.005,
            tax_rate=0.002,
            slippage_rate=0.005,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )
        monthly = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            rebalance_freq="monthly",
            commission_rate=0.005,
            tax_rate=0.002,
            slippage_rate=0.005,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        # Day-0 buy fees/slippage must be preserved identically before first rebalance
        assert monthly["equity_curve"]["portfolio_value"].iloc[0] < 10_000_000.0
        assert monthly["equity_curve"]["portfolio_value"].iloc[0] == pytest.approx(
            no_rebal["equity_curve"]["portfolio_value"].iloc[0]
        )
        assert monthly["equity_curve"]["portfolio_value"].iloc[1] == pytest.approx(
            no_rebal["equity_curve"]["portfolio_value"].iloc[1]
        )

    def test_cash_to_cash_rebalance_incurs_zero_trading_cost(self) -> None:
        # Both stocks buy on Jan 30, diverge on Jan 31 and exit to cash (prob=0.1),
        # then rebalance on Feb 3 while 100% in cash -> zero rebalance fee/tax.
        dates = pd.DatetimeIndex(["2025-01-30", "2025-01-31", "2025-02-03", "2025-02-04"])
        stock_a = _make_stock_df([100.0, 150.0, 150.0, 150.0], [0.9, 0.1, 0.1, 0.1], dates)
        stock_b = _make_stock_df([100.0, 100.0, 100.0, 100.0], [0.9, 0.1, 0.1, 0.1], dates)

        res = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            rebalance_freq="monthly",
            commission_rate=0.005,
            tax_rate=0.005,
            slippage_rate=0.005,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        assert res["rebalance_count"] == 1
        assert res["total_turnover"] > 0.0
        assert res["rebalance_costs"] == pytest.approx(0.0)

    def test_post_rebalance_trades_reconcile_with_rebalanced_capital(self) -> None:
        # Jan 30: buy both (5M each). Jan 31: A doubles to 10M, B stays 5M; both exit to cash.
        # Feb 3 (monthly rebalance): cash reallocated to 7.5M each (zero cost).
        # Feb 4: both enter new trade; Feb 5: both gain +10% and force-close.
        dates = pd.DatetimeIndex(
            ["2025-01-30", "2025-01-31", "2025-02-03", "2025-02-04", "2025-02-05"]
        )
        stock_a = _make_stock_df(
            [100.0, 200.0, 200.0, 200.0, 220.0],
            [0.9, 0.1, 0.1, 0.9, 0.9],
            dates,
        )
        stock_b = _make_stock_df(
            [100.0, 100.0, 100.0, 100.0, 110.0],
            [0.9, 0.1, 0.1, 0.9, 0.9],
            dates,
        )

        res = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            rebalance_freq="monthly",
            commission_rate=0.0,
            tax_rate=0.0,
            slippage_rate=0.0,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        feb_trades = {
            t["ticker"]: t for t in res["trades"] if pd.Timestamp(t["buy_date"]) == dates[3]
        }
        assert set(feb_trades.keys()) == {"A", "B"}
        # After rebalancing 15M equally -> 7.5M each; +10% gain -> 750k profit each
        assert feb_trades["A"]["cost"] == pytest.approx(7_500_000.0)
        assert feb_trades["B"]["cost"] == pytest.approx(7_500_000.0)
        assert feb_trades["A"]["profit"] == pytest.approx(750_000.0)
        assert feb_trades["B"]["profit"] == pytest.approx(750_000.0)

        # Total profit across all trades equals final portfolio PnL (16.5M - 10M = 6.5M)
        total_trade_profit = sum(float(t["profit"]) for t in res["trades"])
        equity_pnl = float(res["equity_curve"]["portfolio_value"].iloc[-1]) - 10_000_000.0
        assert total_trade_profit == pytest.approx(equity_pnl)
