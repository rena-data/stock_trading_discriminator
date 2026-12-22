"""Walk-forward validation, realistic backtesting, and benchmark performance metrics.

Pure NumPy/Pandas evaluation utilities designed to address common quantitative
backtesting pitfalls:
1. Strict chronological walk-forward splits with optional purge/embargo gaps
   to prevent look-ahead leakage.
2. Realistic execution simulation including brokerage commissions, KRX sell tax,
   adverse slippage, and stop-loss / take-profit / trailing-stop risk controls.
3. Risk-adjusted performance metrics (CAGR, Sharpe Ratio, MDD, Profit Factor)
   evaluated side-by-side against a Buy & Hold benchmark.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Literal, Sequence

import numpy as np
import pandas as pd

_UNSET: Any = object()


@dataclass(frozen=True)
class WalkForwardSplit:
    """Single chronological train / validation / test fold."""

    fold: int
    train_indices: np.ndarray
    val_indices: np.ndarray
    test_indices: np.ndarray

    @property
    def train_start(self) -> int:
        return int(self.train_indices[0])

    @property
    def train_end(self) -> int:
        return int(self.train_indices[-1])

    @property
    def val_start(self) -> int:
        return int(self.val_indices[0])

    @property
    def val_end(self) -> int:
        return int(self.val_indices[-1])

    @property
    def test_start(self) -> int:
        return int(self.test_indices[0])

    @property
    def test_end(self) -> int:
        return int(self.test_indices[-1])


@dataclass(frozen=True)
class BacktestConfig:
    """Configuration for realistic trade execution and risk management."""

    initial_capital: float = 10_000_000.0
    commission_rate: float = 0.00015  # 0.015% brokerage commission (buy & sell)
    sell_tax_rate: float = 0.0018  # 0.18% KRX securities transaction tax (sell only)
    slippage_rate: float = 0.0005  # 0.05% adverse slippage per side
    stop_loss: float | None = -0.05  # -5% stop-loss from entry price
    take_profit: float | None = 0.10  # +10% take-profit from entry price
    trailing_stop: float | None = 0.20  # 20% drawdown from post-entry peak
    buy_threshold: float = 0.5
    sell_threshold: float = 0.4
    allow_fractional_shares: bool = False
    force_close_end: bool = True
    periods_per_year: int = 252
    risk_free_rate: float = 0.0

    def __post_init__(self) -> None:
        if self.initial_capital <= 0:
            raise ValueError("initial_capital must be positive.")
        if self.commission_rate < 0 or self.sell_tax_rate < 0 or self.slippage_rate < 0:
            raise ValueError("commission_rate, sell_tax_rate, and slippage_rate must be non-negative.")
        if self.slippage_rate >= 1.0:
            raise ValueError("slippage_rate must be less than 1.0.")
        if self.stop_loss is not None and self.stop_loss >= 0:
            raise ValueError("stop_loss must be negative (e.g. -0.05) or None.")
        if self.take_profit is not None and self.take_profit <= 0:
            raise ValueError("take_profit must be positive (e.g. 0.10) or None.")
        if self.trailing_stop is not None and not (0.0 < self.trailing_stop < 1.0):
            raise ValueError("trailing_stop must be in (0, 1) or None.")
        if self.periods_per_year <= 0:
            raise ValueError("periods_per_year must be positive.")


@dataclass(frozen=True)
class TradeRecord:
    """Detailed closed-trade record with execution and cost breakdown."""

    buy_date: Any
    sell_date: Any
    buy_price: float
    sell_price: float
    execution_buy_price: float
    execution_sell_price: float
    shares: float
    cost: float
    revenue: float
    buy_fee: float
    sell_fee: float
    sell_tax: float
    slippage_cost: float
    total_transaction_costs: float
    profit: float
    profit_rate: float
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BacktestResult:
    """Output container for realistic backtest runs."""

    equity_curve: pd.DataFrame
    trades: list[dict[str, Any]]
    metrics: dict[str, float | int]
    config: BacktestConfig


def generate_walk_forward_splits(
    n_samples: int,
    train_size: int,
    val_size: int,
    test_size: int,
    step_size: int | None = None,
    mode: Literal["expanding", "rolling"] = "expanding",
    purge_gap: int = 0,
) -> list[WalkForwardSplit]:
    """Generate chronological walk-forward train/val/test index splits.

    Guarantees strict temporal ordering (`train < val < test`) with zero
    look-ahead leakage and an optional `purge_gap` (embargo) between adjacent
    partitions to prevent label-horizon overlap.

    Args:
        n_samples: Total number of ordered time-series observations.
        train_size: Initial (expanding) or fixed (rolling) training window length.
        val_size: Validation window length.
        test_size: Out-of-sample test window length.
        step_size: Number of steps to advance each fold (defaults to `test_size`).
        mode: `"expanding"` (anchored at index 0) or `"rolling"` (fixed window).
        purge_gap: Number of observations dropped between train/val and val/test.

    Returns:
        List of `WalkForwardSplit` objects in chronological fold order.
    """
    if n_samples <= 0:
        raise ValueError("n_samples must be positive.")
    if train_size <= 0 or val_size <= 0 or test_size <= 0:
        raise ValueError("train_size, val_size, and test_size must all be positive.")
    if purge_gap < 0:
        raise ValueError("purge_gap must be non-negative.")
    if mode not in ("expanding", "rolling"):
        raise ValueError(f"Unsupported mode: {mode!r}. Expected 'expanding' or 'rolling'.")

    effective_step = test_size if step_size is None else step_size
    if effective_step <= 0:
        raise ValueError("step_size must be positive.")

    min_required = train_size + val_size + test_size + 2 * purge_gap
    if n_samples < min_required:
        raise ValueError(
            f"n_samples ({n_samples}) is smaller than the minimum required "
            f"for one fold ({min_required})."
        )

    splits: list[WalkForwardSplit] = []
    offset = 0
    fold = 0

    while True:
        if mode == "expanding":
            train_start = 0
            train_end = train_size + offset
        else:
            train_start = offset
            train_end = offset + train_size

        val_start = train_end + purge_gap
        val_end = val_start + val_size
        test_start = val_end + purge_gap
        test_end = test_start + test_size

        if test_end > n_samples:
            break

        splits.append(
            WalkForwardSplit(
                fold=fold,
                train_indices=np.arange(train_start, train_end, dtype=int),
                val_indices=np.arange(val_start, val_end, dtype=int),
                test_indices=np.arange(test_start, test_end, dtype=int),
            )
        )
        fold += 1
        offset += effective_step

    return splits


def _compute_series_stats(
    values: np.ndarray,
    initial_value: float,
    periods_per_year: int,
    risk_free_rate: float,
) -> tuple[float, float, float, float]:
    """Compute (total_return_pct, cagr_pct, sharpe_ratio, max_drawdown_pct)."""
    final_value = float(values[-1])
    total_return_pct = (final_value / initial_value - 1.0) * 100.0

    n_periods = len(values) - 1
    if n_periods <= 0:
        cagr_pct = 0.0
    elif final_value <= 0.0:
        cagr_pct = -100.0
    else:
        cagr_pct = ((final_value / initial_value) ** (periods_per_year / n_periods) - 1.0) * 100.0

    if len(values) >= 2:
        prev = values[:-1]
        curr = values[1:]
        valid = prev > 0
        returns = np.where(valid, (curr - prev) / np.where(valid, prev, 1.0), 0.0)
        rf_per_period = risk_free_rate / periods_per_year
        excess = returns - rf_per_period
        std = float(np.std(excess, ddof=1)) if len(excess) > 1 else 0.0
        sharpe_ratio = float(np.sqrt(periods_per_year) * (np.mean(excess) / std)) if std > 0.0 else 0.0
    else:
        sharpe_ratio = 0.0

    running_max = np.maximum.accumulate(values)
    drawdowns = np.where(running_max > 0, (values - running_max) / running_max * 100.0, 0.0)
    max_drawdown_pct = float(np.min(drawdowns))

    return total_return_pct, cagr_pct, sharpe_ratio, max_drawdown_pct


def sanitize_optional_float(value: Any) -> float | None:
    """Convert a scalar value to a finite Python float, or None if missing/non-finite."""
    if value is None or pd.isna(value):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return numeric if math.isfinite(numeric) else None


def safe_finite_mean(values: pd.Series | Sequence[Any]) -> float | None:
    """Compute the mean of finite numeric values, returning None when none exist."""
    series = pd.to_numeric(pd.Series(values), errors="coerce").dropna()
    finite = series[np.isfinite(series)]
    if finite.empty:
        return None
    return sanitize_optional_float(finite.mean())


def compute_performance_metrics(
    equity_curve: Sequence[float] | np.ndarray | pd.Series,
    benchmark_prices: Sequence[float] | np.ndarray | pd.Series | None = None,
    trades: Sequence[dict[str, Any]] | None = None,
    initial_capital: float | None = None,
    periods_per_year: int = 252,
    risk_free_rate: float = 0.0,
    total_transaction_costs: float | None = None,
) -> dict[str, float | int]:
    """Compute risk-adjusted strategy metrics and Buy & Hold benchmark comparisons.

    Args:
        equity_curve: Ordered portfolio value series.
        benchmark_prices: Optional asset close-price series for Buy & Hold comparison.
        trades: Optional list of closed trade dicts containing `'profit'`.
        initial_capital: Starting capital (defaults to first equity value).
        periods_per_year: Trading periods per year for annualization (default 252).
        risk_free_rate: Annualized risk-free rate (default 0.0).

    Returns:
        Dictionary of performance and benchmark comparison metrics.
    """
    equity = np.asarray(equity_curve, dtype=float)
    if equity.ndim != 1 or len(equity) == 0:
        raise ValueError("equity_curve must be a non-empty 1D sequence.")
    if periods_per_year <= 0:
        raise ValueError("periods_per_year must be positive.")

    start_cap = float(equity[0] if initial_capital is None else initial_capital)
    if start_cap <= 0:
        raise ValueError("initial_capital must be positive.")

    total_return_pct, cagr_pct, sharpe_ratio, max_drawdown_pct = _compute_series_stats(
        values=equity,
        initial_value=start_cap,
        periods_per_year=periods_per_year,
        risk_free_rate=risk_free_rate,
    )

    trade_list = list(trades) if trades is not None else []
    total_trades = len(trade_list)

    if total_trades > 0:
        profits = np.array([float(t["profit"]) for t in trade_list], dtype=float)
        wins = profits[profits > 0]
        losses = profits[profits < 0]

        win_rate_pct = float(len(wins) / total_trades * 100.0)
        avg_trade_profit = float(np.mean(profits))
        avg_win = float(np.mean(wins)) if len(wins) > 0 else 0.0
        avg_loss = float(np.mean(losses)) if len(losses) > 0 else 0.0

        gross_profit = float(np.sum(wins)) if len(wins) > 0 else 0.0
        gross_loss = float(np.abs(np.sum(losses))) if len(losses) > 0 else 0.0
        if gross_loss > 0.0:
            profit_factor = gross_profit / gross_loss
        elif gross_profit > 0.0:
            profit_factor = float("inf")
        else:
            profit_factor = 0.0

        resolved_tx_costs = float(
            sum(float(t.get("total_transaction_costs", 0.0)) for t in trade_list)
        )
    else:
        win_rate_pct = 0.0
        avg_trade_profit = 0.0
        avg_win = 0.0
        avg_loss = 0.0
        profit_factor = 0.0
        resolved_tx_costs = 0.0

    if total_transaction_costs is not None:
        resolved_tx_costs = float(total_transaction_costs)

    metrics: dict[str, float | int] = {
        "initial_capital": start_cap,
        "final_value": float(equity[-1]),
        "total_return_pct": total_return_pct,
        "cagr_pct": cagr_pct,
        "sharpe_ratio": sharpe_ratio,
        "max_drawdown_pct": max_drawdown_pct,
        "total_trades": total_trades,
        "win_rate_pct": win_rate_pct,
        "profit_factor": profit_factor,
        "avg_trade_profit": avg_trade_profit,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "total_transaction_costs": resolved_tx_costs,
    }

    if benchmark_prices is not None:
        bench = np.asarray(benchmark_prices, dtype=float)
        if bench.ndim != 1 or len(bench) == 0:
            raise ValueError("benchmark_prices must be a non-empty 1D sequence.")
        if np.any(bench <= 0):
            raise ValueError("benchmark_prices must contain strictly positive values.")

        bench_return_pct, bench_cagr_pct, bench_sharpe, bench_mdd_pct = _compute_series_stats(
            values=bench,
            initial_value=float(bench[0]),
            periods_per_year=periods_per_year,
            risk_free_rate=risk_free_rate,
        )
        metrics.update(
            {
                "benchmark_total_return_pct": bench_return_pct,
                "benchmark_cagr_pct": bench_cagr_pct,
                "benchmark_sharpe_ratio": bench_sharpe,
                "benchmark_max_drawdown_pct": bench_mdd_pct,
                "excess_return_pct": total_return_pct - bench_return_pct,
                "mdd_delta_pct": max_drawdown_pct - bench_mdd_pct,
            }
        )

    return metrics


def _resolve_config(
    config: BacktestConfig | None,
    *,
    initial_capital: float | None,
    commission_rate: float | None,
    sell_tax_rate: float | None,
    slippage_rate: float | None,
    stop_loss: Any,
    take_profit: Any,
    trailing_stop: Any,
    buy_threshold: float | None,
    sell_threshold: float | None,
    allow_fractional_shares: bool | None,
    force_close_end: bool | None,
) -> BacktestConfig:
    base = config if config is not None else BacktestConfig()
    return BacktestConfig(
        initial_capital=base.initial_capital if initial_capital is None else initial_capital,
        commission_rate=base.commission_rate if commission_rate is None else commission_rate,
        sell_tax_rate=base.sell_tax_rate if sell_tax_rate is None else sell_tax_rate,
        slippage_rate=base.slippage_rate if slippage_rate is None else slippage_rate,
        stop_loss=base.stop_loss if stop_loss is _UNSET else stop_loss,
        take_profit=base.take_profit if take_profit is _UNSET else take_profit,
        trailing_stop=base.trailing_stop if trailing_stop is _UNSET else trailing_stop,
        buy_threshold=base.buy_threshold if buy_threshold is None else buy_threshold,
        sell_threshold=base.sell_threshold if sell_threshold is None else sell_threshold,
        allow_fractional_shares=(
            base.allow_fractional_shares
            if allow_fractional_shares is None
            else allow_fractional_shares
        ),
        force_close_end=base.force_close_end if force_close_end is None else force_close_end,
        periods_per_year=base.periods_per_year,
        risk_free_rate=base.risk_free_rate,
    )


def run_realistic_backtest(
    prices: pd.DataFrame | pd.Series | Sequence[float] | np.ndarray,
    probabilities: Sequence[float] | np.ndarray | pd.Series,
    dates: Sequence[Any] | None = None,
    config: BacktestConfig | None = None,
    *,
    price_column: str = "close",
    date_column: str = "date",
    initial_capital: float | None = None,
    commission_rate: float | None = None,
    sell_tax_rate: float | None = None,
    slippage_rate: float | None = None,
    stop_loss: float | None = _UNSET,
    take_profit: float | None = _UNSET,
    trailing_stop: float | None = _UNSET,
    buy_threshold: float | None = None,
    sell_threshold: float | None = None,
    allow_fractional_shares: bool | None = None,
    force_close_end: bool | None = None,
) -> BacktestResult:
    """Run a long-only backtest with realistic fees, taxes, slippage, and risk controls.

    Args:
        prices: Price DataFrame (containing `price_column`) or 1D close-price sequence.
        probabilities: Model buy-probability sequence aligned with `prices`.
        dates: Optional date sequence (inferred from DataFrame `date_column` or index if omitted).
        config: Optional `BacktestConfig`. Individual keyword arguments override fields on `config`.
        price_column: Column name to read prices from when `prices` is a DataFrame.
        date_column: Column name to read dates from when `prices` is a DataFrame.

    Returns:
        `BacktestResult` containing `equity_curve`, `trades`, `metrics`, and `config`.
    """
    cfg = _resolve_config(
        config,
        initial_capital=initial_capital,
        commission_rate=commission_rate,
        sell_tax_rate=sell_tax_rate,
        slippage_rate=slippage_rate,
        stop_loss=stop_loss,
        take_profit=take_profit,
        trailing_stop=trailing_stop,
        buy_threshold=buy_threshold,
        sell_threshold=sell_threshold,
        allow_fractional_shares=allow_fractional_shares,
        force_close_end=force_close_end,
    )

    if isinstance(prices, pd.DataFrame):
        if price_column not in prices.columns:
            raise ValueError(f"Column {price_column!r} not found in prices DataFrame.")
        price_arr = prices[price_column].to_numpy(dtype=float)
        if dates is None:
            if date_column in prices.columns:
                date_seq = prices[date_column].tolist()
            else:
                date_seq = list(prices.index)
        else:
            date_seq = list(dates)
    else:
        price_arr = np.asarray(prices, dtype=float)
        if dates is None:
            date_seq = list(range(len(price_arr)))
        else:
            date_seq = list(dates)

    prob_arr = np.asarray(probabilities, dtype=float)

    if price_arr.ndim != 1 or len(price_arr) == 0:
        raise ValueError("prices must be a non-empty 1D sequence.")
    if len(price_arr) != len(prob_arr):
        raise ValueError(
            f"Length mismatch: prices ({len(price_arr)}) != probabilities ({len(prob_arr)})."
        )
    if len(date_seq) != len(price_arr):
        raise ValueError(
            f"Length mismatch: dates ({len(date_seq)}) != prices ({len(price_arr)})."
        )
    if np.any(price_arr <= 0) or np.any(~np.isfinite(price_arr)):
        raise ValueError("prices must contain strictly positive finite values.")

    cash = float(cfg.initial_capital)
    holdings = 0.0
    position: dict[str, Any] | None = None
    highest_price = 0.0
    accumulated_tx_costs = 0.0

    trades: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []

    def _close_position(sell_date: Any, market_price: float, reason: str) -> None:
        nonlocal cash, holdings, position, highest_price, accumulated_tx_costs
        assert position is not None

        exec_sell_price = market_price * (1.0 - cfg.slippage_rate)
        gross_proceeds = holdings * exec_sell_price
        sell_fee = gross_proceeds * cfg.commission_rate
        sell_tax = gross_proceeds * cfg.sell_tax_rate
        net_revenue = gross_proceeds - sell_fee - sell_tax
        sell_slippage = holdings * (market_price - exec_sell_price)

        cash += net_revenue
        accumulated_tx_costs += sell_fee + sell_tax + sell_slippage
        profit = net_revenue - position["cost"]
        profit_rate = (profit / position["cost"]) * 100.0
        slippage_cost = position["buy_slippage"] + sell_slippage
        total_tx_costs = position["buy_fee"] + sell_fee + sell_tax + slippage_cost

        record = TradeRecord(
            buy_date=position["buy_date"],
            sell_date=sell_date,
            buy_price=position["buy_price"],
            sell_price=market_price,
            execution_buy_price=position["exec_buy_price"],
            execution_sell_price=exec_sell_price,
            shares=holdings,
            cost=position["cost"],
            revenue=net_revenue,
            buy_fee=position["buy_fee"],
            sell_fee=sell_fee,
            sell_tax=sell_tax,
            slippage_cost=slippage_cost,
            total_transaction_costs=total_tx_costs,
            profit=profit,
            profit_rate=profit_rate,
            reason=reason,
        )
        trades.append(record.to_dict())

        holdings = 0.0
        position = None
        highest_price = 0.0

    for current_date, current_price, prob in zip(date_seq, price_arr, prob_arr):
        market_price = float(current_price)
        probability = float(prob)
        signal = 1 if probability >= cfg.buy_threshold else 0

        if position is not None:
            if market_price > highest_price:
                highest_price = market_price

            price_return = (market_price - position["buy_price"]) / position["buy_price"]
            sell_reason: str | None = None

            if cfg.stop_loss is not None and price_return <= cfg.stop_loss:
                sell_reason = "stop_loss"
            elif cfg.take_profit is not None and price_return >= cfg.take_profit:
                sell_reason = "take_profit"
            elif (
                cfg.trailing_stop is not None
                and highest_price > 0.0
                and market_price <= highest_price * (1.0 - cfg.trailing_stop)
            ):
                sell_reason = "trailing_stop"
            elif probability < cfg.sell_threshold:
                sell_reason = "signal"

            if sell_reason is not None:
                _close_position(current_date, market_price, sell_reason)

        elif probability >= cfg.buy_threshold:
            exec_buy_price = market_price * (1.0 + cfg.slippage_rate)
            unit_cost = exec_buy_price * (1.0 + cfg.commission_rate)
            if cfg.allow_fractional_shares:
                shares_to_buy = cash / unit_cost
            else:
                shares_to_buy = float(int(cash // unit_cost))

            if shares_to_buy > 0.0:
                gross_cost = shares_to_buy * exec_buy_price
                buy_fee = gross_cost * cfg.commission_rate
                total_cost = gross_cost + buy_fee
                buy_slippage = shares_to_buy * (exec_buy_price - market_price)

                cash -= total_cost
                accumulated_tx_costs += buy_fee + buy_slippage
                holdings = shares_to_buy
                position = {
                    "buy_date": current_date,
                    "buy_price": market_price,
                    "exec_buy_price": exec_buy_price,
                    "shares": shares_to_buy,
                    "cost": total_cost,
                    "buy_fee": buy_fee,
                    "buy_slippage": buy_slippage,
                }
                highest_price = market_price

        portfolio_value = cash + holdings * market_price
        rows.append(
            {
                "date": current_date,
                "price": market_price,
                "signal": signal,
                "probability": probability,
                "cash": cash,
                "holdings": holdings,
                "portfolio_value": portfolio_value,
            }
        )

    if cfg.force_close_end and position is not None:
        _close_position(date_seq[-1], float(price_arr[-1]), "force_close")
        rows[-1]["cash"] = cash
        rows[-1]["holdings"] = holdings
        rows[-1]["portfolio_value"] = cash

    equity_df = pd.DataFrame(rows)
    equity_df["daily_return"] = equity_df["portfolio_value"].pct_change().fillna(0.0)
    equity_df["benchmark_value"] = (
        cfg.initial_capital * (equity_df["price"] / float(price_arr[0]))
    )

    metrics = compute_performance_metrics(
        equity_curve=equity_df["portfolio_value"].to_numpy(dtype=float),
        benchmark_prices=price_arr,
        trades=trades,
        initial_capital=cfg.initial_capital,
        periods_per_year=cfg.periods_per_year,
        risk_free_rate=cfg.risk_free_rate,
        total_transaction_costs=accumulated_tx_costs,
    )

    return BacktestResult(
        equity_curve=equity_df,
        trades=trades,
        metrics=metrics,
        config=cfg,
    )
