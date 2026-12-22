"""Unit tests for walk-forward validation, realistic backtesting, and benchmark metrics."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.backtesting import (
    BacktestConfig,
    compute_performance_metrics,
    generate_walk_forward_splits,
    run_realistic_backtest,
)
from src.evaluation import safe_finite_mean, sanitize_optional_float
from src.ml.aggregate_backtest_results import aggregate_backtest_results


class TestWalkForwardSplits:
    """Verify chronological walk-forward splitting and zero look-ahead leakage."""

    def test_expanding_mode_chronological_and_no_leakage(self) -> None:
        splits = generate_walk_forward_splits(
            n_samples=100,
            train_size=40,
            val_size=10,
            test_size=10,
            mode="expanding",
            purge_gap=0,
        )

        # Expected offsets: 0 (end 60), 10 (end 70), 20 (end 80), 30 (end 90), 40 (end 100)
        assert len(splits) == 5

        for idx, split in enumerate(splits):
            assert split.fold == idx
            # Expanding window always anchored at 0 and grows by step_size=10
            assert split.train_start == 0
            assert len(split.train_indices) == 40 + idx * 10
            assert len(split.val_indices) == 10
            assert len(split.test_indices) == 10

            # Strict chronological ordering with zero overlap
            assert split.train_end < split.val_start
            assert split.val_end < split.test_start
            assert set(split.train_indices).isdisjoint(split.val_indices)
            assert set(split.val_indices).isdisjoint(split.test_indices)
            assert set(split.train_indices).isdisjoint(split.test_indices)

        # Out-of-sample test windows advance monotonically without overlap
        for prev, curr in zip(splits, splits[1:]):
            assert prev.test_end < curr.test_start

    def test_rolling_mode_fixed_train_window(self) -> None:
        splits = generate_walk_forward_splits(
            n_samples=80,
            train_size=30,
            val_size=10,
            test_size=10,
            step_size=10,
            mode="rolling",
            purge_gap=0,
        )

        assert len(splits) == 4
        for idx, split in enumerate(splits):
            assert len(split.train_indices) == 30
            assert split.train_start == idx * 10
            assert split.train_end == idx * 10 + 29
            assert split.val_start == split.train_end + 1
            assert split.test_start == split.val_end + 1

    def test_purge_gap_enforced_between_partitions(self) -> None:
        purge_gap = 5
        splits = generate_walk_forward_splits(
            n_samples=120,
            train_size=50,
            val_size=15,
            test_size=15,
            mode="expanding",
            purge_gap=purge_gap,
        )

        assert len(splits) == 3
        for split in splits:
            # Exactly `purge_gap` observations dropped between train/val and val/test
            assert split.val_start - split.train_end == purge_gap + 1
            assert split.test_start - split.val_end == purge_gap + 1
            assert np.max(split.train_indices) + purge_gap < np.min(split.val_indices)
            assert np.max(split.val_indices) + purge_gap < np.min(split.test_indices)

    def test_insufficient_samples_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="minimum required"):
            generate_walk_forward_splits(
                n_samples=50,
                train_size=30,
                val_size=15,
                test_size=10,
                purge_gap=2,
            )

    def test_invalid_arguments_raise_value_error(self) -> None:
        with pytest.raises(ValueError):
            generate_walk_forward_splits(100, 40, 10, 10, mode="invalid")  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            generate_walk_forward_splits(100, 40, 10, 10, purge_gap=-1)


class TestRealisticBacktest:
    """Verify transaction costs, slippage, and risk-control exit rules."""

    def test_transaction_costs_and_slippage_reduce_net_return(self) -> None:
        prices = [100.0, 102.0, 105.0, 108.0, 104.0, 109.0]
        probs = [0.8, 0.7, 0.7, 0.2, 0.8, 0.2]

        zero_cost_cfg = BacktestConfig(
            initial_capital=10_000_000.0,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )
        realistic_cfg = BacktestConfig(
            initial_capital=10_000_000.0,
            commission_rate=0.00015,
            sell_tax_rate=0.0018,
            slippage_rate=0.0005,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
        )

        res_zero = run_realistic_backtest(prices, probs, config=zero_cost_cfg)
        res_real = run_realistic_backtest(prices, probs, config=realistic_cfg)

        assert res_zero.metrics["total_trades"] == 2
        assert res_real.metrics["total_trades"] == 2
        assert res_real.metrics["total_transaction_costs"] > 0.0
        assert res_zero.metrics["total_transaction_costs"] == 0.0
        assert res_real.metrics["final_value"] < res_zero.metrics["final_value"]
        assert res_real.metrics["total_return_pct"] < res_zero.metrics["total_return_pct"]

        # Execution prices reflect adverse slippage on both sides
        first_trade = res_real.trades[0]
        assert first_trade["execution_buy_price"] == pytest.approx(100.0 * 1.0005)
        assert first_trade["execution_sell_price"] == pytest.approx(108.0 * 0.9995)
        assert first_trade["sell_tax"] > 0.0
        assert first_trade["buy_fee"] > 0.0
        assert first_trade["sell_fee"] > 0.0

    def test_stop_loss_trigger(self) -> None:
        # Entry at 100, drops -6% on day 2 -> triggers -5% stop_loss even with bullish prob
        prices = [100.0, 98.0, 94.0, 90.0]
        probs = [0.8, 0.8, 0.8, 0.8]

        result = run_realistic_backtest(
            prices,
            probs,
            stop_loss=-0.05,
            take_profit=None,
            trailing_stop=None,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
        )

        # First trade closed by stop_loss at 94.0
        assert result.trades[0]["reason"] == "stop_loss"
        assert result.trades[0]["buy_price"] == pytest.approx(100.0)
        assert result.trades[0]["sell_price"] == pytest.approx(94.0)
        assert result.trades[0]["profit"] < 0.0

    def test_take_profit_trigger(self) -> None:
        # Entry at 100, rises +12% on day 2 -> triggers +10% take_profit
        prices = [100.0, 105.0, 112.0, 115.0]
        probs = [0.8, 0.8, 0.8, 0.2]

        result = run_realistic_backtest(
            prices,
            probs,
            stop_loss=None,
            take_profit=0.10,
            trailing_stop=None,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
        )

        assert len(result.trades) == 1
        assert result.trades[0]["reason"] == "take_profit"
        assert result.trades[0]["sell_price"] == pytest.approx(112.0)
        assert result.trades[0]["profit"] > 0.0

    def test_trailing_stop_trigger(self) -> None:
        # Entry at 100, rallies to peak 150, then drops to 118 (-21.3% from peak) -> triggers 20% trailing_stop
        prices = [100.0, 125.0, 150.0, 130.0, 118.0, 110.0]
        probs = [0.8, 0.8, 0.8, 0.8, 0.8, 0.2]

        result = run_realistic_backtest(
            prices,
            probs,
            stop_loss=None,
            take_profit=None,
            trailing_stop=0.20,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
        )

        assert len(result.trades) == 1
        assert result.trades[0]["reason"] == "trailing_stop"
        assert result.trades[0]["sell_price"] == pytest.approx(118.0)
        assert result.trades[0]["profit"] > 0.0

    def test_dataframe_input_preserves_dates_and_accounting_identity(self) -> None:
        df = pd.DataFrame(
            {
                "date": pd.date_range("2025-01-01", periods=5, freq="D"),
                "close": [1000.0, 1050.0, 1100.0, 1080.0, 1120.0],
            }
        )
        probs = [0.9, 0.8, 0.8, 0.8, 0.8]

        result = run_realistic_backtest(
            df,
            probs,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
            force_close_end=True,
        )

        assert len(result.trades) == 1
        assert result.trades[0]["reason"] == "force_close"
        # Final cash equals initial capital + realized profit across all closed trades
        realized_profit = sum(t["profit"] for t in result.trades)
        assert result.metrics["final_value"] == pytest.approx(
            result.config.initial_capital + realized_profit
        )

    def test_force_close_end_false_tracks_open_position_transaction_costs(self) -> None:
        prices = [100.0, 102.0, 104.0, 106.0]
        probs = [0.9, 0.8, 0.8, 0.8]

        cfg = BacktestConfig(
            initial_capital=1_000_000.0,
            commission_rate=0.00015,
            sell_tax_rate=0.0018,
            slippage_rate=0.0005,
            stop_loss=None,
            take_profit=None,
            trailing_stop=None,
            force_close_end=False,
        )
        result = run_realistic_backtest(prices, probs, config=cfg)

        # Position remains open at the end -> closed-trade stats stay at 0
        assert result.trades == []
        assert result.metrics["total_trades"] == 0
        assert result.metrics["win_rate_pct"] == pytest.approx(0.0)
        assert result.metrics["profit_factor"] == pytest.approx(0.0)

        # Entry execution commission + slippage must still be counted in total_transaction_costs
        exec_buy_price = 100.0 * (1.0 + cfg.slippage_rate)
        unit_cost = exec_buy_price * (1.0 + cfg.commission_rate)
        shares = float(int(cfg.initial_capital // unit_cost))
        expected_buy_fee = shares * exec_buy_price * cfg.commission_rate
        expected_buy_slippage = shares * (exec_buy_price - 100.0)
        expected_tx_costs = expected_buy_fee + expected_buy_slippage

        assert result.metrics["total_transaction_costs"] > 0.0
        assert result.metrics["total_transaction_costs"] == pytest.approx(expected_tx_costs)

        # Also verify closed trade + still-open position accumulates both costs
        mixed_prices = [100.0, 110.0, 105.0, 108.0]
        mixed_probs = [0.9, 0.1, 0.9, 0.8]
        mixed_result = run_realistic_backtest(mixed_prices, mixed_probs, config=cfg)

        assert len(mixed_result.trades) == 1
        assert mixed_result.metrics["total_trades"] == 1
        assert mixed_result.metrics["win_rate_pct"] == pytest.approx(100.0)
        assert (
            mixed_result.metrics["total_transaction_costs"]
            > mixed_result.trades[0]["total_transaction_costs"]
        )


class TestPerformanceMetrics:
    """Verify deterministic math for Total Return, CAGR, Sharpe, MDD, and Buy & Hold."""

    def test_exact_return_cagr_sharpe_mdd_and_benchmark(self) -> None:
        # 5-point equity curve with known peak-to-trough drawdown: 120 -> 90 (-25%)
        equity = np.array([100.0, 120.0, 90.0, 108.0, 121.0])
        # Buy & Hold drops 50% from 200 -> 100 and ends at 110 (-45% total)
        benchmark = np.array([200.0, 180.0, 100.0, 105.0, 110.0])
        trades = [
            {"profit": 300.0, "total_transaction_costs": 10.0},
            {"profit": -100.0, "total_transaction_costs": 5.0},
            {"profit": 200.0, "total_transaction_costs": 8.0},
        ]

        metrics = compute_performance_metrics(
            equity_curve=equity,
            benchmark_prices=benchmark,
            trades=trades,
            initial_capital=100.0,
            periods_per_year=252,
            risk_free_rate=0.0,
        )

        # Total Return
        assert metrics["total_return_pct"] == pytest.approx(21.0)
        assert metrics["benchmark_total_return_pct"] == pytest.approx(-45.0)
        assert metrics["excess_return_pct"] == pytest.approx(66.0)

        # CAGR over n_periods = 4 steps
        expected_cagr = ((121.0 / 100.0) ** (252 / 4) - 1.0) * 100.0
        assert metrics["cagr_pct"] == pytest.approx(expected_cagr)

        # Max Drawdown: strategy -25%, benchmark -50%, delta = +25%p (better)
        assert metrics["max_drawdown_pct"] == pytest.approx(-25.0)
        assert metrics["benchmark_max_drawdown_pct"] == pytest.approx(-50.0)
        assert metrics["mdd_delta_pct"] == pytest.approx(25.0)

        # Sharpe Ratio (sample std, ddof=1)
        daily_rets = np.diff(equity) / equity[:-1]
        expected_sharpe = math.sqrt(252) * (np.mean(daily_rets) / np.std(daily_rets, ddof=1))
        assert metrics["sharpe_ratio"] == pytest.approx(expected_sharpe)

        # Trade statistics
        assert metrics["total_trades"] == 3
        assert metrics["win_rate_pct"] == pytest.approx(2 / 3 * 100.0)
        assert metrics["profit_factor"] == pytest.approx(500.0 / 100.0)
        assert metrics["total_transaction_costs"] == pytest.approx(23.0)

    def test_flat_equity_curve_has_zero_sharpe_and_zero_mdd(self) -> None:
        equity = [100.0, 100.0, 100.0, 100.0]
        metrics = compute_performance_metrics(equity_curve=equity)

        assert metrics["total_return_pct"] == pytest.approx(0.0)
        assert metrics["cagr_pct"] == pytest.approx(0.0)
        assert metrics["sharpe_ratio"] == pytest.approx(0.0)
        assert metrics["max_drawdown_pct"] == pytest.approx(0.0)
        assert metrics["total_trades"] == 0
        assert metrics["profit_factor"] == pytest.approx(0.0)


class TestMissingAndNonFiniteMetrics:
    """Verify NaN/non-finite metric sanitization for CSV aggregation and JSON responses."""

    def test_sanitize_optional_float_and_safe_finite_mean(self) -> None:
        assert sanitize_optional_float(None) is None
        assert sanitize_optional_float(float("nan")) is None
        assert sanitize_optional_float(np.nan) is None
        assert sanitize_optional_float(pd.NA) is None
        assert sanitize_optional_float(float("inf")) is None
        assert sanitize_optional_float(float("-inf")) is None
        assert sanitize_optional_float(np.float64(1.25)) == pytest.approx(1.25)
        assert sanitize_optional_float(0.0) == pytest.approx(0.0)

        assert safe_finite_mean([1.0, float("nan"), float("inf"), 3.0]) == pytest.approx(2.0)
        assert safe_finite_mean([float("nan"), float("-inf"), None]) is None
        assert safe_finite_mean([]) is None

    def test_aggregate_missing_results_csv_produces_json_safe_sanitized_metrics(
        self, tmp_path: Path
    ) -> None:
        # 005930 has both trades and backtest results CSV
        pd.DataFrame(
            [
                {
                    "buy_date": "2025-01-01",
                    "sell_date": "2025-01-05",
                    "profit": 500_000.0,
                    "total_transaction_costs": 25_000.0,
                }
            ]
        ).to_csv(tmp_path / "005930_trades.csv", index=False)
        pd.DataFrame(
            {
                "price": [100.0, 105.0, 102.0, 108.0],
                "portfolio_value": [10_000_000.0, 10_300_000.0, 10_100_000.0, 10_500_000.0],
            }
        ).to_csv(tmp_path / "005930_backtest_results.csv", index=False)

        # 000660 has trades CSV only (no results CSV -> NaN sharpe_ratio & max_drawdown in CSV)
        pd.DataFrame(
            [
                {
                    "buy_date": "2025-01-01",
                    "sell_date": "2025-01-05",
                    "profit": -200_000.0,
                    "total_transaction_costs": 20_000.0,
                }
            ]
        ).to_csv(tmp_path / "000660_trades.csv", index=False)

        aggregate_backtest_results(backtest_dir=tmp_path)

        summary_df = pd.read_csv(tmp_path / "backtest_summary.csv", dtype={"ticker": str})
        summary_df["ticker"] = summary_df["ticker"].str.zfill(6)

        missing_row = summary_df[summary_df["ticker"] == "000660"].iloc[0]
        present_row = summary_df[summary_df["ticker"] == "005930"].iloc[0]

        # Raw CSV read yields NaN for missing metrics; sanitization converts them to None
        assert pd.isna(missing_row["sharpe_ratio"])
        assert pd.isna(missing_row["max_drawdown"])

        item_payload = {
            "ticker": str(missing_row["ticker"]),
            "sharpe_ratio": sanitize_optional_float(missing_row.get("sharpe_ratio")),
            "max_drawdown": sanitize_optional_float(missing_row.get("max_drawdown")),
        }
        assert item_payload["sharpe_ratio"] is None
        assert item_payload["max_drawdown"] is None
        # Must serialize cleanly with strict JSON (allow_nan=False, matching FastAPI/Starlette)
        json.dumps(item_payload, allow_nan=False)

        summary_payload = {
            "avg_return": safe_finite_mean(summary_df["total_return"]),
            "avg_sharpe": safe_finite_mean(summary_df["sharpe_ratio"]),
            "avg_mdd": safe_finite_mean(summary_df["max_drawdown"]),
        }
        assert summary_payload["avg_sharpe"] == pytest.approx(float(present_row["sharpe_ratio"]))
        assert summary_payload["avg_mdd"] == pytest.approx(float(present_row["max_drawdown"]))
        json.dumps(summary_payload, allow_nan=False)

        # When every row lacks a results CSV, summary averages sanitize to None (not NaN)
        only_missing_df = summary_df[summary_df["ticker"] == "000660"]
        all_missing_payload = {
            "avg_sharpe": safe_finite_mean(only_missing_df["sharpe_ratio"]),
            "avg_mdd": safe_finite_mean(only_missing_df["max_drawdown"]),
        }
        assert all_missing_payload["avg_sharpe"] is None
        assert all_missing_payload["avg_mdd"] is None
        json.dumps(all_missing_payload, allow_nan=False)
