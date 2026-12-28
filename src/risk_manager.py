"""ATR Volatility Dynamic Risk Manager.

Replaces static +10% / -5% take-profit and stop-loss thresholds with
volatility-adaptive ATR(14) risk levels and inverse-volatility position sizing:
- Stop-Loss:     entry - k_sl * ATR(14)
- Take-Profit:   entry + k_tp * ATR(14)
- Trailing Stop: max(entry, highest_price) - k_trail * ATR(14)
- Position Weight: inverse-volatility weighting (w_i proportional to 1 / ATR%)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class RiskConfig:
    """Configuration for ATR-based dynamic risk management."""

    atr_period: int = 14
    atr_method: str = "wilder"
    k_sl: float = 2.0
    k_tp: float = 3.0
    k_trail: float = 2.5
    min_weight: float = 0.02
    max_weight: float = 0.35
    low_vol_threshold: float = 0.015
    high_vol_threshold: float = 0.035

    def __post_init__(self) -> None:
        if self.atr_period < 1:
            raise ValueError("atr_period must be >= 1.")
        if self.atr_method not in {"wilder", "sma"}:
            raise ValueError("atr_method must be 'wilder' or 'sma'.")
        if self.k_sl <= 0.0 or self.k_tp <= 0.0 or self.k_trail <= 0.0:
            raise ValueError("k_sl, k_tp, and k_trail must all be positive.")
        if not (0.0 <= self.min_weight <= self.max_weight <= 1.0):
            raise ValueError("Weight bounds must satisfy 0 <= min_weight <= max_weight <= 1.")


@dataclass(frozen=True)
class DynamicRiskLevels:
    """Computed ATR dynamic risk levels and position sizing for a single stock."""

    ticker: str
    entry_price: float
    atr: float
    atr_pct: float
    stop_loss_price: float
    take_profit_price: float
    trailing_stop_price: float
    stop_loss_pct: float
    take_profit_pct: float
    risk_reward_ratio: float
    position_weight: float
    volatility_regime: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _resolve_ohlc_columns(df: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Extract numeric (high, low, close) series from a DataFrame (case-insensitive)."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("OHLC DataFrame must be a non-empty DataFrame.")

    col_map = {str(col).lower(): col for col in df.columns}
    close_key = col_map.get("close") or col_map.get("price")
    if close_key is None:
        raise ValueError("OHLC DataFrame must contain a 'close' (or 'price') column.")

    close = pd.to_numeric(df[close_key], errors="coerce").astype(float)
    high_key = col_map.get("high")
    low_key = col_map.get("low")

    high = (
        pd.to_numeric(df[high_key], errors="coerce").astype(float)
        if high_key is not None
        else close.copy()
    )
    low = (
        pd.to_numeric(df[low_key], errors="coerce").astype(float)
        if low_key is not None
        else close.copy()
    )

    valid_mask = np.isfinite(close) & (close > 0.0) & np.isfinite(high) & np.isfinite(low)
    if not valid_mask.any():
        raise ValueError("OHLC DataFrame contains no valid positive price rows.")

    high = high[valid_mask]
    low = low[valid_mask]
    close = close[valid_mask]

    # Ensure high >= low even on noisy inputs
    adj_high = pd.concat([high, low, close], axis=1).max(axis=1)
    adj_low = pd.concat([high, low, close], axis=1).min(axis=1)
    return adj_high, adj_low, close


def compute_true_range(df: pd.DataFrame) -> pd.Series:
    """Compute True Range series from OHLC data.

    TR_t = max(high_t - low_t, |high_t - close_{t-1}|, |low_t - close_{t-1}|).
    """
    high, low, close = _resolve_ohlc_columns(df)
    prev_close = close.shift(1)

    tr_components = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    )
    tr = tr_components.max(axis=1)
    tr.name = "true_range"
    return tr


def compute_atr(
    df: pd.DataFrame,
    period: int = 14,
    method: str = "wilder",
) -> pd.Series:
    """Compute Average True Range (ATR) series from OHLC data.

    Args:
        df: OHLC DataFrame with at least ``close`` (and ideally ``high``, ``low``).
        period: Lookback window length (default 14).
        method: ``"wilder"`` (EMA with alpha = 1/period) or ``"sma"``.

    Returns:
        pd.Series of ATR values indexed like the valid rows of ``df``.
    """
    if period < 1:
        raise ValueError("period must be >= 1.")
    if method not in {"wilder", "sma"}:
        raise ValueError("method must be 'wilder' or 'sma'.")

    tr = compute_true_range(df)
    effective_min = min(period, len(tr))

    if method == "wilder":
        atr = tr.ewm(alpha=1.0 / period, adjust=False, min_periods=effective_min).mean()
    else:
        atr = tr.rolling(window=period, min_periods=effective_min).mean()

    atr.name = f"atr_{period}"
    return atr


def classify_volatility_regime(
    atr_pct: float,
    low_threshold: float = 0.015,
    high_threshold: float = 0.035,
) -> str:
    """Classify daily ATR% into LOW, NORMAL, or HIGH volatility regime."""
    if atr_pct < low_threshold:
        return "LOW"
    if atr_pct > high_threshold:
        return "HIGH"
    return "NORMAL"


def compute_dynamic_levels(
    entry_price: float,
    atr: float,
    config: RiskConfig | None = None,
    highest_price: float | None = None,
    ticker: str = "",
    position_weight: float = 0.0,
) -> DynamicRiskLevels:
    """Derive dynamic stop-loss, take-profit, and trailing stop levels from ATR."""
    cfg = config or RiskConfig()
    entry = float(entry_price)
    atr_val = float(atr)

    if not np.isfinite(entry) or entry <= 0.0:
        raise ValueError("entry_price must be a finite positive number.")
    if not np.isfinite(atr_val) or atr_val < 0.0:
        raise ValueError("atr must be a finite non-negative number.")

    # Guard against flat synthetic series where ATR == 0
    effective_atr = atr_val if atr_val > 0.0 else entry * 0.005
    atr_pct = effective_atr / entry

    stop_loss_price = max(0.0, entry - cfg.k_sl * effective_atr)
    take_profit_price = entry + cfg.k_tp * effective_atr

    anchor = entry if highest_price is None else max(entry, float(highest_price))
    trailing_stop_price = max(0.0, anchor - cfg.k_trail * effective_atr)

    stop_loss_pct = (stop_loss_price - entry) / entry
    take_profit_pct = (take_profit_price - entry) / entry

    risk_dist = entry - stop_loss_price
    reward_dist = take_profit_price - entry
    rr_ratio = reward_dist / risk_dist if risk_dist > 0.0 else 0.0

    regime = classify_volatility_regime(
        atr_pct,
        low_threshold=cfg.low_vol_threshold,
        high_threshold=cfg.high_vol_threshold,
    )

    return DynamicRiskLevels(
        ticker=ticker,
        entry_price=entry,
        atr=effective_atr,
        atr_pct=atr_pct,
        stop_loss_price=stop_loss_price,
        take_profit_price=take_profit_price,
        trailing_stop_price=trailing_stop_price,
        stop_loss_pct=stop_loss_pct,
        take_profit_pct=take_profit_pct,
        risk_reward_ratio=rr_ratio,
        position_weight=float(position_weight),
        volatility_regime=regime,
    )


def compute_inverse_volatility_weights(
    atr_pct_map: dict[str, float],
    min_weight: float = 0.0,
    max_weight: float = 1.0,
) -> dict[str, float]:
    """Compute normalized inverse-volatility position weights from ATR% per ticker.

    Lower-volatility tickers receive strictly higher weights than higher-volatility
    tickers, subject to optional [min_weight, max_weight] bounds.
    """
    if not atr_pct_map:
        return {}
    if not (0.0 <= min_weight <= max_weight <= 1.0):
        raise ValueError("Weight bounds must satisfy 0 <= min_weight <= max_weight <= 1.")

    tickers = list(atr_pct_map.keys())
    n = len(tickers)
    if n == 1:
        return {tickers[0]: 1.0}

    inv_vols = np.array(
        [1.0 / max(float(atr_pct_map[t]), 1e-6) for t in tickers],
        dtype=float,
    )
    weights = inv_vols / inv_vols.sum()

    # Apply bounds only when feasible (n * min_weight <= 1 <= n * max_weight)
    if min_weight * n <= 1.0 + 1e-9 and max_weight * n >= 1.0 - 1e-9:
        for _ in range(16):
            clipped = np.clip(weights, min_weight, max_weight)
            diff = 1.0 - clipped.sum()
            if abs(diff) <= 1e-12:
                weights = clipped
                break
            free = (
                (clipped < max_weight - 1e-12)
                if diff > 0
                else (clipped > min_weight + 1e-12)
            )
            if not free.any():
                weights = clipped / clipped.sum()
                break
            free_sum = clipped[free].sum()
            if free_sum > 0:
                clipped[free] += diff * (clipped[free] / free_sum)
            else:
                clipped[free] += diff / free.sum()
            weights = clipped
        weights = weights / weights.sum()

    return {ticker: float(w) for ticker, w in zip(tickers, weights)}


class ATRVolatilityRiskManager:
    """Stateful helper wrapping ATR(14) risk calculation and exit monitoring."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()

    def evaluate_stock(
        self,
        ohlc_df: pd.DataFrame,
        entry_price: float | None = None,
        highest_price: float | None = None,
        ticker: str = "",
        position_weight: float = 0.0,
    ) -> DynamicRiskLevels:
        """Compute ATR(14) and dynamic SL/TP/trailing levels for one stock."""
        _, _, close = _resolve_ohlc_columns(ohlc_df)
        atr_series = compute_atr(
            ohlc_df,
            period=self.config.atr_period,
            method=self.config.atr_method,
        )
        latest_atr = float(atr_series.dropna().iloc[-1])
        resolved_entry = float(close.iloc[-1]) if entry_price is None else float(entry_price)
        return compute_dynamic_levels(
            entry_price=resolved_entry,
            atr=latest_atr,
            config=self.config,
            highest_price=highest_price,
            ticker=ticker,
            position_weight=position_weight,
        )

    def evaluate_universe(
        self,
        ohlc_map: dict[str, pd.DataFrame],
    ) -> dict[str, DynamicRiskLevels]:
        """Evaluate ATR levels for a universe and assign inverse-volatility weights."""
        if not ohlc_map:
            return {}

        prelim: dict[str, DynamicRiskLevels] = {}
        atr_pct_map: dict[str, float] = {}
        for ticker, df in ohlc_map.items():
            levels = self.evaluate_stock(df, ticker=ticker)
            prelim[ticker] = levels
            atr_pct_map[ticker] = levels.atr_pct

        weights = compute_inverse_volatility_weights(
            atr_pct_map,
            min_weight=self.config.min_weight,
            max_weight=self.config.max_weight,
        )
        return {
            ticker: DynamicRiskLevels(
                ticker=lv.ticker,
                entry_price=lv.entry_price,
                atr=lv.atr,
                atr_pct=lv.atr_pct,
                stop_loss_price=lv.stop_loss_price,
                take_profit_price=lv.take_profit_price,
                trailing_stop_price=lv.trailing_stop_price,
                stop_loss_pct=lv.stop_loss_pct,
                take_profit_pct=lv.take_profit_pct,
                risk_reward_ratio=lv.risk_reward_ratio,
                position_weight=weights[ticker],
                volatility_regime=lv.volatility_regime,
            )
            for ticker, lv in prelim.items()
        }

    def check_exit(
        self,
        current_price: float,
        levels: DynamicRiskLevels,
        highest_price: float | None = None,
    ) -> tuple[bool, str]:
        """Check whether current_price breaches dynamic SL, TP, or trailing stop.

        Honors ``levels.trailing_stop_price`` when ``highest_price`` is omitted, and
        ratchets the trailing stop upward (never downward) when a higher peak is given.
        """
        price = float(current_price)
        if price <= levels.stop_loss_price:
            return True, "atr_stop_loss"
        if price >= levels.take_profit_price:
            return True, "atr_take_profit"

        effective_trailing = float(levels.trailing_stop_price)
        if highest_price is not None:
            anchor = max(levels.entry_price, float(highest_price))
            candidate_trailing = max(0.0, anchor - self.config.k_trail * levels.atr)
            effective_trailing = max(effective_trailing, candidate_trailing)

        if effective_trailing > 0.0 and price <= effective_trailing:
            return True, "atr_trailing_stop"

        return False, "hold"
