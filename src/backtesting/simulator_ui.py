"""Pure NumPy/Pandas helpers for the Streamlit Backtest & Risk Simulator UI.

Kept free of Streamlit/Plotly imports so unit tests and CI checks run fast
without requiring frontend dependencies.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation import BacktestResult


def build_equity_and_drawdown_df(result: BacktestResult) -> pd.DataFrame:
    """Build a chart-ready DataFrame of equity curves, cumulative returns, and drawdown.

    Args:
        result: Output of :func:`src.evaluation.run_realistic_backtest`.

    Returns:
        DataFrame containing ``date``, ``strategy_equity``, ``buy_hold_equity``,
        ``strategy_return_pct``, ``buy_hold_return_pct``, and ``drawdown_pct``.
    """
    eq_df = result.equity_curve
    if eq_df is None or eq_df.empty:
        raise ValueError("result.equity_curve must be a non-empty DataFrame.")
    if "portfolio_value" not in eq_df.columns:
        raise ValueError("result.equity_curve must contain a 'portfolio_value' column.")

    initial_capital = float(result.config.initial_capital)
    if initial_capital <= 0.0:
        raise ValueError("result.config.initial_capital must be positive.")

    strategy_equity = eq_df["portfolio_value"].to_numpy(dtype=float)

    if "benchmark_value" in eq_df.columns:
        buy_hold_equity = eq_df["benchmark_value"].to_numpy(dtype=float)
    elif "price" in eq_df.columns:
        prices = eq_df["price"].to_numpy(dtype=float)
        if prices[0] <= 0.0:
            raise ValueError("Initial price must be positive.")
        buy_hold_equity = initial_capital * (prices / float(prices[0]))
    else:
        raise ValueError(
            "result.equity_curve must contain 'benchmark_value' or 'price'."
        )

    strategy_return_pct = (strategy_equity / initial_capital - 1.0) * 100.0
    buy_hold_return_pct = (buy_hold_equity / initial_capital - 1.0) * 100.0

    running_max = np.maximum.accumulate(strategy_equity)
    drawdown_pct = np.where(
        running_max > 0.0,
        (strategy_equity - running_max) / np.where(running_max > 0.0, running_max, 1.0) * 100.0,
        0.0,
    )

    dates = eq_df["date"].tolist() if "date" in eq_df.columns else list(eq_df.index)

    return pd.DataFrame(
        {
            "date": dates,
            "strategy_equity": strategy_equity,
            "buy_hold_equity": buy_hold_equity,
            "strategy_return_pct": strategy_return_pct,
            "buy_hold_return_pct": buy_hold_return_pct,
            "drawdown_pct": drawdown_pct,
        }
    )


def build_demo_price_and_signals(
    n_days: int = 252,
    seed: int = 42,
    start_price: float = 70_000.0,
) -> pd.DataFrame:
    """Generate deterministic demo OHLC-close prices and model buy probabilities.

    Provides a self-contained dataset with realistic multi-regime trend cycles
    and momentum-aligned signal probabilities so the simulator UI works even
    when local SQLite/CSV data files are absent.

    Args:
        n_days: Number of trading days to generate (must be >= 2).
        seed: Random seed for reproducible demo output.
        start_price: Initial share price in KRW (must be positive).

    Returns:
        DataFrame with columns ``date``, ``close``, and ``probability``.
    """
    if n_days < 2:
        raise ValueError("n_days must be at least 2.")
    if start_price <= 0.0:
        raise ValueError("start_price must be positive.")

    rng = np.random.default_rng(seed)

    # Smooth regime drift (alternating bull/bear/sideways phases) + daily volatility
    t = np.linspace(0.0, 2.5 * np.pi, n_days)
    regime_drift = 0.0005 + 0.0018 * np.sin(t)
    daily_shocks = rng.normal(loc=0.0, scale=0.016, size=n_days)
    daily_returns = np.clip(regime_drift + daily_shocks, -0.15, 0.15)
    daily_returns[0] = 0.0

    close_prices = start_price * np.cumprod(1.0 + daily_returns)

    # Build noisy model buy probabilities correlated with short-term momentum
    close_series = pd.Series(close_prices)
    short_mom = close_series.pct_change(periods=5).fillna(0.0).to_numpy(dtype=float)
    raw_score = 0.45 + 12.0 * short_mom + 180.0 * regime_drift + rng.normal(0.0, 0.45, size=n_days)
    probabilities = 1.0 / (1.0 + np.exp(-raw_score))
    probabilities = np.clip(probabilities, 0.02, 0.98)

    dates = pd.bdate_range(end=pd.Timestamp("2025-12-31"), periods=n_days)

    return pd.DataFrame(
        {
            "date": dates,
            "close": np.round(close_prices, 2),
            "probability": np.round(probabilities, 4),
        }
    )
