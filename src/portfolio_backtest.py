"""Multi-stock portfolio backtesting and return-correlation engine.

Extends single-stock realistic backtesting (`src.evaluation.run_realistic_backtest`)
to a multi-asset semiconductor portfolio with:
1. Per-stock observed-calendar execution (no synthetic trades on missing dates)
   aligned onto the union trading calendar via flat equity carry-forward.
2. Equal-weight (`equal`) and leak-free inverse-volatility (`inverse_vol`)
   allocation estimated strictly from a pre-backtest warm-up lookback window.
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


def _build_union_calendar_and_prices(
    normalized: dict[str, pd.DataFrame],
) -> tuple[pd.Index, pd.DataFrame]:
    """Build the sorted union date index and aligned close-price matrix for analytics."""
    union_index = normalized[next(iter(normalized))].index
    for frame in normalized.values():
        union_index = union_index.union(frame.index)
    union_index = union_index.sort_values()

    prices_cols = {
        ticker: frame["close"].reindex(union_index).ffill().bfill().astype(float)
        for ticker, frame in normalized.items()
    }
    return union_index, pd.DataFrame(prices_cols, index=union_index)


def _resolve_warmup_periods(
    n_dates: int,
    n_stocks: int,
    weight_mode: str,
    vol_lookback: int,
) -> int:
    """Resolve the pre-backtest warm-up window length for leak-free weight estimation."""
    if weight_mode != "inverse_vol" or n_stocks <= 1 or n_dates < 3:
        return 0
    if n_dates > vol_lookback:
        return vol_lookback
    return min(n_dates - 1, max(3, n_dates // 2))


def _compute_weights(
    normalized: dict[str, pd.DataFrame],
    aligned_dates: pd.Index,
    weight_mode: str,
    warmup_periods: int,
) -> dict[str, float]:
    """Compute portfolio allocation weights for 'equal' or pre-backtest 'inverse_vol'."""
    tickers = list(normalized.keys())
    n_stocks = len(tickers)

    if weight_mode == "equal" or n_stocks == 1 or warmup_periods < 3:
        return {ticker: 1.0 / n_stocks for ticker in tickers}

    if weight_mode != "inverse_vol":
        raise ValueError(
            f"Unsupported weight_mode: {weight_mode!r}. Expected 'equal' or 'inverse_vol'."
        )

    trade_start_date = aligned_dates[warmup_periods]
    return _compute_inverse_vol_weights_as_of(normalized, trade_start_date, vol_lookback=None)


def _compute_inverse_vol_weights_as_of(
    normalized: dict[str, pd.DataFrame],
    as_of_date: Any,
    vol_lookback: int | None,
) -> dict[str, float]:
    """Compute leak-free inverse-volatility weights strictly using closes before `as_of_date`."""
    tickers = list(normalized.keys())
    n_stocks = len(tickers)
    if n_stocks == 1:
        return {tickers[0]: 1.0}

    vols: dict[str, float] = {}
    for ticker, frame in normalized.items():
        # Strictly pre-date observed closes (date < as_of_date) to avoid look-ahead bias
        pre_closes = frame.loc[frame.index < as_of_date, "close"]
        if vol_lookback is not None and len(pre_closes) > vol_lookback + 1:
            pre_closes = pre_closes.iloc[-(vol_lookback + 1) :]
        pre_returns = pre_closes.pct_change().dropna().to_numpy(dtype=float)
        std = float(np.std(pre_returns, ddof=1)) if len(pre_returns) > 1 else 0.0
        vols[ticker] = std if np.isfinite(std) else 0.0

    positive_vols = [v for v in vols.values() if v > 1e-12]
    if not positive_vols:
        return {ticker: 1.0 / n_stocks for ticker in tickers}

    floor_vol = min(positive_vols)
    inv_vols = {ticker: 1.0 / max(vol, floor_vol) for ticker, vol in vols.items()}
    total_inv_vol = float(sum(inv_vols.values()))
    return {ticker: inv_vol / total_inv_vol for ticker, inv_vol in inv_vols.items()}


def _find_rebalance_indices(
    aligned_dates: pd.Index,
    start_idx: int,
    rebalance_freq: str,
) -> set[int]:
    """Identify calendar-based (or trading-day fallback) rebalance indices after `start_idx`."""
    n_dates = len(aligned_dates)
    if rebalance_freq == "none" or n_dates <= start_idx + 1:
        return set()

    if not pd.api.types.is_numeric_dtype(aligned_dates):
        dt_index = pd.to_datetime(aligned_dates, errors="coerce")
        if not dt_index.isna().any():
            indices: set[int] = set()
            for i in range(start_idx + 1, n_dates):
                prev_dt = dt_index[i - 1]
                curr_dt = dt_index[i]
                if rebalance_freq == "monthly":
                    if (curr_dt.year, curr_dt.month) != (prev_dt.year, prev_dt.month):
                        indices.add(i)
                elif rebalance_freq == "quarterly":
                    prev_q = (prev_dt.month - 1) // 3
                    curr_q = (curr_dt.month - 1) // 3
                    if (curr_dt.year, curr_q) != (prev_dt.year, prev_q):
                        indices.add(i)
            return indices

    step = 21 if rebalance_freq == "monthly" else 63
    return set(range(start_idx + step, n_dates, step))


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
    rebalance_freq: str = "none",
    vol_lookback: int = 20,
    stop_loss: float | None = -0.05,
    take_profit: float | None = 0.10,
    trailing_stop: float | None = 0.20,
    buy_threshold: float = 0.5,
    sell_threshold: float = 0.4,
    periods_per_year: int = 252,
    risk_free_rate: float = 0.0,
) -> dict[str, Any]:
    """Run a multi-stock portfolio backtest with realistic transaction costs.

    Each stock is simulated strictly on its own observed trading dates so missing
    dates never trigger synthetic trade executions; resulting per-stock equity
    curves are then aligned onto the union calendar by carrying equity flat across
    non-trading days. For ``weight_mode="inverse_vol"``, volatilities are
    estimated strictly from a pre-backtest warm-up window (``vol_lookback``)
    before trade execution begins, eliminating look-ahead bias.

    Args:
        stock_series: Mapping of stock identifier to DataFrame with `close` (or `price`),
            `probability` (or `signal`), and optional `date` column (or date index).
        weight_mode: Portfolio allocation scheme, either `"equal"` or `"inverse_vol"`.
        commission_rate: Brokerage commission rate applied on buys and sells.
        tax_rate: KRX sell transaction tax rate applied on sells.
        slippage_rate: Adverse execution slippage rate per side.
        initial_capital: Total starting portfolio capital in KRW.
        rebalance_freq: Periodic rebalancing cadence: `"none"`, `"monthly"`, or
            `"quarterly"`. Defaults to `"none"` (no rebalancing).
        vol_lookback: Pre-backtest warm-up window length for inverse-volatility estimation.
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
        `warmup_periods`, `rebalance_freq`, `rebalance_count`, `total_turnover`,
        `rebalance_costs`, and top-level summary metrics (`total_return_pct`,
        `sharpe_ratio`, `max_drawdown_pct`, `win_rate_pct`,
        `benchmark_total_return_pct`).
    """
    if not isinstance(stock_series, dict) or len(stock_series) == 0:
        raise ValueError("stock_series must be a non-empty dictionary of stock DataFrames.")
    if weight_mode not in ("equal", "inverse_vol"):
        raise ValueError(
            f"Unsupported weight_mode: {weight_mode!r}. Expected 'equal' or 'inverse_vol'."
        )
    if rebalance_freq not in ("none", "monthly", "quarterly"):
        raise ValueError(
            f"Unsupported rebalance_freq: {rebalance_freq!r}. "
            "Expected 'none', 'monthly', or 'quarterly'."
        )
    if initial_capital <= 0.0:
        raise ValueError("initial_capital must be positive.")
    if vol_lookback < 2:
        raise ValueError("vol_lookback must be at least 2.")

    normalized = {
        str(ticker): _normalize_single_stock_df(str(ticker), df)
        for ticker, df in stock_series.items()
    }

    aligned_dates, prices_df = _build_union_calendar_and_prices(normalized)
    n_stocks = len(normalized)
    n_dates = len(aligned_dates)

    warmup_periods = _resolve_warmup_periods(n_dates, n_stocks, weight_mode, vol_lookback)
    trade_start_date = aligned_dates[warmup_periods] if warmup_periods > 0 else None

    weights = _compute_weights(normalized, aligned_dates, weight_mode, warmup_periods)
    correlation_matrix = _compute_correlation_matrix(prices_df)

    equal_bench_capital = initial_capital / n_stocks

    portfolio_equity = np.zeros(n_dates, dtype=float)
    benchmark_equity = np.zeros(n_dates, dtype=float)
    per_stock_contribution: dict[str, dict[str, float | int]] = {}
    all_trades: list[dict[str, Any]] = []
    aligned_sleeves: dict[str, np.ndarray] = {}
    aligned_invested_ratios: dict[str, np.ndarray] = {}
    total_tx_costs = 0.0
    rebalance_count = 0
    total_turnover = 0.0
    rebalance_costs = 0.0

    for ticker, weight in weights.items():
        allocated_capital = initial_capital * weight
        obs_full = normalized[ticker]

        # Equal-weight Buy & Hold benchmark on observed dates, carried flat on missing dates
        obs_bench_series = equal_bench_capital * (obs_full["close"] / float(obs_full["close"].iloc[0]))
        aligned_bench = (
            obs_bench_series.reindex(aligned_dates).ffill().fillna(equal_bench_capital).to_numpy(dtype=float)
        )
        benchmark_equity += aligned_bench

        # Execute trades strictly on this stock's own observed trading dates after warm-up
        obs_trade = (
            obs_full.loc[obs_full.index >= trade_start_date]
            if trade_start_date is not None
            else obs_full
        )

        if obs_trade.empty:
            aligned_sleeve = np.full(n_dates, allocated_capital, dtype=float)
            aligned_inv_ratio = np.zeros(n_dates, dtype=float)
            stock_trades: list[dict[str, Any]] = []
            stock_metrics = compute_performance_metrics(
                equity_curve=aligned_sleeve,
                benchmark_prices=aligned_bench,
                trades=[],
                initial_capital=allocated_capital,
                periods_per_year=periods_per_year,
                risk_free_rate=risk_free_rate,
                total_transaction_costs=0.0,
            )
            stock_tx_cost = 0.0
        else:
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

            stock_result = run_realistic_backtest(
                prices=obs_trade["close"].to_numpy(dtype=float),
                probabilities=obs_trade["probability"].to_numpy(dtype=float),
                dates=obs_trade.index.tolist(),
                config=stock_config,
            )

            obs_pv = stock_result.equity_curve["portfolio_value"].to_numpy(dtype=float)
            obs_sleeve_series = pd.Series(obs_pv, index=obs_trade.index)
            aligned_sleeve = (
                obs_sleeve_series.reindex(aligned_dates)
                .ffill()
                .fillna(allocated_capital)
                .to_numpy(dtype=float)
            )

            obs_pos_val = (
                stock_result.equity_curve["holdings"].to_numpy(dtype=float)
                * stock_result.equity_curve["price"].to_numpy(dtype=float)
            )
            obs_inv_ratio = np.where(
                obs_pv > 0.0,
                np.clip(obs_pos_val / np.where(obs_pv > 0.0, obs_pv, 1.0), 0.0, 1.0),
                0.0,
            )
            aligned_inv_ratio = (
                pd.Series(obs_inv_ratio, index=obs_trade.index)
                .reindex(aligned_dates)
                .ffill()
                .fillna(0.0)
                .to_numpy(dtype=float)
            )

            stock_trades = stock_result.trades
            stock_metrics = stock_result.metrics
            stock_tx_cost = float(stock_result.metrics["total_transaction_costs"])

        aligned_sleeves[ticker] = aligned_sleeve
        aligned_invested_ratios[ticker] = aligned_inv_ratio
        portfolio_equity += aligned_sleeve
        final_sleeve_value = float(aligned_sleeve[-1])
        pnl = final_sleeve_value - allocated_capital
        contribution_pct = (pnl / initial_capital) * 100.0
        total_tx_costs += stock_tx_cost

        per_stock_contribution[ticker] = {
            "weight": float(weight),
            "allocated_capital": float(allocated_capital),
            "final_value": final_sleeve_value,
            "pnl": float(pnl),
            "contribution_pct": float(contribution_pct),
            "stock_return_pct": float(stock_metrics["total_return_pct"]),
            "benchmark_return_pct": float(stock_metrics["benchmark_total_return_pct"]),
            "sharpe_ratio": float(stock_metrics["sharpe_ratio"]),
            "max_drawdown_pct": float(stock_metrics["max_drawdown_pct"]),
            "total_trades": int(stock_metrics["total_trades"]),
            "win_rate_pct": float(stock_metrics["win_rate_pct"]),
            "total_transaction_costs": stock_tx_cost,
        }

        for trade in stock_trades:
            tagged_trade = dict(trade)
            tagged_trade["ticker"] = ticker
            all_trades.append(tagged_trade)

    rebalance_indices = _find_rebalance_indices(aligned_dates, warmup_periods, rebalance_freq)
    if rebalance_indices:
        tickers = list(weights.keys())
        # Preserve day-0 execution costs (commissions/slippage already deducted on aligned_sleeves[0])
        sleeve_vals = {ticker: float(aligned_sleeves[ticker][0]) for ticker in tickers}
        cumulative_pnl = {
            ticker: float(aligned_sleeves[ticker][0]) - initial_capital * weights[ticker]
            for ticker in tickers
        }
        stock_rebal_costs = {ticker: 0.0 for ticker in tickers}
        sleeve_scale_history = {ticker: np.ones(n_dates, dtype=float) for ticker in tickers}

        rebalanced_equity = np.zeros(n_dates, dtype=float)
        rebalanced_equity[0] = float(sum(sleeve_vals.values()))

        sell_cost_rate = commission_rate + tax_rate + slippage_rate
        buy_cost_rate = commission_rate + slippage_rate

        for t in range(1, n_dates):
            for ticker in tickers:
                prev_val = sleeve_vals[ticker]
                base_prev = float(aligned_sleeves[ticker][t - 1])
                base_curr = float(aligned_sleeves[ticker][t])
                factor = (base_curr / base_prev) if base_prev > 0.0 else 1.0
                new_val = prev_val * factor
                cumulative_pnl[ticker] += new_val - prev_val
                sleeve_vals[ticker] = new_val

            if t in rebalance_indices:
                total_val = float(sum(sleeve_vals.values()))
                if total_val > 0.0:
                    target_w = (
                        weights
                        if weight_mode == "equal"
                        else _compute_inverse_vol_weights_as_of(
                            normalized, aligned_dates[t], vol_lookback
                        )
                    )
                    curr_w = {ticker: sleeve_vals[ticker] / total_val for ticker in tickers}
                    rebal_turnover = 0.5 * sum(
                        abs(target_w[ticker] - curr_w[ticker]) for ticker in tickers
                    )

                    # Charge trading costs strictly on actual security buy/sell volume;
                    # cash-to-cash reallocation incurs zero brokerage/tax/slippage.
                    rebal_cost_total = 0.0
                    per_ticker_cost: dict[str, float] = {}
                    for ticker in tickers:
                        target_val = total_val * target_w[ticker]
                        delta = target_val - sleeve_vals[ticker]
                        inv_ratio = float(aligned_invested_ratios[ticker][t])
                        if delta < 0.0:
                            cost = (-delta) * inv_ratio * sell_cost_rate
                        elif delta > 0.0:
                            cost = delta * inv_ratio * buy_cost_rate
                        else:
                            cost = 0.0
                        per_ticker_cost[ticker] = cost
                        rebal_cost_total += cost

                    net_total = max(0.0, total_val - rebal_cost_total)
                    for ticker in tickers:
                        sleeve_vals[ticker] = net_total * target_w[ticker]
                        cumulative_pnl[ticker] -= per_ticker_cost[ticker]
                        stock_rebal_costs[ticker] += per_ticker_cost[ticker]

                    total_turnover += rebal_turnover
                    rebalance_costs += rebal_cost_total
                    rebalance_count += 1

            for ticker in tickers:
                base_curr = float(aligned_sleeves[ticker][t])
                sleeve_scale_history[ticker][t] = (
                    sleeve_vals[ticker] / base_curr if base_curr > 0.0 else 1.0
                )

            rebalanced_equity[t] = float(sum(sleeve_vals.values()))

        # Reconcile trade records with active rebalanced sleeve capital multiplier
        date_to_idx = {d: idx for idx, d in enumerate(aligned_dates.tolist())}
        scaled_trade_tx_by_ticker = {ticker: 0.0 for ticker in tickers}
        reconciled_trades: list[dict[str, Any]] = []
        for trade in all_trades:
            ticker = str(trade["ticker"])
            entry_idx = date_to_idx.get(trade["buy_date"], 0)
            mult = float(sleeve_scale_history[ticker][entry_idx])
            scaled = dict(trade)
            for field in (
                "shares",
                "cost",
                "revenue",
                "buy_fee",
                "sell_fee",
                "sell_tax",
                "slippage_cost",
                "total_transaction_costs",
                "profit",
            ):
                scaled[field] = float(scaled[field]) * mult
            scaled_trade_tx_by_ticker[ticker] += float(scaled["total_transaction_costs"])
            reconciled_trades.append(scaled)

        all_trades = reconciled_trades
        portfolio_equity = rebalanced_equity
        total_tx_costs = float(sum(scaled_trade_tx_by_ticker.values()) + rebalance_costs)
        for ticker in tickers:
            per_stock_contribution[ticker]["final_value"] = float(sleeve_vals[ticker])
            per_stock_contribution[ticker]["pnl"] = float(cumulative_pnl[ticker])
            per_stock_contribution[ticker]["contribution_pct"] = float(
                (cumulative_pnl[ticker] / initial_capital) * 100.0
            )
            per_stock_contribution[ticker]["total_transaction_costs"] = float(
                scaled_trade_tx_by_ticker[ticker] + stock_rebal_costs[ticker]
            )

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
        "rebalance_freq": rebalance_freq,
        "rebalance_count": rebalance_count,
        "total_turnover": float(total_turnover),
        "rebalance_costs": float(rebalance_costs),
        "warmup_periods": warmup_periods,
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
