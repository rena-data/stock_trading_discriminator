"""Comprehensive unit & integration tests for the strategic quant upgrade:
1. ATR(14) Volatility Dynamic Risk Manager (`src/risk_manager.py`)
2. Multi-Factor Ensemble Signal Scorer (`src/ensemble.py`)
3. SQLite Paper Trading Ledger & KIS OpenAPI Dry-Run Bridge (`src/paper_trading.py`)
4. Pure-Python Strategic Quant Panel Logic (`src/quant_panel_logic.py`) — zero streamlit dependency
"""

from __future__ import annotations

import threading
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from frontend.utils.mock_data import generate_mock_signals
from src.ensemble import (
    EnsembleConfig,
    EnsembleWeights,
    MultiFactorEnsembleScorer,
    compute_momentum_returns,
    compute_volatility_regime_score,
)
from src.paper_trading import (
    KISOrderBridge,
    PaperTradingConfig,
    PaperTradingEngine,
)
from src.quant_panel_logic import (
    compute_strategic_quant_tables,
    recover_model_probability,
    refresh_daily_nav,
    seed_demo_paper_ledger,
)
from src.risk_manager import (
    ATRVolatilityRiskManager,
    RiskConfig,
    compute_atr,
    compute_dynamic_levels,
    compute_inverse_volatility_weights,
    compute_true_range,
)


def _make_ohlc(
    n_days: int = 80,
    start_price: float = 100_000.0,
    daily_vol: float = 0.015,
    drift: float = 0.001,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rets = rng.normal(loc=drift, scale=daily_vol, size=n_days)
    close = start_price * np.exp(np.cumsum(rets))
    spread = close * (daily_vol * 0.9)
    high = close + spread
    low = np.maximum(1.0, close - spread)
    return pd.DataFrame(
        {
            "date": pd.bdate_range("2025-01-02", periods=n_days),
            "high": high,
            "low": low,
            "close": close,
        }
    )


# =====================================================================
# 1. ATR Volatility Dynamic Risk Manager
# =====================================================================


class TestATRVolatilityRiskManager:
    def test_true_range_and_atr14_calculation(self) -> None:
        n = 30
        df = pd.DataFrame(
            {
                "high": [101_000.0] * n,
                "low": [99_000.0] * n,
                "close": [100_000.0] * n,
            }
        )
        tr = compute_true_range(df)
        assert float(tr.iloc[-1]) == pytest.approx(2_000.0)

        atr_wilder = compute_atr(df, period=14, method="wilder")
        atr_sma = compute_atr(df, period=14, method="sma")
        assert float(atr_wilder.dropna().iloc[-1]) == pytest.approx(2_000.0)
        assert float(atr_sma.dropna().iloc[-1]) == pytest.approx(2_000.0)

    def test_dynamic_sl_tp_and_trailing_stop_formulas(self) -> None:
        cfg = RiskConfig(atr_period=14, k_sl=2.0, k_tp=3.0, k_trail=2.5)
        levels = compute_dynamic_levels(
            entry_price=100_000.0,
            atr=2_500.0,
            config=cfg,
            highest_price=112_000.0,
            ticker="005930",
        )
        assert levels.stop_loss_price == pytest.approx(95_000.0)
        assert levels.take_profit_price == pytest.approx(107_500.0)
        assert levels.trailing_stop_price == pytest.approx(105_750.0)
        assert levels.stop_loss_pct == pytest.approx(-0.05)
        assert levels.take_profit_pct == pytest.approx(0.075)
        assert levels.risk_reward_ratio == pytest.approx(1.5)
        assert levels.volatility_regime == "NORMAL"

    def test_exit_checks_cover_sl_tp_and_stored_trailing_stop(self) -> None:
        mgr = ATRVolatilityRiskManager(RiskConfig(k_sl=2.0, k_tp=4.0, k_trail=2.0))
        levels = compute_dynamic_levels(
            entry_price=100_000.0,
            atr=2_000.0,
            config=mgr.config,
        )
        assert mgr.check_exit(95_900.0, levels) == (True, "atr_stop_loss")
        assert mgr.check_exit(108_500.0, levels) == (True, "atr_take_profit")
        assert mgr.check_exit(101_500.0, levels, highest_price=106_000.0) == (
            True,
            "atr_trailing_stop",
        )
        assert mgr.check_exit(103_000.0, levels, highest_price=106_000.0) == (False, "hold")

        # Regression [P2]: check_exit must honor levels.trailing_stop_price when highest_price is None
        peaked_levels = compute_dynamic_levels(
            entry_price=100_000.0,
            atr=2_000.0,
            config=mgr.config,
            highest_price=106_000.0,  # trailing_stop_price = 102,000
        )
        assert peaked_levels.trailing_stop_price == pytest.approx(102_000.0)
        assert mgr.check_exit(101_500.0, peaked_levels) == (True, "atr_trailing_stop")
        # Passing a lower highest_price must never ratchet trailing stop downward
        assert mgr.check_exit(101_500.0, peaked_levels, highest_price=101_000.0) == (
            True,
            "atr_trailing_stop",
        )

    def test_inverse_volatility_weights_favor_lower_vol_and_sum_to_one(self) -> None:
        weights = compute_inverse_volatility_weights(
            {"LOW_VOL": 0.01, "MID_VOL": 0.02, "HIGH_VOL": 0.04},
            min_weight=0.05,
            max_weight=0.70,
        )
        assert sum(weights.values()) == pytest.approx(1.0)
        assert weights["LOW_VOL"] > weights["MID_VOL"] > weights["HIGH_VOL"]
        assert all(0.05 - 1e-9 <= w <= 0.70 + 1e-9 for w in weights.values())

    def test_evaluate_universe_assigns_weights_and_differentiates_regimes(self) -> None:
        ohlc_map = {
            "005930": _make_ohlc(daily_vol=0.010, seed=1),
            "000660": _make_ohlc(daily_vol=0.022, seed=2),
            "042700": _make_ohlc(daily_vol=0.045, seed=3),
        }
        mgr = ATRVolatilityRiskManager(RiskConfig(min_weight=0.10, max_weight=0.60))
        results = mgr.evaluate_universe(ohlc_map)
        assert set(results.keys()) == {"005930", "000660", "042700"}
        assert sum(lv.position_weight for lv in results.values()) == pytest.approx(1.0)
        assert results["005930"].position_weight > results["042700"].position_weight
        assert results["042700"].atr_pct > results["005930"].atr_pct

    def test_invalid_inputs_raise_value_error(self) -> None:
        with pytest.raises(ValueError):
            compute_atr(pd.DataFrame())
        with pytest.raises(ValueError):
            compute_dynamic_levels(entry_price=-100.0, atr=10.0)
        with pytest.raises(ValueError):
            RiskConfig(k_sl=-1.0)


# =====================================================================
# 2. Multi-Factor Ensemble Signal Scorer
# =====================================================================


class TestMultiFactorEnsembleScorer:
    def test_factor_contributions_sum_to_ensemble_score_and_classify_signals(self) -> None:
        scorer = MultiFactorEnsembleScorer(
            EnsembleConfig(
                weights=EnsembleWeights(lstm=0.50, momentum=0.30, volatility=0.20),
                buy_threshold=0.62,
                sell_threshold=0.38,
            )
        )
        buy_res = scorer.score_single(
            ticker="005930",
            name="삼성전자",
            lstm_prob=0.82,
            momentum_score=0.75,
            volatility_score=0.70,
        )
        expected_buy = 0.50 * 0.82 + 0.30 * 0.75 + 0.20 * 0.70
        assert buy_res.ensemble_score == pytest.approx(expected_buy)
        assert sum(buy_res.contributions.values()) == pytest.approx(buy_res.ensemble_score)
        assert buy_res.signal == "BUY"

        sell_res = scorer.score_single(
            ticker="042700",
            lstm_prob=0.20,
            momentum_score=0.25,
            volatility_score=0.30,
        )
        assert sell_res.signal == "SELL"
        assert 0.0 <= sell_res.ensemble_score <= 1.0

        hold_res = scorer.score_single(
            ticker="000660",
            lstm_prob=0.50,
            momentum_score=0.50,
            volatility_score=0.50,
        )
        assert hold_res.signal == "HOLD"

    def test_momentum_and_volatility_regime_helpers(self) -> None:
        calm_prices = pd.Series(100.0 * (1.002 ** np.arange(80)))
        m20, m60 = compute_momentum_returns(calm_prices, short_window=20, long_window=60)
        assert m20 > 0.03
        assert m60 > m20

        calm_vol, calm_score, calm_regime = compute_volatility_regime_score(calm_prices)
        noisy_df = _make_ohlc(n_days=80, daily_vol=0.045, drift=0.0, seed=11)
        high_vol, high_score, high_regime = compute_volatility_regime_score(noisy_df["close"])

        assert calm_vol < high_vol
        assert calm_score > high_score
        assert calm_regime == "LOW"
        assert high_regime == "HIGH"

    def test_score_from_price_history_ranks_strong_stock_first(self) -> None:
        price_map = {
            "BULL": _make_ohlc(n_days=90, daily_vol=0.012, drift=0.004, seed=10),
            "FLAT": _make_ohlc(n_days=90, daily_vol=0.020, drift=0.000, seed=20),
            "BEAR": _make_ohlc(n_days=90, daily_vol=0.040, drift=-0.004, seed=30),
        }
        lstm_probs = {"BULL": 0.85, "FLAT": 0.50, "BEAR": 0.22}
        scorer = MultiFactorEnsembleScorer()
        df = scorer.score_from_price_history(price_map, lstm_probs)

        assert list(df["ticker"]) == ["BULL", "FLAT", "BEAR"]
        assert df.loc[0, "signal"] == "BUY"
        assert df.loc[2, "signal"] == "SELL"
        assert ((df["ensemble_score"] >= 0.0) & (df["ensemble_score"] <= 1.0)).all()
        reconstructed = df["lstm_contrib"] + df["momentum_contrib"] + df["volatility_contrib"]
        np.testing.assert_allclose(reconstructed.to_numpy(), df["ensemble_score"].to_numpy())

    def test_invalid_weights_or_thresholds_raise_value_error(self) -> None:
        with pytest.raises(ValueError):
            EnsembleWeights(lstm=0.0, momentum=0.0, volatility=0.0)
        with pytest.raises(ValueError):
            EnsembleWeights(lstm=-0.1, momentum=0.6, volatility=0.5)
        with pytest.raises(ValueError):
            EnsembleConfig(buy_threshold=0.35, sell_threshold=0.45)


# =====================================================================
# 3. SQLite Paper Trading & KIS OpenAPI Order Bridge
# =====================================================================


class TestPaperTradingAndKISBridge:
    def test_buy_sell_accounting_includes_acquisition_commissions_exactly(
        self, tmp_path: Path
    ) -> None:
        """Regression [P2]: pro-rata buy commission must be included in realized_pnl."""
        db_file = tmp_path / "fee_accounting.db"
        cfg = PaperTradingConfig(
            initial_cash=10_000_000.0,
            commission_rate=0.001,  # 0.1%
            sell_tax_rate=0.0,
            slippage_rate=0.0,
        )
        with PaperTradingEngine(db_path=db_file, config=cfg) as engine:
            # Buy 100 @ 10,000 -> gross 1,000,000, buy_fee 1,000, cash = 8,999,000
            buy = engine.execute_buy("005930", quantity=100, price=10_000.0, name="삼성전자")
            assert buy["fee"] == pytest.approx(1_000.0)

            # Partial sell 40 @ 10,000 -> sell_fee 400, allocated_buy_fee 400 -> realized -800
            sell1 = engine.execute_sell("005930", quantity=40, price=10_000.0)
            assert sell1["allocated_buy_fee"] == pytest.approx(400.0)
            assert sell1["realized_pnl"] == pytest.approx(-800.0)

            # Accounting identity holds mid-position: NAV - initial == realized + unrealized
            mid = engine.get_performance_summary(market_prices={"005930": 10_000.0})
            assert mid["total_nav"] - mid["initial_cash"] == pytest.approx(
                mid["realized_pnl"] + mid["unrealized_pnl"]
            )

            # Final sell 60 @ 10,000 -> sell_fee 600, allocated_buy_fee 600 -> realized -1,200
            sell2 = engine.execute_sell("005930", quantity=60, price=10_000.0)
            assert sell2["allocated_buy_fee"] == pytest.approx(600.0)
            assert sell2["realized_pnl"] == pytest.approx(-1_200.0)

            end = engine.get_performance_summary()
            assert end["realized_pnl"] == pytest.approx(-2_000.0)
            assert end["cash"] - end["initial_cash"] == pytest.approx(end["realized_pnl"])

    def test_buy_sell_nav_alpha_and_persistence(self, tmp_path: Path) -> None:
        db_file = tmp_path / "paper_ledger.db"
        cfg = PaperTradingConfig(
            initial_cash=10_000_000.0,
            commission_rate=0.00015,
            sell_tax_rate=0.0018,
            slippage_rate=0.0005,
            benchmark_name="KOSPI",
            benchmark_start=2500.0,
        )

        with PaperTradingEngine(db_path=db_file, config=cfg) as engine:
            engine.execute_buy(
                ticker="005930",
                quantity=50,
                price=70_000.0,
                name="삼성전자",
                stop_loss=66_000.0,
                take_profit=78_000.0,
                ensemble_score=0.78,
            )

            nav1 = engine.record_daily_nav(
                date_str="2026-01-05",
                market_prices={"005930": 77_000.0},
                benchmark_value=2550.0,
            )
            assert nav1["benchmark_return_pct"] == pytest.approx(2.0)
            assert nav1["alpha_pct"] == pytest.approx(
                nav1["portfolio_return_pct"] - nav1["benchmark_return_pct"]
            )

            sell_res = engine.execute_sell(ticker="005930", quantity=50, price=77_000.0)
            assert sell_res["tax"] > 0.0
            assert sell_res["realized_pnl"] > 0.0
            assert engine.get_positions().empty

        with PaperTradingEngine(db_path=db_file, config=cfg) as reopened:
            assert len(reopened.get_trades()) == 2
            assert len(reopened.get_nav_history()) == 1
            assert reopened.get_cash() > 10_000_000.0

    def test_concurrent_connections_cannot_double_spend_or_oversell(self, tmp_path: Path) -> None:
        """Regression [P1]: BEGIN IMMEDIATE serializes concurrent buy/sell across connections."""
        db_file = tmp_path / "concurrent_ledger.db"
        cfg = PaperTradingConfig(
            initial_cash=1_000_000.0,
            commission_rate=0.0,
            sell_tax_rate=0.0,
            slippage_rate=0.0,
        )
        # Initialize DB once
        with PaperTradingEngine(db_path=db_file, config=cfg):
            pass

        # Two separate connections race to spend 800,000 each out of 1,000,000
        buy_barrier = threading.Barrier(2)
        buy_outcomes: list[str] = []

        def race_buy() -> None:
            with PaperTradingEngine(db_path=db_file, config=cfg) as eng:
                buy_barrier.wait()
                try:
                    eng.execute_buy("005930", quantity=8, price=100_000.0)
                    buy_outcomes.append("OK")
                except ValueError:
                    buy_outcomes.append("REJECTED")

        t1 = threading.Thread(target=race_buy)
        t2 = threading.Thread(target=race_buy)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert sorted(buy_outcomes) == ["OK", "REJECTED"]

        # Now two connections race to sell 6 shares each when only 8 are held
        sell_barrier = threading.Barrier(2)
        sell_outcomes: list[str] = []

        def race_sell() -> None:
            with PaperTradingEngine(db_path=db_file, config=cfg) as eng:
                sell_barrier.wait()
                try:
                    eng.execute_sell("005930", quantity=6, price=100_000.0)
                    sell_outcomes.append("OK")
                except ValueError:
                    sell_outcomes.append("REJECTED")

        s1 = threading.Thread(target=race_sell)
        s2 = threading.Thread(target=race_sell)
        s1.start()
        s2.start()
        s1.join()
        s2.join()

        assert sorted(sell_outcomes) == ["OK", "REJECTED"]
        with PaperTradingEngine(db_path=db_file, config=cfg) as check_eng:
            assert check_eng.get_cash() >= 0.0
            assert int(check_eng.get_positions().loc[0, "quantity"]) == 2

    def test_insufficient_cash_and_oversell_raise_value_error(self) -> None:
        with PaperTradingEngine(db_path=":memory:") as engine:
            with pytest.raises(ValueError, match="Insufficient cash"):
                engine.execute_buy("005930", quantity=10_000, price=75_000.0)

            engine.execute_buy("005930", quantity=10, price=70_000.0)
            with pytest.raises(ValueError, match="Insufficient position"):
                engine.execute_sell("005930", quantity=15, price=72_000.0)

    def test_kis_order_bridge_dry_run_payload_and_safety_guard(self) -> None:
        virtual_bridge = KISOrderBridge(
            account_no="50123456-01",
            is_virtual=True,
            dry_run=True,
        )
        res = virtual_bridge.submit_order(
            ticker="005930",
            side="BUY",
            quantity=10,
            price=75_000.0,
            order_type="00",
        )
        assert res["status"] == "DRY_RUN"
        assert res["executed"] is False
        payload = res["payload"]
        assert payload["dry_run"] is True
        assert payload["environment"] == "VIRTUAL"
        assert payload["endpoint"] == "/uapi/domestic-stock/v1/trading/order-cash"
        assert payload["headers"]["tr_id"] == "VTTC0802U"
        assert payload["body"] == {
            "CANO": "50123456",
            "ACNT_PRDT_CD": "01",
            "PDNO": "005930",
            "ORD_DVSN": "00",
            "ORD_QTY": "10",
            "ORD_UNPR": "75000",
        }

        live_dry = KISOrderBridge(account_no="12345678-01", is_virtual=False, dry_run=True)
        sell_res = live_dry.submit_order(ticker="000660", side="SELL", quantity=5, price=185_000.0)
        assert sell_res["payload"]["headers"]["tr_id"] == "TTTC0801U"
        assert sell_res["executed"] is False

        unsafe_bridge = KISOrderBridge(account_no="12345678-01", is_virtual=False, dry_run=False)
        with pytest.raises(RuntimeError):
            unsafe_bridge.submit_order(ticker="005930", side="BUY", quantity=1, price=75_000.0)


# =====================================================================
# 4. Quant Panel Logic (Observed OHLC, Calibration, NAV Refresh, Zero Streamlit)
# =====================================================================


class TestQuantPanelLogicAndRegressions:
    def test_recover_model_probability_preserves_calibration(self) -> None:
        """Regression [P2]: preserve raw probability or invert confidence = |p - 0.5| * 2 exactly."""
        assert recover_model_probability({"probability": 0.73, "signal": "BUY", "confidence": 0.99}) == pytest.approx(0.73)
        assert recover_model_probability({"signal": "BUY", "confidence": 0.60}) == pytest.approx(0.80)
        assert recover_model_probability({"signal": "SELL", "confidence": 0.60}) == pytest.approx(0.20)
        assert recover_model_probability({"signal": "HOLD", "confidence": 0.80}) == pytest.approx(0.50)

    def test_observed_ohlc_used_outside_demo_mode_and_no_fabrication_when_missing(
        self, tmp_path: Path
    ) -> None:
        """Regression [P1]: real DB OHLC used when demo_mode=False; no random-walk fabrication."""
        mock_df = generate_mock_signals()
        ens_df, risk_df, price_map, name_map, source = compute_strategic_quant_tables(
            mock_df,
            demo_mode=False,
        )
        assert source == "observed_db"
        assert not ens_df.empty
        assert not risk_df.empty
        assert sum(risk_df["position_weight"]) == pytest.approx(1.0)

        # When DB & CSV are absent and demo_mode=False, must NOT fabricate synthetic OHLC
        empty_ens, empty_risk, _, _, missing_src = compute_strategic_quant_tables(
            mock_df,
            demo_mode=False,
            db_path=tmp_path / "nonexistent.db",
            csv_dir=tmp_path / "no_csv",
        )
        assert missing_src == "unavailable"
        assert empty_ens.empty
        assert empty_risk.empty

        # Explicit demo_mode=True generates synthetic OHLC even without DB or signals
        for bad_df in (None, pd.DataFrame(), pd.DataFrame({"unexpected_col": [1, 2]})):
            demo_ens, demo_risk, _, _, demo_src = compute_strategic_quant_tables(
                bad_df,
                demo_mode=True,
                db_path=tmp_path / "nonexistent.db",
            )
            assert demo_src == "demo_synthetic"
            assert not demo_ens.empty
            assert not demo_risk.empty

    def test_persistent_user_ledger_stays_empty_and_nav_refreshes_independently(
        self, tmp_path: Path
    ) -> None:
        """Regression [P1 & P2]: user DB stays empty on init/reset; daily NAV updates without trades."""
        user_db = tmp_path / "user_paper.db"
        with PaperTradingEngine(db_path=user_db) as user_eng:
            assert user_eng.get_trades().empty
            assert user_eng.get_positions().empty
            assert user_eng.get_nav_history().empty

            # Place one trade, then refresh NAV on two separate days with changing prices & benchmark
            user_eng.execute_buy("005930", quantity=10, price=70_000.0, name="삼성전자")
            nav_d1 = refresh_daily_nav(
                user_eng,
                market_prices={"005930": 72_000.0},
                benchmark_value=2525.0,
                date_str="2026-01-06",
            )
            nav_d2 = refresh_daily_nav(
                user_eng,
                market_prices={"005930": 75_000.0},
                benchmark_value=2550.0,
                date_str="2026-01-07",
            )
            assert nav_d2["nav"] > nav_d1["nav"]
            assert nav_d2["benchmark_value"] == pytest.approx(2550.0)
            assert len(user_eng.get_nav_history()) == 2

            # Reset keeps ledger genuinely empty
            user_eng.reset()
            assert user_eng.get_trades().empty
            assert user_eng.get_nav_history().empty

        # Demo seeding works cleanly on isolated :memory: ledger
        ens_df, risk_df, price_map, name_map, _ = compute_strategic_quant_tables(
            generate_mock_signals(), demo_mode=True
        )
        with PaperTradingEngine(db_path=":memory:") as demo_eng:
            seed_demo_paper_ledger(demo_eng, ens_df, risk_df, price_map, name_map)
            assert not demo_eng.get_nav_history().empty
            assert not demo_eng.get_trades().empty

    def test_strategic_quant_panel_imports_without_streamlit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Regression [CI]: importing strategic_quant_panel must succeed even if streamlit is absent."""
        import importlib
        import sys

        monkeypatch.setitem(sys.modules, "streamlit", None)
        sys.modules.pop("frontend.components.strategic_quant_panel", None)
        mod = importlib.import_module("frontend.components.strategic_quant_panel")
        assert hasattr(mod, "render_strategic_quant_panel")
