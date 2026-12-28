"""Multi-Factor Ensemble Signal Scorer.

Combines three orthogonal alpha & risk signals into a calibrated composite score in [0, 1]:
1. LSTM Probability (`lstm_prob`): Deep-learning directional probability.
2. Momentum Rank (`momentum_score`): Blended 20-day / 60-day return rank across the universe
   (or calibrated sigmoid score for single-asset evaluation).
3. Volatility Regime (`volatility_score`): Rewards calm / healthy volatility regimes and
   penalizes extreme volatility spikes.

Provides transparent per-factor contribution breakdowns so every BUY / HOLD / SELL
decision is fully auditable.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class EnsembleWeights:
    """Normalized factor weights for the multi-factor ensemble."""

    lstm: float = 0.50
    momentum: float = 0.30
    volatility: float = 0.20

    def __post_init__(self) -> None:
        if self.lstm < 0.0 or self.momentum < 0.0 or self.volatility < 0.0:
            raise ValueError("All ensemble factor weights must be non-negative.")
        total = self.lstm + self.momentum + self.volatility
        if total <= 0.0:
            raise ValueError("Sum of ensemble factor weights must be strictly positive.")

    def normalized(self) -> tuple[float, float, float]:
        total = self.lstm + self.momentum + self.volatility
        return (self.lstm / total, self.momentum / total, self.volatility / total)

    def to_dict(self) -> dict[str, float]:
        w_lstm, w_mom, w_vol = self.normalized()
        return {"lstm": w_lstm, "momentum": w_mom, "volatility": w_vol}


@dataclass(frozen=True)
class EnsembleConfig:
    """Configuration for multi-factor ensemble scoring and signal classification."""

    weights: EnsembleWeights = EnsembleWeights()
    buy_threshold: float = 0.62
    sell_threshold: float = 0.38
    mom_short_window: int = 20
    mom_long_window: int = 60
    vol_window: int = 20
    annualization_factor: float = 252.0

    def __post_init__(self) -> None:
        if not (0.0 <= self.sell_threshold < self.buy_threshold <= 1.0):
            raise ValueError(
                "Thresholds must satisfy 0.0 <= sell_threshold < buy_threshold <= 1.0."
            )
        if self.mom_short_window < 2 or self.mom_long_window < 2:
            raise ValueError("Momentum windows must be >= 2.")
        if self.vol_window < 2:
            raise ValueError("vol_window must be >= 2.")


@dataclass(frozen=True)
class EnsembleSignalResult:
    """Calibrated multi-factor ensemble output with factor contribution breakdown."""

    ticker: str
    name: str
    lstm_prob: float
    momentum_20d: float
    momentum_60d: float
    momentum_score: float
    volatility_annualized: float
    volatility_regime: str
    volatility_score: float
    ensemble_score: float
    signal: str
    contributions: dict[str, float]
    weights: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["lstm_contrib"] = self.contributions["lstm"]
        data["momentum_contrib"] = self.contributions["momentum"]
        data["volatility_contrib"] = self.contributions["volatility"]
        return data


def _sigmoid(x: float) -> float:
    clipped = float(np.clip(x, -20.0, 20.0))
    return float(1.0 / (1.0 + np.exp(-clipped)))


def compute_momentum_returns(
    prices: pd.Series,
    short_window: int = 20,
    long_window: int = 60,
) -> tuple[float, float]:
    """Compute (20d, 60d) simple trailing returns from a close price series."""
    clean = pd.to_numeric(prices, errors="coerce").dropna().astype(float)
    clean = clean[np.isfinite(clean) & (clean > 0.0)]
    if len(clean) < 2:
        return 0.0, 0.0

    last_price = float(clean.iloc[-1])
    short_idx = max(0, len(clean) - 1 - short_window)
    long_idx = max(0, len(clean) - 1 - long_window)

    ret_short = (last_price / float(clean.iloc[short_idx])) - 1.0
    ret_long = (last_price / float(clean.iloc[long_idx])) - 1.0
    return float(ret_short), float(ret_long)


def compute_volatility_regime_score(
    prices: pd.Series,
    window: int = 20,
    annualization_factor: float = 252.0,
) -> tuple[float, float, str]:
    """Compute annualized realized volatility, regime label, and calibrated score in [0, 1].

    Lower / stable volatility yields a higher score; extreme volatility spikes (>55% ann.)
    are penalized toward 0.10.
    """
    clean = pd.to_numeric(prices, errors="coerce").dropna().astype(float)
    clean = clean[np.isfinite(clean) & (clean > 0.0)]
    if len(clean) < 3:
        return 0.25, 0.55, "NORMAL"

    returns = clean.pct_change().dropna()
    recent = returns.iloc[-min(window, len(returns)) :]
    daily_vol = float(recent.std(ddof=1)) if len(recent) >= 2 else 0.0
    ann_vol = float(daily_vol * np.sqrt(annualization_factor))

    # Calibrated score: peak comfort around 15-25% ann vol, smoothly penalized above 35%
    if ann_vol <= 0.20:
        regime = "LOW"
    elif ann_vol <= 0.40:
        regime = "NORMAL"
    else:
        regime = "HIGH"

    # Smooth monotonic mapping in [0.05, 0.95]: 15% vol -> ~0.82, 30% -> ~0.58, 55% -> ~0.18
    raw_score = 1.0 - ((ann_vol - 0.10) / 0.55)
    vol_score = float(np.clip(raw_score, 0.05, 0.95))
    return ann_vol, vol_score, regime


def classify_ensemble_signal(
    ensemble_score: float,
    buy_threshold: float = 0.62,
    sell_threshold: float = 0.38,
) -> str:
    """Map composite ensemble score in [0, 1] to BUY / HOLD / SELL."""
    if ensemble_score >= buy_threshold:
        return "BUY"
    if ensemble_score <= sell_threshold:
        return "SELL"
    return "HOLD"


class MultiFactorEnsembleScorer:
    """Calibrated multi-factor ensemble combining LSTM, Momentum, and Volatility Regime."""

    def __init__(self, config: EnsembleConfig | None = None) -> None:
        self.config = config or EnsembleConfig()

    def score_single(
        self,
        ticker: str,
        lstm_prob: float,
        momentum_score: float,
        volatility_score: float,
        name: str = "",
        momentum_20d: float = 0.0,
        momentum_60d: float = 0.0,
        volatility_annualized: float = 0.25,
        volatility_regime: str = "NORMAL",
    ) -> EnsembleSignalResult:
        """Combine pre-computed factor scores (each in [0, 1]) into an EnsembleSignalResult."""
        lstm_val = float(np.clip(lstm_prob, 0.0, 1.0))
        mom_val = float(np.clip(momentum_score, 0.0, 1.0))
        vol_val = float(np.clip(volatility_score, 0.0, 1.0))

        w_lstm, w_mom, w_vol = self.config.weights.normalized()
        contributions = {
            "lstm": float(w_lstm * lstm_val),
            "momentum": float(w_mom * mom_val),
            "volatility": float(w_vol * vol_val),
        }
        ensemble_score = float(np.clip(sum(contributions.values()), 0.0, 1.0))
        signal = classify_ensemble_signal(
            ensemble_score,
            buy_threshold=self.config.buy_threshold,
            sell_threshold=self.config.sell_threshold,
        )

        return EnsembleSignalResult(
            ticker=str(ticker),
            name=str(name or ticker),
            lstm_prob=lstm_val,
            momentum_20d=float(momentum_20d),
            momentum_60d=float(momentum_60d),
            momentum_score=mom_val,
            volatility_annualized=float(volatility_annualized),
            volatility_regime=str(volatility_regime),
            volatility_score=vol_val,
            ensemble_score=ensemble_score,
            signal=signal,
            contributions=contributions,
            weights=self.config.weights.to_dict(),
        )

    def score_universe(
        self,
        records: list[dict[str, Any]] | pd.DataFrame,
    ) -> pd.DataFrame:
        """Score a universe of stocks using cross-sectional 20d/60d momentum ranking.

        Expected fields per record:
            - ``ticker`` (required)
            - ``lstm_prob`` (required, in [0, 1])
            - ``momentum_20d`` (optional, default 0.0)
            - ``momentum_60d`` (optional, default 0.0)
            - ``volatility_score`` (optional, default 0.55)
            - ``volatility_annualized`` (optional, default 0.25)
            - ``volatility_regime`` (optional, default "NORMAL")
            - ``name`` (optional)
        """
        df_in = pd.DataFrame(records) if not isinstance(records, pd.DataFrame) else records.copy()
        if df_in.empty:
            return pd.DataFrame(
                columns=[
                    "ticker",
                    "name",
                    "lstm_prob",
                    "momentum_20d",
                    "momentum_60d",
                    "momentum_score",
                    "volatility_annualized",
                    "volatility_regime",
                    "volatility_score",
                    "lstm_contrib",
                    "momentum_contrib",
                    "volatility_contrib",
                    "ensemble_score",
                    "signal",
                ]
            )

        if "ticker" not in df_in.columns or "lstm_prob" not in df_in.columns:
            raise ValueError("Universe input must contain 'ticker' and 'lstm_prob' columns.")

        mom_20 = (
            pd.to_numeric(df_in["momentum_20d"], errors="coerce").fillna(0.0)
            if "momentum_20d" in df_in.columns
            else pd.Series(0.0, index=df_in.index)
        )
        mom_60 = (
            pd.to_numeric(df_in["momentum_60d"], errors="coerce").fillna(0.0)
            if "momentum_60d" in df_in.columns
            else pd.Series(0.0, index=df_in.index)
        )

        # Blended raw momentum (60% 20d + 40% 60d)
        blended_mom = 0.60 * mom_20 + 0.40 * mom_60
        if len(df_in) >= 2 and blended_mom.nunique(dropna=True) > 1:
            # Cross-sectional percentile rank in [0.10, 0.90] blended with absolute sigmoid
            rank_pct = blended_mom.rank(pct=True, method="average")
            abs_sig = blended_mom.apply(lambda r: _sigmoid(float(r) * 8.0))
            mom_scores = (0.70 * rank_pct + 0.30 * abs_sig).clip(0.0, 1.0)
        else:
            mom_scores = blended_mom.apply(lambda r: _sigmoid(float(r) * 8.0))

        results: list[dict[str, Any]] = []
        for idx, row in df_in.iterrows():
            vol_score = (
                float(row["volatility_score"])
                if "volatility_score" in df_in.columns and pd.notna(row["volatility_score"])
                else 0.55
            )
            vol_ann = (
                float(row["volatility_annualized"])
                if "volatility_annualized" in df_in.columns
                and pd.notna(row["volatility_annualized"])
                else 0.25
            )
            vol_regime = (
                str(row["volatility_regime"])
                if "volatility_regime" in df_in.columns and pd.notna(row["volatility_regime"])
                else "NORMAL"
            )
            res = self.score_single(
                ticker=str(row["ticker"]),
                name=str(row.get("name", row["ticker"])),
                lstm_prob=float(row["lstm_prob"]),
                momentum_score=float(mom_scores.loc[idx]),
                volatility_score=vol_score,
                momentum_20d=float(mom_20.loc[idx]),
                momentum_60d=float(mom_60.loc[idx]),
                volatility_annualized=vol_ann,
                volatility_regime=vol_regime,
            )
            results.append(res.to_dict())

        out_df = pd.DataFrame(results).sort_values("ensemble_score", ascending=False)
        return out_df.reset_index(drop=True)

    def score_from_price_history(
        self,
        price_map: dict[str, pd.DataFrame],
        lstm_prob_map: dict[str, float],
        name_map: dict[str, str] | None = None,
    ) -> pd.DataFrame:
        """Compute momentum & volatility regime directly from price history and score universe."""
        records: list[dict[str, Any]] = []
        names = name_map or {}
        for ticker, df in price_map.items():
            if ticker not in lstm_prob_map:
                continue
            price_col = "close" if "close" in df.columns else "price"
            if price_col not in df.columns:
                continue
            prices = df[price_col]
            m20, m60 = compute_momentum_returns(
                prices,
                short_window=self.config.mom_short_window,
                long_window=self.config.mom_long_window,
            )
            ann_vol, vol_score, vol_regime = compute_volatility_regime_score(
                prices,
                window=self.config.vol_window,
                annualization_factor=self.config.annualization_factor,
            )
            records.append(
                {
                    "ticker": ticker,
                    "name": names.get(ticker, ticker),
                    "lstm_prob": float(lstm_prob_map[ticker]),
                    "momentum_20d": m20,
                    "momentum_60d": m60,
                    "volatility_annualized": ann_vol,
                    "volatility_regime": vol_regime,
                    "volatility_score": vol_score,
                }
            )
        return self.score_universe(records)
