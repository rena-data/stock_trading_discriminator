"""Parameter grid search for stop-loss and take-profit risk controls.

Evaluates combinations of stop-loss and take-profit thresholds using
`src.evaluation.run_realistic_backtest` with realistic transaction costs
(brokerage commission, KRX sell tax, adverse slippage). Supports optional
chronological train/test splitting so parameter selection is performed strictly
in-sample and verified out-of-sample without look-ahead bias.
"""

from __future__ import annotations

from typing import Any, Literal, Sequence

import numpy as np
import pandas as pd

from src.evaluation import BacktestConfig, run_realistic_backtest

_UNSET: Any = object()


def _normalize_grid_df(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize input DataFrame into (date, close, probability)."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("df must be a non-empty DataFrame.")

    price_col = "close" if "close" in df.columns else ("price" if "price" in df.columns else None)
    if price_col is None:
        raise ValueError("df must contain a 'close' or 'price' column.")

    prob_col = (
        "probability"
        if "probability" in df.columns
        else ("signal" if "signal" in df.columns else None)
    )
    if prob_col is None:
        raise ValueError("df must contain a 'probability' or 'signal' column.")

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
    if len(cleaned) < 2:
        raise ValueError("df must contain at least 2 valid positive price rows.")

    cleaned["probability"] = cleaned["probability"].clip(0.0, 1.0)

    has_explicit_dates = "date" in df.columns or pd.api.types.is_datetime64_any_dtype(
        cleaned["date"]
    )
    if has_explicit_dates:
        if pd.api.types.is_numeric_dtype(cleaned["date"]) or pd.api.types.is_datetime64_any_dtype(
            cleaned["date"]
        ):
            cleaned = cleaned.sort_values("date", kind="mergesort")
        else:
            parsed_dates = pd.to_datetime(cleaned["date"], errors="coerce")
            if not parsed_dates.isna().any():
                order = np.argsort(parsed_dates.to_numpy(), kind="mergesort")
                cleaned = cleaned.iloc[order]
            else:
                cleaned = cleaned.sort_values("date", kind="mergesort")

    return cleaned.reset_index(drop=True)


def _validate_thresholds(
    stop_losses: Sequence[float],
    take_profits: Sequence[float],
) -> tuple[list[float], list[float]]:
    """Validate stop-loss (< 0) and take-profit (> 0) threshold grids."""
    sl_list = [float(x) for x in stop_losses]
    tp_list = [float(x) for x in take_profits]

    if not sl_list:
        raise ValueError("stop_losses must be a non-empty sequence.")
    if not tp_list:
        raise ValueError("take_profits must be a non-empty sequence.")

    for sl in sl_list:
        if not np.isfinite(sl) or sl >= 0.0:
            raise ValueError(f"All stop_losses must be finite negative floats; got {sl!r}.")
    for tp in tp_list:
        if not np.isfinite(tp) or tp <= 0.0:
            raise ValueError(f"All take_profits must be finite positive floats; got {tp!r}.")

    return sl_list, tp_list


def run_stop_take_grid_search(
    df: pd.DataFrame,
    stop_losses: Sequence[float],
    take_profits: Sequence[float],
    *,
    base_config: BacktestConfig | None = None,
    initial_capital: float | None = None,
    commission_rate: float | None = None,
    sell_tax_rate: float | None = None,
    slippage_rate: float | None = None,
    trailing_stop: float | None = _UNSET,
    buy_threshold: float | None = None,
    sell_threshold: float | None = None,
    train_ratio: float | None = None,
    objective: Literal["sharpe_ratio", "total_return_pct"] = "sharpe_ratio",
) -> dict[str, Any]:
    """Run a 2D grid search over stop-loss and take-profit combinations.

    Args:
        df: Price and probability DataFrame with `close` (or `price`),
            `probability` (or `signal`), and optional `date` column.
        stop_losses: Negative stop-loss thresholds (e.g. `[-0.03, -0.05, -0.08]`).
        take_profits: Positive take-profit thresholds (e.g. `[0.06, 0.10, 0.15]`).
        base_config: Optional base `BacktestConfig`. Keyword overrides apply on top.
        initial_capital: Optional starting capital override.
        commission_rate: Optional brokerage commission override.
        sell_tax_rate: Optional KRX sell tax override.
        slippage_rate: Optional slippage rate override.
        trailing_stop: Optional trailing stop override (set `None` to disable).
        buy_threshold: Optional buy probability threshold override.
        sell_threshold: Optional sell probability threshold override.
        train_ratio: Optional chronological train fraction in `(0, 1)`. When
            provided, grid search and best-combo selection run strictly on the
            train slice, and the selected combo is evaluated out-of-sample on
            the remaining test slice to prevent look-ahead bias.
        objective: Metric used to rank combinations (`"sharpe_ratio"` or
            `"total_return_pct"`).

    Returns:
        Dictionary containing:
        - `sharpe_matrix`: DataFrame (rows=stop_losses, cols=take_profits) of Sharpe ratios
        - `return_matrix`: DataFrame (rows=stop_losses, cols=take_profits) of total returns (%)
        - `mdd_matrix`: DataFrame (rows=stop_losses, cols=take_profits) of max drawdowns (%)
        - `results_table`: Long-form DataFrame with metrics for every combination
        - `best_combo`: Dict with the best `(stop_loss, take_profit)` and its in-sample metrics
        - `objective`: Ranking objective used
        - `train_ratio`: Requested train ratio (or `None`)
        - `split_index`: Number of train rows when `train_ratio` is used (or `None`)
        - `oos_evaluation`: Out-of-sample evaluation dict when `train_ratio` is set (else `None`)
    """
    if objective not in ("sharpe_ratio", "total_return_pct"):
        raise ValueError(
            f"Unsupported objective: {objective!r}. Expected 'sharpe_ratio' or 'total_return_pct'."
        )

    cleaned_df = _normalize_grid_df(df)
    sl_list, tp_list = _validate_thresholds(stop_losses, take_profits)

    split_index: int | None = None
    if train_ratio is not None:
        if not np.isfinite(train_ratio) or not (0.0 < float(train_ratio) < 1.0):
            raise ValueError("train_ratio must be strictly between 0 and 1.")
        split_index = int(len(cleaned_df) * float(train_ratio))
        if split_index < 2 or (len(cleaned_df) - split_index) < 2:
            raise ValueError(
                f"train_ratio={train_ratio} produces an insufficient train/test split "
                f"for {len(cleaned_df)} rows (need at least 2 rows in each split)."
            )
        eval_df = cleaned_df.iloc[:split_index].reset_index(drop=True)
        test_df: pd.DataFrame | None = cleaned_df.iloc[split_index:].reset_index(drop=True)
    else:
        eval_df = cleaned_df
        test_df = None

    base = base_config if base_config is not None else BacktestConfig()

    def _build_config(sl: float, tp: float) -> BacktestConfig:
        return BacktestConfig(
            initial_capital=base.initial_capital if initial_capital is None else initial_capital,
            commission_rate=base.commission_rate if commission_rate is None else commission_rate,
            sell_tax_rate=base.sell_tax_rate if sell_tax_rate is None else sell_tax_rate,
            slippage_rate=base.slippage_rate if slippage_rate is None else slippage_rate,
            stop_loss=sl,
            take_profit=tp,
            trailing_stop=base.trailing_stop if trailing_stop is _UNSET else trailing_stop,
            buy_threshold=base.buy_threshold if buy_threshold is None else buy_threshold,
            sell_threshold=base.sell_threshold if sell_threshold is None else sell_threshold,
            allow_fractional_shares=base.allow_fractional_shares,
            force_close_end=base.force_close_end,
            periods_per_year=base.periods_per_year,
            risk_free_rate=base.risk_free_rate,
        )

    sharpe_grid = np.zeros((len(sl_list), len(tp_list)), dtype=float)
    return_grid = np.zeros((len(sl_list), len(tp_list)), dtype=float)
    mdd_grid = np.zeros((len(sl_list), len(tp_list)), dtype=float)
    records: list[dict[str, float | int]] = []

    eval_prices = eval_df["close"].to_numpy(dtype=float)
    eval_probs = eval_df["probability"].to_numpy(dtype=float)
    eval_dates = eval_df["date"].tolist()

    for i, sl in enumerate(sl_list):
        for j, tp in enumerate(tp_list):
            cfg = _build_config(sl, tp)
            res = run_realistic_backtest(
                prices=eval_prices,
                probabilities=eval_probs,
                dates=eval_dates,
                config=cfg,
            )
            m = res.metrics
            sharpe_val = float(m["sharpe_ratio"])
            ret_val = float(m["total_return_pct"])
            mdd_val = float(m["max_drawdown_pct"])

            sharpe_grid[i, j] = sharpe_val
            return_grid[i, j] = ret_val
            mdd_grid[i, j] = mdd_val

            records.append(
                {
                    "stop_loss": sl,
                    "take_profit": tp,
                    "sharpe_ratio": sharpe_val,
                    "total_return_pct": ret_val,
                    "max_drawdown_pct": mdd_val,
                    "win_rate_pct": float(m["win_rate_pct"]),
                    "total_trades": int(m["total_trades"]),
                    "total_transaction_costs": float(m["total_transaction_costs"]),
                }
            )

    def _rank_key(row: dict[str, float | int]) -> tuple[float, float, float]:
        if objective == "sharpe_ratio":
            return (
                float(row["sharpe_ratio"]),
                float(row["total_return_pct"]),
                float(row["max_drawdown_pct"]),
            )
        return (
            float(row["total_return_pct"]),
            float(row["sharpe_ratio"]),
            float(row["max_drawdown_pct"]),
        )

    best_combo = dict(max(records, key=_rank_key))

    oos_evaluation: dict[str, Any] | None = None
    if test_df is not None:
        best_cfg = _build_config(float(best_combo["stop_loss"]), float(best_combo["take_profit"]))
        oos_res = run_realistic_backtest(
            prices=test_df["close"].to_numpy(dtype=float),
            probabilities=test_df["probability"].to_numpy(dtype=float),
            dates=test_df["date"].tolist(),
            config=best_cfg,
        )
        oos_m = oos_res.metrics
        oos_evaluation = {
            "stop_loss": float(best_combo["stop_loss"]),
            "take_profit": float(best_combo["take_profit"]),
            "test_rows": len(test_df),
            "sharpe_ratio": float(oos_m["sharpe_ratio"]),
            "total_return_pct": float(oos_m["total_return_pct"]),
            "max_drawdown_pct": float(oos_m["max_drawdown_pct"]),
            "win_rate_pct": float(oos_m["win_rate_pct"]),
            "total_trades": int(oos_m["total_trades"]),
            "total_transaction_costs": float(oos_m["total_transaction_costs"]),
            "metrics": oos_m,
        }

    sharpe_matrix = pd.DataFrame(sharpe_grid, index=sl_list, columns=tp_list)
    sharpe_matrix.index.name = "stop_loss"
    sharpe_matrix.columns.name = "take_profit"

    return_matrix = pd.DataFrame(return_grid, index=sl_list, columns=tp_list)
    return_matrix.index.name = "stop_loss"
    return_matrix.columns.name = "take_profit"

    mdd_matrix = pd.DataFrame(mdd_grid, index=sl_list, columns=tp_list)
    mdd_matrix.index.name = "stop_loss"
    mdd_matrix.columns.name = "take_profit"

    return {
        "sharpe_matrix": sharpe_matrix,
        "return_matrix": return_matrix,
        "mdd_matrix": mdd_matrix,
        "results_table": pd.DataFrame(records),
        "best_combo": best_combo,
        "objective": objective,
        "train_ratio": train_ratio,
        "split_index": split_index,
        "oos_evaluation": oos_evaluation,
    }
