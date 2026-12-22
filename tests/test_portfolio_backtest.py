"""Unit tests for the multi-stock portfolio backtest and correlation engine."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.portfolio_backtest import (
    build_semiconductor_demo_universe,
    run_portfolio_backtest,
)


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


class TestPortfolioBacktestCore:
    """Verify core portfolio aggregation, weighting, benchmark, and contribution math."""

    def test_equal_weight_exact_math_zero_cost(self) -> None:
        dates = pd.bdate_range("2025-01-02", periods=4)
        stock_a = _make_stock_df([100.0, 110.0, 120.0, 150.0], [0.9, 0.9, 0.9, 0.9], dates)
        stock_b = _make_stock_df([200.0, 200.0, 180.0, 220.0], [0.9, 0.9, 0.9, 0.9], dates)

        result = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            weight_mode="equal",
            commission_rate=0.0,
            tax_rate=0.0,
            slippage_rate=0.0,
            initial_capital=10_000_000.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        assert result["weights"] == pytest.approx({"A": 0.5, "B": 0.5})

        # A gains +50% on 5M -> 7.5M; B gains +10% on 5M -> 5.5M; Total -> 13.0M (+30%)
        eq = result["equity_curve"]
        expected_equity = np.array(
            [
                10_000_000.0,
                5_000_000.0 * 1.1 + 5_000_000.0 * 1.0,
                5_000_000.0 * 1.2 + 5_000_000.0 * 0.9,
                5_000_000.0 * 1.5 + 5_000_000.0 * 1.1,
            ]
        )
        np.testing.assert_allclose(eq["portfolio_value"].to_numpy(), expected_equity)
        np.testing.assert_allclose(eq["benchmark_value"].to_numpy(), expected_equity)

        assert result["total_return_pct"] == pytest.approx(30.0)
        assert result["benchmark_total_return_pct"] == pytest.approx(30.0)
        assert result["per_stock_contribution"]["A"]["contribution_pct"] == pytest.approx(25.0)
        assert result["per_stock_contribution"]["B"]["contribution_pct"] == pytest.approx(5.0)
        assert (
            result["per_stock_contribution"]["A"]["contribution_pct"]
            + result["per_stock_contribution"]["B"]["contribution_pct"]
        ) == pytest.approx(result["total_return_pct"])
        assert result["win_rate_pct"] == pytest.approx(100.0)

    def test_inverse_volatility_assigns_higher_weight_to_lower_vol_stock(self) -> None:
        rng = np.random.default_rng(123)
        n_days = 100
        dates = pd.bdate_range("2025-01-02", periods=n_days)

        low_vol_returns = rng.normal(0.0005, 0.005, size=n_days)
        low_vol_returns[0] = 0.0
        high_vol_returns = rng.normal(0.0005, 0.035, size=n_days)
        high_vol_returns[0] = 0.0

        low_vol_df = _make_stock_df(
            (100.0 * np.cumprod(1.0 + low_vol_returns)).tolist(),
            [0.8] * n_days,
            dates,
        )
        high_vol_df = _make_stock_df(
            (100.0 * np.cumprod(1.0 + high_vol_returns)).tolist(),
            [0.8] * n_days,
            dates,
        )

        result = run_portfolio_backtest(
            {"LOW_VOL": low_vol_df, "HIGH_VOL": high_vol_df},
            weight_mode="inverse_vol",
        )

        weights = result["weights"]
        assert sum(weights.values()) == pytest.approx(1.0)
        assert weights["LOW_VOL"] > weights["HIGH_VOL"]
        assert weights["LOW_VOL"] > 0.75

    def test_correlation_matrix_positive_and_negative_pairs(self) -> None:
        dates = pd.bdate_range("2025-01-02", periods=6)
        # Base returns: +10%, -10%, +10%, -10%, +10%
        base_rets = np.array([0.0, 0.10, -0.10, 0.10, -0.10, 0.10])
        opp_rets = -base_rets

        p_a = (100.0 * np.cumprod(1.0 + base_rets)).tolist()
        p_b = (200.0 * np.cumprod(1.0 + base_rets)).tolist()
        p_c = (150.0 * np.cumprod(1.0 + opp_rets)).tolist()

        result = run_portfolio_backtest(
            {
                "A": _make_stock_df(p_a, dates=dates),
                "B": _make_stock_df(p_b, dates=dates),
                "C": _make_stock_df(p_c, dates=dates),
            }
        )

        corr = result["correlation_matrix"]
        assert list(corr.index) == ["A", "B", "C"]
        assert list(corr.columns) == ["A", "B", "C"]
        assert corr.loc["A", "A"] == pytest.approx(1.0)
        assert corr.loc["A", "B"] == pytest.approx(1.0, abs=1e-9)
        assert corr.loc["A", "C"] == pytest.approx(-1.0, abs=1e-9)
        assert corr.loc["B", "C"] == pytest.approx(-1.0, abs=1e-9)

    def test_transaction_costs_reduce_final_portfolio_value(self) -> None:
        universe = build_semiconductor_demo_universe(n_days=120, seed=7)
        subset = {k: universe[k] for k in list(universe.keys())[:3]}

        zero_cost = run_portfolio_backtest(
            subset,
            commission_rate=0.0,
            tax_rate=0.0,
            slippage_rate=0.0,
        )
        with_cost = run_portfolio_backtest(
            subset,
            commission_rate=0.0005,
            tax_rate=0.002,
            slippage_rate=0.001,
        )

        assert with_cost["metrics"]["total_transaction_costs"] > 0.0
        assert (
            with_cost["equity_curve"]["portfolio_value"].iloc[-1]
            < zero_cost["equity_curve"]["portfolio_value"].iloc[-1]
        )


class TestPortfolioBacktestEdgeCases:
    """Verify edge-case handling: single stock, missing dates, zero variance, invalid inputs."""

    def test_single_stock_portfolio(self) -> None:
        stock = _make_stock_df([100.0, 110.0, 105.0, 120.0], [0.8, 0.8, 0.8, 0.8])
        result = run_portfolio_backtest({"ONLY": stock}, weight_mode="inverse_vol")

        assert result["weights"] == {"ONLY": 1.0}
        assert result["correlation_matrix"].shape == (1, 1)
        assert result["correlation_matrix"].loc["ONLY", "ONLY"] == pytest.approx(1.0)
        assert len(result["equity_curve"]) == 4
        assert np.isfinite(result["sharpe_ratio"])
        assert result["max_drawdown_pct"] <= 0.0

    def test_missing_dates_alignment(self) -> None:
        full_dates = pd.bdate_range("2025-01-02", periods=6)
        # Stock B is missing day 0 (leading gap) and day 3 (interior gap)
        partial_dates = full_dates[[1, 2, 4, 5]]

        stock_a = _make_stock_df([100.0, 102.0, 104.0, 103.0, 106.0, 108.0], dates=full_dates)
        stock_b = _make_stock_df([50.0, 52.0, 55.0, 56.0], dates=partial_dates)

        result = run_portfolio_backtest({"A": stock_a, "B": stock_b}, weight_mode="equal")

        eq = result["equity_curve"]
        assert len(eq) == 6
        assert np.isfinite(eq["portfolio_value"].to_numpy()).all()
        assert np.isfinite(eq["benchmark_value"].to_numpy()).all()
        assert np.isfinite(result["correlation_matrix"].to_numpy()).all()

    def test_zero_variance_all_flat_and_partial_flat(self) -> None:
        dates = pd.bdate_range("2025-01-02", periods=10)
        flat_a = _make_stock_df([100.0] * 10, [0.9] * 10, dates)
        flat_b = _make_stock_df([200.0] * 10, [0.9] * 10, dates)

        all_flat = run_portfolio_backtest(
            {"FLAT_A": flat_a, "FLAT_B": flat_b},
            weight_mode="inverse_vol",
            commission_rate=0.0,
            tax_rate=0.0,
            slippage_rate=0.0,
        )
        assert all_flat["weights"] == pytest.approx({"FLAT_A": 0.5, "FLAT_B": 0.5})
        assert all_flat["sharpe_ratio"] == pytest.approx(0.0)
        assert all_flat["max_drawdown_pct"] == pytest.approx(0.0)
        corr = all_flat["correlation_matrix"]
        assert corr.loc["FLAT_A", "FLAT_A"] == pytest.approx(1.0)
        assert corr.loc["FLAT_A", "FLAT_B"] == pytest.approx(0.0)

        # Partial zero variance: one flat stock + one moving stock
        moving = _make_stock_df(
            [100.0, 105.0, 102.0, 108.0, 112.0, 110.0, 115.0, 118.0, 114.0, 120.0],
            [0.9] * 10,
            dates,
        )
        partial_flat = run_portfolio_backtest(
            {"FLAT": flat_a, "MOVING": moving},
            weight_mode="inverse_vol",
        )
        assert sum(partial_flat["weights"].values()) == pytest.approx(1.0)
        assert np.isfinite(list(partial_flat["weights"].values())).all()
        assert np.isfinite(partial_flat["correlation_matrix"].to_numpy()).all()

    def test_invalid_inputs_raise_value_error(self) -> None:
        valid_df = _make_stock_df([100.0, 105.0, 110.0])

        with pytest.raises(ValueError, match="non-empty"):
            run_portfolio_backtest({})

        with pytest.raises(ValueError, match="weight_mode"):
            run_portfolio_backtest({"A": valid_df}, weight_mode="risk_magic")

        with pytest.raises(ValueError, match="initial_capital"):
            run_portfolio_backtest({"A": valid_df}, initial_capital=0.0)

        with pytest.raises(ValueError, match="non-empty DataFrame"):
            run_portfolio_backtest({"A": pd.DataFrame()})

        with pytest.raises(ValueError, match="close"):
            run_portfolio_backtest({"A": pd.DataFrame({"probability": [0.8, 0.9]})})

        with pytest.raises(ValueError, match="probability"):
            run_portfolio_backtest({"A": pd.DataFrame({"close": [100.0, 105.0]})})

        with pytest.raises(ValueError, match="vol_lookback"):
            run_portfolio_backtest({"A": valid_df}, vol_lookback=1)

    def test_inverse_vol_weights_have_no_lookahead_bias(self) -> None:
        """Mutating post-warmup prices must not alter inverse-volatility allocation weights."""
        rng = np.random.default_rng(2025)
        n_days = 80
        lookback = 20
        dates = pd.bdate_range("2025-01-02", periods=n_days)

        rets_a = rng.normal(0.0005, 0.006, size=n_days)
        rets_a[0] = 0.0
        rets_b = rng.normal(0.0005, 0.025, size=n_days)
        rets_b[0] = 0.0

        prices_a = 100.0 * np.cumprod(1.0 + rets_a)
        prices_b = 100.0 * np.cumprod(1.0 + rets_b)

        baseline_res = run_portfolio_backtest(
            {
                "A": _make_stock_df(prices_a.tolist(), [0.9] * n_days, dates),
                "B": _make_stock_df(prices_b.tolist(), [0.9] * n_days, dates),
            },
            weight_mode="inverse_vol",
            vol_lookback=lookback,
        )

        # Severely mutate late-period prices for stock A (index >= lookback)
        mutated_prices_a = prices_a.copy()
        for idx in range(lookback, n_days):
            mutated_prices_a[idx] = mutated_prices_a[idx - 1] * (1.20 if idx % 2 == 0 else 0.82)

        mutated_res = run_portfolio_backtest(
            {
                "A": _make_stock_df(mutated_prices_a.tolist(), [0.9] * n_days, dates),
                "B": _make_stock_df(prices_b.tolist(), [0.9] * n_days, dates),
            },
            weight_mode="inverse_vol",
            vol_lookback=lookback,
        )

        assert baseline_res["warmup_periods"] == lookback
        assert baseline_res["weights"] == pytest.approx(mutated_res["weights"], rel=0.0, abs=1e-12)
        assert baseline_res["weights"]["A"] > baseline_res["weights"]["B"]

        # No trades may execute before the warm-up window finishes
        trade_start = dates[lookback]
        for trade in baseline_res["trades"] + mutated_res["trades"]:
            assert pd.Timestamp(trade["buy_date"]) >= trade_start

    def test_missing_dates_never_trigger_trade_execution(self) -> None:
        """Missing calendar dates for a stock must not trigger synthetic buy/sell trades."""
        all_dates = pd.bdate_range("2025-01-02", periods=8)
        observed_b_idx = [0, 1, 4, 6, 7]
        missing_b_dates = {all_dates[i] for i in range(8) if i not in observed_b_idx}
        observed_b_dates = all_dates[observed_b_idx]

        stock_a = _make_stock_df(
            [100.0, 102.0, 104.0, 103.0, 105.0, 107.0, 106.0, 109.0],
            [0.9, 0.9, 0.2, 0.9, 0.9, 0.2, 0.9, 0.9],
            all_dates,
        )
        # Stock B has alternating signals that would trade on D2/D3/D5 if forward-filled
        stock_b = _make_stock_df(
            [50.0, 52.0, 56.0, 54.0, 60.0],
            [0.9, 0.1, 0.9, 0.1, 0.9],
            observed_b_dates,
        )

        result = run_portfolio_backtest(
            {"A": stock_a, "B": stock_b},
            weight_mode="equal",
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        b_trades = [t for t in result["trades"] if t["ticker"] == "B"]
        assert len(b_trades) >= 2
        for trade in b_trades:
            assert pd.Timestamp(trade["buy_date"]) not in missing_b_dates
            assert pd.Timestamp(trade["sell_date"]) not in missing_b_dates
            assert pd.Timestamp(trade["buy_date"]) in set(observed_b_dates)
            assert pd.Timestamp(trade["sell_date"]) in set(observed_b_dates)

        assert len(result["equity_curve"]) == 8
        assert np.isfinite(result["equity_curve"]["portfolio_value"].to_numpy()).all()


class TestSemiconductorDemoUniverse:
    """Verify the 7-stock semiconductor demo universe integrates cleanly."""

    @pytest.mark.parametrize("weight_mode", ["equal", "inverse_vol"])
    def test_seven_stock_universe_end_to_end(self, weight_mode: str) -> None:
        universe = build_semiconductor_demo_universe(n_days=180, seed=42)
        assert len(universe) == 7

        result = run_portfolio_backtest(universe, weight_mode=weight_mode)
        assert len(result["weights"]) == 7
        assert sum(result["weights"].values()) == pytest.approx(1.0)
        assert len(result["equity_curve"]) == 180
        assert result["correlation_matrix"].shape == (7, 7)
        assert (result["equity_curve"]["drawdown_pct"] <= 1e-12).all()
        assert result["max_drawdown_pct"] == pytest.approx(
            float(result["equity_curve"]["drawdown_pct"].min())
        )

        contrib_sum = sum(
            item["contribution_pct"] for item in result["per_stock_contribution"].values()
        )
        assert contrib_sum == pytest.approx(result["total_return_pct"])
