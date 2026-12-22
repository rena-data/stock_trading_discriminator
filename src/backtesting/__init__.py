"""Backtesting and quantitative evaluation utilities."""

from src.backtesting.simulator_ui import (
    build_demo_price_and_signals,
    build_equity_and_drawdown_df,
)
from src.evaluation import (
    BacktestConfig,
    BacktestResult,
    TradeRecord,
    WalkForwardSplit,
    compute_performance_metrics,
    generate_walk_forward_splits,
    run_realistic_backtest,
)

__all__ = [
    "BacktestConfig",
    "BacktestResult",
    "TradeRecord",
    "WalkForwardSplit",
    "build_demo_price_and_signals",
    "build_equity_and_drawdown_df",
    "compute_performance_metrics",
    "generate_walk_forward_splits",
    "run_realistic_backtest",
]
