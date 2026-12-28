"""Pure-Python quant panel logic (zero Streamlit/Plotly dependency).

Separated from ``frontend/components/strategic_quant_panel.py`` so CI and unit tests
can validate OHLC loading, probability calibration recovery, ensemble scoring, ATR
risk levels, and daily NAV valuation without requiring Streamlit to be installed.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.ensemble import (
    EnsembleConfig,
    EnsembleWeights,
    MultiFactorEnsembleScorer,
)
from src.paper_trading import PaperTradingEngine
from src.portfolio_backtest import SEMICONDUCTOR_UNIVERSE
from src.risk_manager import ATRVolatilityRiskManager, RiskConfig

DEFAULT_MARKET_DB = Path("data/stock_trading.db")
DEFAULT_CSV_DIR = Path("src/ml/backtests")


def recover_model_probability(row: pd.Series | dict[str, Any]) -> float:
    """Recover directional up-probability in [0, 1] without distorting calibration.

    1. If explicit ``probability`` or ``lstm_prob`` is present and valid, preserve it verbatim.
    2. Otherwise invert ``confidence = abs(prob - 0.5) * 2`` accurately:
       - BUY:  0.5 + 0.5 * conf
       - SELL: 0.5 - 0.5 * conf
       - HOLD: 0.5
    """
    for key in ("probability", "lstm_prob"):
        raw = row.get(key, None) if isinstance(row, dict) else row.get(key, None)
        val = pd.to_numeric(raw, errors="coerce")
        if pd.notna(val) and np.isfinite(float(val)):
            prob = float(val)
            if 0.0 <= prob <= 1.0:
                return prob

    raw_conf = row.get("confidence", None)
    conf_num = pd.to_numeric(raw_conf, errors="coerce")
    conf = float(np.clip(conf_num, 0.0, 1.0)) if pd.notna(conf_num) and np.isfinite(float(conf_num)) else 0.0

    sig = str(row.get("signal", "HOLD") or "HOLD").upper().strip()
    if sig == "BUY":
        return float(0.5 + 0.5 * conf)
    if sig == "SELL":
        return float(0.5 - 0.5 * conf)
    return 0.5


def extract_safe_signal_rows(
    signals_df: pd.DataFrame | None,
    allow_demo_fallback: bool = False,
) -> list[dict[str, Any]]:
    """Extract normalized signal rows from live API or Mock DataFrame with zero KeyError."""
    rows: list[dict[str, Any]] = []
    if isinstance(signals_df, pd.DataFrame) and not signals_df.empty:
        for idx, row in signals_df.iterrows():
            ticker = str(row.get("ticker", "") or "").strip()
            if not ticker:
                continue
            name = str(row.get("name", ticker) or ticker)
            raw_price = pd.to_numeric(row.get("current_price", None), errors="coerce")
            price = float(raw_price) if pd.notna(raw_price) and float(raw_price) > 0 else 0.0
            lstm_prob = recover_model_probability(row)
            sig = str(row.get("signal", "HOLD") or "HOLD").upper().strip()

            rows.append(
                {
                    "ticker": ticker,
                    "name": name,
                    "current_price": price,
                    "lstm_prob": lstm_prob,
                    "raw_signal": sig,
                    "row_idx": int(idx) if isinstance(idx, (int, np.integer)) else len(rows),
                }
            )

    if not rows and allow_demo_fallback:
        for i, spec in enumerate(SEMICONDUCTOR_UNIVERSE):
            rows.append(
                {
                    "ticker": str(spec["ticker"]),
                    "name": str(spec["name"]),
                    "current_price": float(spec["start_price"]),
                    "lstm_prob": float(np.clip(0.48 + 0.06 * ((i % 5) - 1), 0.30, 0.85)),
                    "raw_signal": "HOLD",
                    "row_idx": i,
                }
            )

    return rows[:12]


def load_observed_ohlc_from_db(
    tickers: list[str] | None = None,
    db_path: str | Path = DEFAULT_MARKET_DB,
    lookback_days: int = 120,
) -> dict[str, pd.DataFrame]:
    """Load real observed OHLC history from ``stock_trading.db`` (kr_stocks / us_stocks)."""
    path = Path(db_path)
    if not path.exists():
        return {}

    ohlc_map: dict[str, pd.DataFrame] = {}
    conn = sqlite3.connect(str(path))
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        candidate_tables = [t for t in ("kr_stocks", "us_stocks") if t in tables]
        if not candidate_tables:
            return {}

        target_tickers = [t for t in (tickers or []) if t]
        for table in candidate_tables:
            if target_tickers:
                placeholders = ",".join("?" for _ in target_tickers)
                query = (
                    f"SELECT ticker, date, high, low, close FROM {table} "
                    f"WHERE ticker IN ({placeholders}) ORDER BY ticker ASC, date ASC"
                )
                df = pd.read_sql_query(query, conn, params=target_tickers)
            else:
                query = (
                    f"SELECT ticker, date, high, low, close FROM {table} "
                    "ORDER BY ticker ASC, date ASC"
                )
                df = pd.read_sql_query(query, conn)

            if df.empty:
                continue

            for ticker, grp in df.groupby("ticker", sort=False):
                t_str = str(ticker)
                if t_str in ohlc_map:
                    continue
                clean = grp[["date", "high", "low", "close"]].dropna()
                clean = clean[clean["close"] > 0.0].tail(max(20, int(lookback_days)))
                if len(clean) >= 2:
                    ohlc_map[t_str] = clean.reset_index(drop=True)
    finally:
        conn.close()

    return ohlc_map


def load_observed_ohlc_from_csv(
    tickers: list[str],
    csv_dir: str | Path = DEFAULT_CSV_DIR,
    lookback_days: int = 120,
) -> dict[str, pd.DataFrame]:
    """Load real observed OHLC/close history from local CSV files when available."""
    base = Path(csv_dir)
    if not base.exists():
        return {}

    ohlc_map: dict[str, pd.DataFrame] = {}
    for ticker in tickers:
        for candidate in (
            base / f"{ticker}_backtest_results.csv",
            base / f"{ticker}.csv",
        ):
            if not candidate.exists():
                continue
            try:
                raw = pd.read_csv(candidate)
            except Exception:
                continue
            col_map = {str(c).lower(): c for c in raw.columns}
            close_col = col_map.get("close") or col_map.get("price")
            if close_col is None:
                continue
            close = pd.to_numeric(raw[close_col], errors="coerce")
            high = (
                pd.to_numeric(raw[col_map["high"]], errors="coerce")
                if "high" in col_map
                else close
            )
            low = (
                pd.to_numeric(raw[col_map["low"]], errors="coerce")
                if "low" in col_map
                else close
            )
            dates = (
                raw[col_map["date"]]
                if "date" in col_map
                else pd.RangeIndex(len(raw))
            )
            cleaned = pd.DataFrame(
                {"date": dates, "high": high, "low": low, "close": close}
            ).dropna()
            cleaned = cleaned[cleaned["close"] > 0.0].tail(max(20, int(lookback_days)))
            if len(cleaned) >= 2:
                ohlc_map[str(ticker)] = cleaned.reset_index(drop=True)
                break
    return ohlc_map


def _build_synthetic_demo_ohlc(
    rows: list[dict[str, Any]],
    n_days: int = 90,
) -> dict[str, pd.DataFrame]:
    """Generate deterministic synthetic OHLC strictly for explicit demo_mode=True."""
    ohlc_map: dict[str, pd.DataFrame] = {}
    dates = pd.bdate_range(end=date.today(), periods=max(30, int(n_days)))
    for item in rows:
        ticker = item["ticker"]
        current_price = float(item["current_price"]) if item["current_price"] > 0 else 50_000.0
        lstm_prob = float(item["lstm_prob"])

        seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(ticker)) % 100_000
        rng = np.random.default_rng(seed)

        daily_vol = float(rng.uniform(0.012, 0.032))
        drift = float((lstm_prob - 0.5) * 0.004)
        log_rets = rng.normal(loc=drift, scale=daily_vol, size=len(dates))
        path = np.exp(np.cumsum(log_rets))
        close = path * (current_price / float(path[-1]))

        intraday_spread = np.abs(
            rng.normal(loc=daily_vol * 0.75, scale=daily_vol * 0.25, size=len(dates))
        )
        high = close * (1.0 + intraday_spread)
        low = np.maximum(1.0, close * (1.0 - intraday_spread))

        ohlc_map[ticker] = pd.DataFrame(
            {"date": dates, "high": high, "low": low, "close": close}
        )
    return ohlc_map


def build_ohlc_snapshot_for_signals(
    signals_df: pd.DataFrame | None,
    n_days: int = 90,
    demo_mode: bool = False,
    db_path: str | Path = DEFAULT_MARKET_DB,
    csv_dir: str | Path = DEFAULT_CSV_DIR,
) -> tuple[dict[str, pd.DataFrame], dict[str, float], dict[str, str], dict[str, float], str]:
    """Resolve OHLC series, LSTM probabilities, names, current prices, and source label.

    - Outside ``demo_mode=True``: loads ONLY real observed OHLC history from
      ``stock_trading.db`` and/or local CSVs. Never fabricates random-walk OHLC.
    - Inside ``demo_mode=True``: explicitly generates deterministic synthetic OHLC
      for demo/offline exploration.
    """
    rows = extract_safe_signal_rows(signals_df, allow_demo_fallback=demo_mode)

    if demo_mode:
        ohlc_map = _build_synthetic_demo_ohlc(rows, n_days=n_days)
        lstm_prob_map = {r["ticker"]: r["lstm_prob"] for r in rows}
        name_map = {r["ticker"]: r["name"] for r in rows}
        price_map = {
            r["ticker"]: (
                float(r["current_price"])
                if r["current_price"] > 0
                else float(ohlc_map[r["ticker"]]["close"].iloc[-1])
            )
            for r in rows
        }
        return ohlc_map, lstm_prob_map, name_map, price_map, "demo_synthetic"

    requested_tickers = [r["ticker"] for r in rows] if rows else None
    ohlc_map = load_observed_ohlc_from_db(
        tickers=requested_tickers,
        db_path=db_path,
        lookback_days=n_days,
    )
    source_label = "observed_db" if ohlc_map else "unavailable"

    if requested_tickers:
        missing = [t for t in requested_tickers if t not in ohlc_map]
        if missing:
            csv_loaded = load_observed_ohlc_from_csv(
                tickers=missing,
                csv_dir=csv_dir,
                lookback_days=n_days,
            )
            if csv_loaded:
                ohlc_map.update(csv_loaded)
                source_label = "observed_db+csv" if source_label == "observed_db" else "observed_csv"

    row_by_ticker = {r["ticker"]: r for r in rows}
    spec_names = {str(s["ticker"]): str(s["name"]) for s in SEMICONDUCTOR_UNIVERSE}

    lstm_prob_map: dict[str, float] = {}
    name_map: dict[str, str] = {}
    price_map: dict[str, float] = {}

    for ticker, ohlc_df in ohlc_map.items():
        observed_close = float(ohlc_df["close"].iloc[-1])
        item = row_by_ticker.get(ticker)
        if item is not None:
            lstm_prob_map[ticker] = float(item["lstm_prob"])
            name_map[ticker] = str(item["name"])
            price_map[ticker] = (
                float(item["current_price"]) if item["current_price"] > 0 else observed_close
            )
        else:
            lstm_prob_map[ticker] = 0.50
            name_map[ticker] = spec_names.get(ticker, ticker)
            price_map[ticker] = observed_close

    return ohlc_map, lstm_prob_map, name_map, price_map, source_label


def compute_strategic_quant_tables(
    signals_df: pd.DataFrame | None,
    w_lstm: float = 0.50,
    w_momentum: float = 0.30,
    w_volatility: float = 0.20,
    k_sl: float = 2.0,
    k_tp: float = 3.0,
    k_trail: float = 2.5,
    demo_mode: bool = False,
    db_path: str | Path = DEFAULT_MARKET_DB,
    csv_dir: str | Path = DEFAULT_CSV_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, float], dict[str, str], str]:
    """Compute ensemble signal table and ATR(14) dynamic risk table safely."""
    ohlc_map, lstm_prob_map, name_map, price_map, source_label = build_ohlc_snapshot_for_signals(
        signals_df=signals_df,
        demo_mode=demo_mode,
        db_path=db_path,
        csv_dir=csv_dir,
    )

    if not ohlc_map:
        return pd.DataFrame(), pd.DataFrame(), {}, {}, source_label

    if w_lstm + w_momentum + w_volatility <= 0.0:
        w_lstm, w_momentum, w_volatility = 0.50, 0.30, 0.20

    ensemble_cfg = EnsembleConfig(
        weights=EnsembleWeights(lstm=w_lstm, momentum=w_momentum, volatility=w_volatility),
    )
    scorer = MultiFactorEnsembleScorer(ensemble_cfg)
    ensemble_df = scorer.score_from_price_history(
        price_map=ohlc_map,
        lstm_prob_map=lstm_prob_map,
        name_map=name_map,
    )

    risk_mgr = ATRVolatilityRiskManager(
        RiskConfig(k_sl=k_sl, k_tp=k_tp, k_trail=k_trail)
    )
    risk_levels = risk_mgr.evaluate_universe(ohlc_map)
    risk_rows = []
    for ticker, lv in risk_levels.items():
        row = lv.to_dict()
        row["name"] = name_map.get(ticker, ticker)
        risk_rows.append(row)

    risk_df = pd.DataFrame(risk_rows)
    if not risk_df.empty:
        risk_df = risk_df.sort_values("position_weight", ascending=False).reset_index(drop=True)

    return ensemble_df, risk_df, price_map, name_map, source_label


def refresh_daily_nav(
    engine: PaperTradingEngine,
    market_prices: dict[str, float],
    benchmark_value: float,
    date_str: str | None = None,
) -> dict[str, Any]:
    """Mark daily portfolio NAV & current benchmark value independently of manual trades."""
    target_date = date_str or date.today().isoformat()
    return engine.record_daily_nav(
        date_str=target_date,
        market_prices=market_prices,
        benchmark_value=float(benchmark_value),
    )


def seed_demo_paper_ledger(
    engine: PaperTradingEngine,
    ensemble_df: pd.DataFrame,
    risk_df: pd.DataFrame,
    price_map: dict[str, float],
    name_map: dict[str, str],
) -> None:
    """Seed a 20-day demo track record strictly into an isolated demo ledger."""
    if not engine.get_nav_history().empty or not engine.get_trades(limit=1).empty:
        return

    top_tickers = (
        ensemble_df["ticker"].tolist()[:3]
        if not ensemble_df.empty
        else list(price_map.keys())[:3]
    )
    if not top_tickers:
        return

    risk_lookup = (
        risk_df.set_index("ticker").to_dict(orient="index")
        if not risk_df.empty and "ticker" in risk_df.columns
        else {}
    )
    score_lookup = (
        ensemble_df.set_index("ticker")["ensemble_score"].to_dict()
        if not ensemble_df.empty and "ticker" in ensemble_df.columns
        else {}
    )

    n_days = 20
    start_day = date.today() - timedelta(days=n_days)
    rng = np.random.default_rng(2026)

    alloc_per_stock = engine.get_cash() * 0.24
    entry_prices: dict[str, float] = {}
    for ticker in top_tickers:
        cur_px = float(price_map.get(ticker, 50_000.0))
        entry_px = max(1_000.0, cur_px * float(rng.uniform(0.93, 0.99)))
        qty = max(1, int(alloc_per_stock // entry_px))
        if qty * entry_px * 1.01 > engine.get_cash():
            continue
        lv = risk_lookup.get(ticker, {})
        engine.execute_buy(
            ticker=ticker,
            quantity=qty,
            price=entry_px,
            name=name_map.get(ticker, ticker),
            stop_loss=lv.get("stop_loss_price"),
            take_profit=lv.get("take_profit_price"),
            reason="demo_ensemble_atr_entry",
            ensemble_score=score_lookup.get(ticker),
            timestamp=f"{start_day.isoformat()}T09:05:00+09:00",
        )
        entry_prices[ticker] = entry_px

    for day_offset in range(n_days + 1):
        d = start_day + timedelta(days=day_offset)
        progress = day_offset / max(1, n_days)
        bench_val = 2500.0 * (1.0 + 0.018 * progress + float(rng.normal(0.0, 0.004)))
        day_prices: dict[str, float] = {}
        for ticker, cur_px in price_map.items():
            start_px = entry_prices.get(ticker, cur_px * 0.97)
            noise = float(rng.normal(0.0, 0.006)) if day_offset < n_days else 0.0
            day_prices[ticker] = max(100.0, start_px + (cur_px - start_px) * progress * (1.0 + noise))
        engine.record_daily_nav(d.isoformat(), day_prices, bench_val)
