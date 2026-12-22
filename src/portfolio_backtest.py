"""Multi-stock portfolio backtesting and return-correlation engine.

Extends single-stock realistic backtesting (`src.evaluation.run_realistic_backtest`)
to a multi-asset semiconductor portfolio with:
1. Date alignment across stocks with missing-date handling.
2. Equal-weight (`equal`) and inverse-volatility risk-parity (`inverse_vol`) allocation.
3. Daily portfolio equity curve vs. equal-weight sector Buy & Hold benchmark.
4. Per-stock PnL contribution, annualized Sharpe ratio, max drawdown (MDD),
   win rate, and pairwise return correlation matrix.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.evaluation import BacktestConfig, compute_performance_metrics, run_realistic_backtest

SEMICONDUCTOR_UNIVERSE: tuple[dict[str, Any], ...] = (
    {"ticker": "005930", "name": "삼성전자", "start_price": 72_000.0, "beta": 0.85, "idio_vol": 0.011},
    {"ticker": "000660", "name": "SK하이닉스", "start_price": 175_000.0, "beta": 1.15, "idio_vol": 0.016},
    {"ticker": "042700", "name": "한미반도체", "start_price": 95_000.0, "beta": 1.35, "idio_vol": 0.024},
    {"ticker": "039030", "name": "이오테크닉스", "start_price": 140_000.0, "beta": 1.10, "idio_vol": 0.021},
    {"ticker": "000990", "name": "DB하이텍", "start_price": 46_000.0, "beta": 0.90, "idio_vol": 0.017},
    {"ticker": "011070", "name": "LG이노텍", "start_price": 210_000.0, "beta": 0.75, "idio_vol": 0.015},
    {"ticker": "403870", "name": "HPSP", "start_price": 34_000.0, "beta": 1.25, "idio_vol": 0.023},
)


def _normalize_single_stock_df(ticker: str, df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize a single stock DataFrame into (date, close, probability)."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError(f"Stock DataFrame for {ticker!r} must be a non-empty DataFrame.")

    price_col = "close" if "close" in df.columns else ("price" if "price" in df.columns else None)
    if price_col is None:
        raise ValueError(f"Stock DataFrame for {ticker!r} must contain a 'close' or 'price' column.")

    prob_col = (
        "probability"
        if "probability" in df.columns
        else ("signal" if "signal" in df.columns else None)
    )
    if prob_col is None:
        raise ValueError(
            f"Stock DataFrame for {ticker!r} must contain a 'probability' or 'signal' column."
        )

    dates = df["date"] if "date" in df.columns else pd.Series(df.index, index=df.index)
    cleaned = pd.DataFrame(
        {
            "date": dates.to_numpy(),
            "close": pd.to_numeric(df[price_col], errors="coerce").to_numpy(dtype=float),
            "probability": pd.to_numeric(df[prob_col], errors="coerce").to_numpy(dtype=float),
        }
    )

    cleaned = cleaned.dropna(subset=["date", "close", "probability"])
    cleaned = cleaned[np.isfinite(cleaned["close"]) & (cleaned["close"] > 0.0)]
    cleaned = cleaned[np.isfinite(cleaned["probability"])]
    if cleaned.empty:
        raise ValueError(f"Stock DataFrame for {ticker!r} has no valid positive price rows.")

    cleaned["probability"] = cleaned["probability"].clip(0.0, 1.0)
    cleaned = cleaned.drop_duplicates(subset=["date"], keep="last").sort_values("date")
    return cleaned.set_index("date")


def _align_stock_frames(
    normalized: dict[str, pd.DataFrame],
) -> tuple[pd.Index, pd.DataFrame, pd.DataFrame]:
    """Align close prices and signal probabilities across stocks on the union of dates.

    Missing interior dates are forward-filled (0% return, hold signal), while
    leading missing dates before a stock's first observation are back-filled for
    price (flat 0% return) and assigned 0.0 probability (stay in cash).
    """
    union_index = normalized[next(iter(normalized))].index
    for frame in normalized.values():
        union_index = union_index.union(frame.index)
    union_index = union_index.sort_values()

    prices_cols: dict[str, pd.Series] = {}
    probs_cols: dict[str, pd.Series] = {}

    for ticker, frame in normalized.items():
        reindexed = frame.reindex(union_index)
        close_aligned = reindexed["close"].ffill().bfill()
        prob_aligned = reindexed["probability"].ffill().fillna(0.0)
        prices_cols[ticker] = close_aligned.astype(float)
        probs_cols[ticker] = prob_aligned.astype(float)

    prices_df = pd.DataFrame(prices_cols, index=union_index)
    probs_df = pd.DataFrame(probs_cols, index=union_index)
    return union_index, prices_df, probs_df


def _compute_weights(prices_df: pd.DataFrame, weight_mode: str) -> dict[str, float]:
    """Compute portfolio allocation weights for 'equal' or 'inverse_vol'."""
    tickers = list(prices_df.columns)
    n_stocks = len(tickers)

    if weight_mode == "equal" or n_stocks == 1:
        return {ticker: 1.0 / n_stocks for ticker in tickers}

    if weight_mode != "inverse_vol":
        raise ValueError(
            f"Unsupported weight_mode: {weight_mode!r}. Expected 'equal' or 'inverse_vol'."
        )

    returns_df = prices_df.pct_change().iloc[1:]
    if returns_df.empty or len(returns_df) < 2:
        return {ticker: 1.0 / n_stocks for ticker in tickers}

    vols: dict[str, float] = {}
    for ticker in tickers:
        series = returns_df[ticker].to_numpy(dtype=float)
        std = float(np.std(series, ddof=1)) if len(series) > 1 else 0.0
        vols[ticker] = std if np.isfinite(std) else 0.0

    positive_vols = [v for v in vols.values() if v > 1e-12]
    if not positive_vols:
        return {ticker: 1.0 / n_stocks for ticker in tickers}

    floor_vol = min(positive_vols)
    inv_vols = {ticker: 1.0 / max(vol, floor_vol) for ticker, vol in vols.items()}
    total_inv_vol = float(sum(inv_vols.values()))
    return {ticker: inv_vol / total_inv_vol for ticker, inv_vol in inv_vols.items()}


def _compute_correlation_matrix(prices_df: pd.DataFrame) -> pd.DataFrame:
    """Compute finite, symmetric pairwise daily return correlation matrix."""
    tickers = list(prices_df.columns)
    n_stocks = len(tickers)

    if n_stocks == 1:
        return pd.DataFrame([[1.0]], index=tickers, columns=tickers, dtype=float)

    returns_df = prices_df.pct_change().iloc[1:]
    if returns_df.empty or len(returns_df) < 2:
        return pd.DataFrame(np.eye(n_stocks, dtype=float), index=tickers, columns=tickers)

    corr = returns_df.corr().astype(float)
    corr = corr.fillna(0.0)
    corr_values = corr.to_numpy(copy=True)
    np.fill_diagonal(corr_values, 1.0)
    corr_values = np.clip(corr_values, -1.0, 1.0)
    return pd.DataFrame(corr_values, index=tickers, columns=tickers)


def run_portfolio_backtest(
    stock_series: dict[str, pd.DataFrame],
    weight_mode: str = "equal",
    commission_rate: float = 0.00015,
    tax_rate: float = 0.0018,
    slippage_rate: float = 0.0005,
    initial_capital: float = 10_000_000.0,
    *,
    stop_loss: float | None = -0.05,
    take_profit: float | None = 0.10,
    trailing_stop: float | None = 0.20,
    buy_threshold: float = 0.5,
    sell_threshold: float = 0.4,
    periods_per_year: int = 252,
    risk_free_rate: float = 0.0,
) -> dict[str, Any]:
    """Run a multi-stock portfolio backtest with realistic transaction costs.

    Args:
        stock_series: Mapping of stock identifier to DataFrame with `close` (or `price`),
            `probability` (or `signal`), and optional `date` column (or date index).
        weight_mode: Portfolio allocation scheme, either `"equal"` or `"inverse_vol"`.
        commission_rate: Brokerage commission rate applied on buys and sells.
        tax_rate: KRX sell transaction tax rate applied on sells.
        slippage_rate: Adverse execution slippage rate per side.
        initial_capital: Total starting portfolio capital in KRW.
        stop_loss: Optional negative stop-loss threshold (e.g. -0.05).
        take_profit: Optional positive take-profit threshold (e.g. 0.10).
        trailing_stop: Optional trailing-stop drawdown fraction in (0, 1).
        buy_threshold: Probability threshold to enter a long position.
        sell_threshold: Probability threshold to exit a long position.
        periods_per_year: Trading periods per year for annualization.
        risk_free_rate: Annualized risk-free rate for Sharpe ratio.

    Returns:
        Dictionary containing aligned daily `equity_curve`, `weights`,
        `per_stock_contribution`, `correlation_matrix`, `metrics`, `trades`,
        and top-level summary metrics (`total_return_pct`, `sharpe_ratio`,
        `max_drawdown_pct`, `win_rate_pct`, `benchmark_total_return_pct`).
    """
    if not isinstance(stock_series, dict) or len(stock_series) == 0:
        raise ValueError("stock_series must be a non-empty dictionary of stock DataFrames.")
    if weight_mode not in ("equal", "inverse_vol"):
        raise ValueError(
            f"Unsupported weight_mode: {weight_mode!r}. Expected 'equal' or 'inverse_vol'."
        )
    if initial_capital <= 0.0:
        raise ValueError("initial_capital must be positive.")

    normalized = {
        str(ticker): _normalize_single_stock_df(str(ticker), df)
        for ticker, df in stock_series.items()
    }

    aligned_dates, prices_df, probs_df = _align_stock_frames(normalized)
    weights = _compute_weights(prices_df, weight_mode)
    correlation_matrix = _compute_correlation_matrix(prices_df)

    n_stocks = len(weights)
    n_dates = len(aligned_dates)
    equal_bench_capital = initial_capital / n_stocks

    portfolio_equity = np.zeros(n_dates, dtype=float)
    benchmark_equity = np.zeros(n_dates, dtype=float)
    per_stock_contribution: dict[str, dict[str, float | int]] = {}
    all_trades: list[dict[str, Any]] = []
    total_tx_costs = 0.0

    for ticker, weight in weights.items():
        allocated_capital = initial_capital * weight
        stock_config = BacktestConfig(
            initial_capital=allocated_capital,
            commission_rate=commission_rate,
            sell_tax_rate=tax_rate,
            slippage_rate=slippage_rate,
            stop_loss=stop_loss,
            take_profit=take_profit,
            trailing_stop=trailing_stop,
            buy_threshold=buy_threshold,
            sell_threshold=sell_threshold,
            allow_fractional_shares=True,
            force_close_end=True,
            periods_per_year=periods_per_year,
            risk_free_rate=risk_free_rate,
        )

        price_arr = prices_df[ticker].to_numpy(dtype=float)
        prob_arr = probs_df[ticker].to_numpy(dtype=float)

        stock_result = run_realistic_backtest(
            prices=price_arr,
            probabilities=prob_arr,
            dates=aligned_dates.tolist(),
            config=stock_config,
        )

        sleeve_equity = stock_result.equity_curve["portfolio_value"].to_numpy(dtype=float)
        portfolio_equity += sleeve_equity
        benchmark_equity += equal_bench_capital * (price_arr / float(price_arr[0]))

        final_sleeve_value = float(sleeve_equity[-1])
        pnl = final_sleeve_value - allocated_capital
        contribution_pct = (pnl / initial_capital) * 100.0
        stock_tx_cost = float(stock_result.metrics["total_transaction_costs"])
        total_tx_costs += stock_tx_cost

        per_stock_contribution[ticker] = {
            "weight": float(weight),
            "allocated_capital": float(allocated_capital),
            "final_value": final_sleeve_value,
            "pnl": float(pnl),
            "contribution_pct": float(contribution_pct),
            "stock_return_pct": float(stock_result.metrics["total_return_pct"]),
            "benchmark_return_pct": float(stock_result.metrics["benchmark_total_return_pct"]),
            "sharpe_ratio": float(stock_result.metrics["sharpe_ratio"]),
            "max_drawdown_pct": float(stock_result.metrics["max_drawdown_pct"]),
            "total_trades": int(stock_result.metrics["total_trades"]),
            "win_rate_pct": float(stock_result.metrics["win_rate_pct"]),
            "total_transaction_costs": stock_tx_cost,
        }

        for trade in stock_result.trades:
            tagged_trade = dict(trade)
            tagged_trade["ticker"] = ticker
            all_trades.append(tagged_trade)

    metrics = compute_performance_metrics(
        equity_curve=portfolio_equity,
        benchmark_prices=benchmark_equity,
        trades=all_trades,
        initial_capital=initial_capital,
        periods_per_year=periods_per_year,
        risk_free_rate=risk_free_rate,
        total_transaction_costs=total_tx_costs,
    )

    running_max = np.maximum.accumulate(portfolio_equity)
    drawdown_pct = np.where(
        running_max > 0.0,
        (portfolio_equity - running_max) / np.where(running_max > 0.0, running_max, 1.0) * 100.0,
        0.0,
    )

    equity_df = pd.DataFrame(
        {
            "date": aligned_dates.tolist(),
            "portfolio_value": portfolio_equity,
            "benchmark_value": benchmark_equity,
            "portfolio_return_pct": (portfolio_equity / initial_capital - 1.0) * 100.0,
            "benchmark_return_pct": (benchmark_equity / initial_capital - 1.0) * 100.0,
            "drawdown_pct": drawdown_pct,
        }
    )
    equity_df["daily_return"] = equity_df["portfolio_value"].pct_change().fillna(0.0)

    return {
        "weight_mode": weight_mode,
        "weights": weights,
        "equity_curve": equity_df,
        "per_stock_contribution": per_stock_contribution,
        "correlation_matrix": correlation_matrix,
        "metrics": metrics,
        "trades": all_trades,
        "total_return_pct": float(metrics["total_return_pct"]),
        "sharpe_ratio": float(metrics["sharpe_ratio"]),
        "max_drawdown_pct": float(metrics["max_drawdown_pct"]),
        "win_rate_pct": float(metrics["win_rate_pct"]),
        "benchmark_total_return_pct": float(metrics["benchmark_total_return_pct"]),
    }


def build_semiconductor_demo_universe(
    n_days: int = 252,
    seed: int = 42,
) -> dict[str, pd.DataFrame]:
    """Generate a deterministic 7-stock Korean semiconductor demo universe.

    Each stock shares a common semiconductor sector cycle plus stock-specific
    beta and idiosyncratic volatility so portfolio weighting and correlation
    analytics behave realistically even without local CSV files.
    """
    if n_days < 2:
        raise ValueError("n_days must be at least 2.")

    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp("2025-12-31"), periods=n_days)

    t = np.linspace(0.0, 2.5 * np.pi, n_days)
    sector_drift = 0.0004 + 0.0016 * np.sin(t)
    sector_shocks = rng.normal(loc=0.0, scale=0.012, size=n_days)

    universe: dict[str, pd.DataFrame] = {}
    for spec in SEMICONDUCTOR_UNIVERSE:
        label = f"{spec['name']} ({spec['ticker']})"
        idio_shocks = rng.normal(loc=0.0, scale=float(spec["idio_vol"]), size=n_days)
        daily_returns = np.clip(
            sector_drift * float(spec["beta"])
            + float(spec["beta"]) * sector_shocks
            + idio_shocks,
            -0.18,
            0.18,
        )
        daily_returns[0] = 0.0

        close_prices = float(spec["start_price"]) * np.cumprod(1.0 + daily_returns)
        short_mom = pd.Series(close_prices).pct_change(periods=5).fillna(0.0).to_numpy(dtype=float)
        raw_score = (
            0.40
            + 11.0 * short_mom
            + 160.0 * sector_drift
            + rng.normal(0.0, 0.45, size=n_days)
        )
        probabilities = np.clip(1.0 / (1.0 + np.exp(-raw_score)), 0.02, 0.98)

        universe[label] = pd.DataFrame(
            {
                "date": dates,
                "close": np.round(close_prices, 2),
                "probability": np.round(probabilities, 4),
            }
        )

    return universe
