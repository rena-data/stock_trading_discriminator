"""SQLite Paper Trading Track Record & KIS OpenAPI Order Bridge.

Provides:
1. ``PaperTradingEngine``: SQLite-backed ledger tracking virtual cash, open positions
   (including allocated acquisition commissions), trade executions (with realistic Korean
   equity fees, sell tax, and slippage), daily NAV curve, and benchmark alpha vs KOSPI.
   All balance-checking mutations execute inside ``BEGIN IMMEDIATE`` write-locked
   transactions to prevent concurrent double-spend or oversell races across connections.
2. ``KISOrderBridge``: Auditable Korea Investment & Securities (KIS) OpenAPI
   order payload generator with safe ``dry_run=True`` default preventing accidental
   live money execution.
"""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import pandas as pd


@dataclass(frozen=True)
class PaperTradingConfig:
    """Execution cost and account defaults for paper trading."""

    initial_cash: float = 10_000_000.0
    commission_rate: float = 0.00015  # 0.015% KRX broker commission
    sell_tax_rate: float = 0.0018     # 0.18% KOSPI/KOSDAQ securities transaction tax
    slippage_rate: float = 0.0005     # 0.05% market impact / slippage
    benchmark_name: str = "KOSPI"
    benchmark_start: float = 2500.0


class PaperTradingEngine:
    """SQLite-persisted paper trading portfolio and benchmark alpha ledger."""

    def __init__(
        self,
        db_path: str | Path = "data/paper_trading.db",
        config: PaperTradingConfig | None = None,
    ) -> None:
        self.config = config or PaperTradingConfig()
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None enables explicit BEGIN IMMEDIATE write-locked transactions
        self._conn = sqlite3.connect(
            self.db_path,
            timeout=30.0,
            isolation_level=None,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA busy_timeout = 30000")
        if self.db_path != ":memory:":
            self._conn.execute("PRAGMA journal_mode = WAL")
        self._init_schema()
        self._ensure_account_initialized()

    def __enter__(self) -> PaperTradingEngine:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    @contextmanager
    def _write_transaction(self) -> Iterator[sqlite3.Connection]:
        """Serialize read-validate-write mutations across connections via BEGIN IMMEDIATE."""
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield self._conn
            self._conn.execute("COMMIT")
        except Exception:
            if self._conn.in_transaction:
                self._conn.execute("ROLLBACK")
            raise

    def _init_schema(self) -> None:
        with self._write_transaction() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS account_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    initial_cash REAL NOT NULL,
                    cash REAL NOT NULL,
                    benchmark_name TEXT NOT NULL,
                    benchmark_start REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS positions (
                    ticker TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    avg_price REAL NOT NULL,
                    buy_fee REAL NOT NULL DEFAULT 0.0,
                    stop_loss REAL,
                    take_profit REAL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            # Backwards-compatible migration for existing SQLite files without buy_fee
            cols = {
                row["name"] for row in conn.execute("PRAGMA table_info(positions)").fetchall()
            }
            if "buy_fee" not in cols:
                conn.execute("ALTER TABLE positions ADD COLUMN buy_fee REAL NOT NULL DEFAULT 0.0")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    name TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    exec_price REAL NOT NULL,
                    fee REAL NOT NULL,
                    tax REAL NOT NULL,
                    slippage REAL NOT NULL,
                    net_amount REAL NOT NULL,
                    realized_pnl REAL NOT NULL,
                    reason TEXT NOT NULL,
                    ensemble_score REAL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS nav_history (
                    date TEXT PRIMARY KEY,
                    cash REAL NOT NULL,
                    positions_value REAL NOT NULL,
                    nav REAL NOT NULL,
                    benchmark_value REAL NOT NULL,
                    portfolio_return_pct REAL NOT NULL,
                    benchmark_return_pct REAL NOT NULL,
                    alpha_pct REAL NOT NULL
                )
                """
            )

    def _ensure_account_initialized(self) -> None:
        with self._write_transaction() as conn:
            row = conn.execute("SELECT id FROM account_state WHERE id = 1").fetchone()
            if row is None:
                now = self._now_iso()
                conn.execute(
                    """
                    INSERT INTO account_state
                        (id, initial_cash, cash, benchmark_name, benchmark_start, created_at, updated_at)
                    VALUES (1, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        float(self.config.initial_cash),
                        float(self.config.initial_cash),
                        str(self.config.benchmark_name),
                        float(self.config.benchmark_start),
                        now,
                        now,
                    ),
                )

    def reset(
        self,
        initial_cash: float | None = None,
        benchmark_name: str | None = None,
        benchmark_start: float | None = None,
    ) -> None:
        """Reset all positions, trades, NAV history, and cash balance."""
        cash_val = float(initial_cash if initial_cash is not None else self.config.initial_cash)
        bench_name = str(benchmark_name or self.config.benchmark_name)
        bench_start = float(
            benchmark_start if benchmark_start is not None else self.config.benchmark_start
        )
        if cash_val <= 0.0:
            raise ValueError("initial_cash must be positive.")
        if bench_start <= 0.0:
            raise ValueError("benchmark_start must be positive.")

        now = self._now_iso()
        with self._write_transaction() as conn:
            conn.execute("DELETE FROM positions")
            conn.execute("DELETE FROM trades")
            conn.execute("DELETE FROM nav_history")
            conn.execute("DELETE FROM account_state")
            conn.execute(
                """
                INSERT INTO account_state
                    (id, initial_cash, cash, benchmark_name, benchmark_start, created_at, updated_at)
                VALUES (1, ?, ?, ?, ?, ?, ?)
                """,
                (cash_val, cash_val, bench_name, bench_start, now, now),
            )

    def get_account_state(self) -> dict[str, Any]:
        row = self._conn.execute("SELECT * FROM account_state WHERE id = 1").fetchone()
        return dict(row)

    def get_cash(self) -> float:
        return float(self.get_account_state()["cash"])

    def get_positions(self) -> pd.DataFrame:
        df = pd.read_sql_query(
            "SELECT ticker, name, quantity, avg_price, buy_fee, stop_loss, take_profit, updated_at "
            "FROM positions ORDER BY ticker ASC",
            self._conn,
        )
        return df

    def get_trades(self, limit: int = 200) -> pd.DataFrame:
        df = pd.read_sql_query(
            "SELECT id, timestamp, ticker, name, side, quantity, price, exec_price, "
            "fee, tax, slippage, net_amount, realized_pnl, reason, ensemble_score "
            "FROM trades ORDER BY id DESC LIMIT ?",
            self._conn,
            params=(int(limit),),
        )
        return df

    def get_nav_history(self) -> pd.DataFrame:
        df = pd.read_sql_query(
            "SELECT date, cash, positions_value, nav, benchmark_value, "
            "portfolio_return_pct, benchmark_return_pct, alpha_pct "
            "FROM nav_history ORDER BY date ASC",
            self._conn,
        )
        return df

    def execute_buy(
        self,
        ticker: str,
        quantity: int,
        price: float,
        name: str = "",
        stop_loss: float | None = None,
        take_profit: float | None = None,
        reason: str = "ensemble_buy",
        ensemble_score: float | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Execute a paper BUY order atomically under a BEGIN IMMEDIATE write lock."""
        qty = int(quantity)
        px = float(price)
        if not ticker:
            raise ValueError("ticker must be non-empty.")
        if qty <= 0:
            raise ValueError("quantity must be a positive integer.")
        if px <= 0.0:
            raise ValueError("price must be positive.")

        exec_price = px * (1.0 + self.config.slippage_rate)
        gross_cost = exec_price * qty
        slippage_cost = (exec_price - px) * qty
        fee = gross_cost * self.config.commission_rate
        total_outflow = gross_cost + fee
        ts = timestamp or self._now_iso()
        stock_name = str(name or ticker)

        with self._write_transaction() as conn:
            state_row = conn.execute("SELECT cash FROM account_state WHERE id = 1").fetchone()
            cash = float(state_row["cash"])
            if total_outflow > cash + 1e-6:
                raise ValueError(
                    f"Insufficient cash for BUY {ticker}: required {total_outflow:,.0f} > available {cash:,.0f}."
                )

            existing = conn.execute(
                "SELECT quantity, avg_price, buy_fee, stop_loss, take_profit FROM positions WHERE ticker = ?",
                (ticker,),
            ).fetchone()

            if existing is None:
                new_qty = qty
                new_avg = exec_price
                new_buy_fee = fee
                conn.execute(
                    """
                    INSERT INTO positions
                        (ticker, name, quantity, avg_price, buy_fee, stop_loss, take_profit, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ticker, stock_name, new_qty, new_avg, new_buy_fee, stop_loss, take_profit, ts),
                )
            else:
                prev_qty = int(existing["quantity"])
                prev_avg = float(existing["avg_price"])
                prev_buy_fee = float(existing["buy_fee"])
                new_qty = prev_qty + qty
                new_avg = ((prev_qty * prev_avg) + (qty * exec_price)) / new_qty
                new_buy_fee = prev_buy_fee + fee
                sl_val = stop_loss if stop_loss is not None else existing["stop_loss"]
                tp_val = take_profit if take_profit is not None else existing["take_profit"]
                conn.execute(
                    """
                    UPDATE positions
                    SET name = ?, quantity = ?, avg_price = ?, buy_fee = ?,
                        stop_loss = ?, take_profit = ?, updated_at = ?
                    WHERE ticker = ?
                    """,
                    (stock_name, new_qty, new_avg, new_buy_fee, sl_val, tp_val, ts, ticker),
                )

            new_cash = cash - total_outflow
            conn.execute(
                "UPDATE account_state SET cash = ?, updated_at = ? WHERE id = 1",
                (new_cash, ts),
            )
            cursor = conn.execute(
                """
                INSERT INTO trades (
                    timestamp, ticker, name, side, quantity, price, exec_price,
                    fee, tax, slippage, net_amount, realized_pnl, reason, ensemble_score
                ) VALUES (?, ?, ?, 'BUY', ?, ?, ?, ?, 0.0, ?, ?, 0.0, ?, ?)
                """,
                (
                    ts,
                    ticker,
                    stock_name,
                    qty,
                    px,
                    exec_price,
                    fee,
                    slippage_cost,
                    -total_outflow,
                    reason,
                    ensemble_score,
                ),
            )
            trade_id = cursor.lastrowid

        return {
            "trade_id": trade_id,
            "timestamp": ts,
            "ticker": ticker,
            "name": stock_name,
            "side": "BUY",
            "quantity": qty,
            "price": px,
            "exec_price": exec_price,
            "fee": fee,
            "tax": 0.0,
            "slippage": slippage_cost,
            "net_amount": -total_outflow,
            "realized_pnl": 0.0,
            "cash_after": new_cash,
        }

    def execute_sell(
        self,
        ticker: str,
        quantity: int,
        price: float,
        reason: str = "ensemble_sell",
        ensemble_score: float | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Execute a paper SELL order atomically, including pro-rata buy fees in realized PnL."""
        qty = int(quantity)
        px = float(price)
        if not ticker:
            raise ValueError("ticker must be non-empty.")
        if qty <= 0:
            raise ValueError("quantity must be a positive integer.")
        if px <= 0.0:
            raise ValueError("price must be positive.")

        exec_price = px * (1.0 - self.config.slippage_rate)
        gross_proceeds = exec_price * qty
        slippage_cost = (px - exec_price) * qty
        fee = gross_proceeds * self.config.commission_rate
        tax = gross_proceeds * self.config.sell_tax_rate
        net_proceeds = gross_proceeds - fee - tax
        ts = timestamp or self._now_iso()

        with self._write_transaction() as conn:
            existing = conn.execute(
                "SELECT name, quantity, avg_price, buy_fee FROM positions WHERE ticker = ?",
                (ticker,),
            ).fetchone()
            if existing is None or int(existing["quantity"]) < qty:
                held = 0 if existing is None else int(existing["quantity"])
                raise ValueError(
                    f"Insufficient position for SELL {ticker}: requested {qty} > held {held}."
                )

            held_qty = int(existing["quantity"])
            avg_cost = float(existing["avg_price"])
            held_buy_fee = float(existing["buy_fee"])
            allocated_buy_fee = held_buy_fee * (qty / held_qty)
            remaining_buy_fee = max(0.0, held_buy_fee - allocated_buy_fee)

            # Realized PnL accounts for both allocated acquisition commission and sell fee/tax
            realized_pnl = net_proceeds - (avg_cost * qty + allocated_buy_fee)
            stock_name = str(existing["name"])
            remaining_qty = held_qty - qty

            state_row = conn.execute("SELECT cash FROM account_state WHERE id = 1").fetchone()
            new_cash = float(state_row["cash"]) + net_proceeds

            if remaining_qty == 0:
                conn.execute("DELETE FROM positions WHERE ticker = ?", (ticker,))
            else:
                conn.execute(
                    "UPDATE positions SET quantity = ?, buy_fee = ?, updated_at = ? WHERE ticker = ?",
                    (remaining_qty, remaining_buy_fee, ts, ticker),
                )

            conn.execute(
                "UPDATE account_state SET cash = ?, updated_at = ? WHERE id = 1",
                (new_cash, ts),
            )
            cursor = conn.execute(
                """
                INSERT INTO trades (
                    timestamp, ticker, name, side, quantity, price, exec_price,
                    fee, tax, slippage, net_amount, realized_pnl, reason, ensemble_score
                ) VALUES (?, ?, ?, 'SELL', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ts,
                    ticker,
                    stock_name,
                    qty,
                    px,
                    exec_price,
                    fee,
                    tax,
                    slippage_cost,
                    net_proceeds,
                    realized_pnl,
                    reason,
                    ensemble_score,
                ),
            )
            trade_id = cursor.lastrowid

        return {
            "trade_id": trade_id,
            "timestamp": ts,
            "ticker": ticker,
            "name": stock_name,
            "side": "SELL",
            "quantity": qty,
            "price": px,
            "exec_price": exec_price,
            "fee": fee,
            "allocated_buy_fee": allocated_buy_fee,
            "tax": tax,
            "slippage": slippage_cost,
            "net_amount": net_proceeds,
            "realized_pnl": realized_pnl,
            "cash_after": new_cash,
        }

    def record_daily_nav(
        self,
        date_str: str,
        market_prices: dict[str, float],
        benchmark_value: float,
    ) -> dict[str, Any]:
        """Mark portfolio to market on date_str and persist NAV & benchmark alpha."""
        if float(benchmark_value) <= 0.0:
            raise ValueError("benchmark_value must be positive.")

        with self._write_transaction() as conn:
            state = dict(conn.execute("SELECT * FROM account_state WHERE id = 1").fetchone())
            cash = float(state["cash"])
            initial_cash = float(state["initial_cash"])
            bench_start = float(state["benchmark_start"])

            pos_rows = conn.execute("SELECT ticker, quantity, avg_price FROM positions").fetchall()
            positions_value = 0.0
            for row in pos_rows:
                ticker = str(row["ticker"])
                mark_price = float(market_prices.get(ticker, row["avg_price"]))
                positions_value += int(row["quantity"]) * mark_price

            nav = cash + positions_value
            portfolio_ret_pct = ((nav / initial_cash) - 1.0) * 100.0
            bench_ret_pct = ((float(benchmark_value) / bench_start) - 1.0) * 100.0
            alpha_pct = portfolio_ret_pct - bench_ret_pct

            conn.execute(
                """
                INSERT INTO nav_history (
                    date, cash, positions_value, nav, benchmark_value,
                    portfolio_return_pct, benchmark_return_pct, alpha_pct
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    cash = excluded.cash,
                    positions_value = excluded.positions_value,
                    nav = excluded.nav,
                    benchmark_value = excluded.benchmark_value,
                    portfolio_return_pct = excluded.portfolio_return_pct,
                    benchmark_return_pct = excluded.benchmark_return_pct,
                    alpha_pct = excluded.alpha_pct
                """,
                (
                    str(date_str),
                    cash,
                    positions_value,
                    nav,
                    float(benchmark_value),
                    portfolio_ret_pct,
                    bench_ret_pct,
                    alpha_pct,
                ),
            )

        return {
            "date": str(date_str),
            "cash": cash,
            "positions_value": positions_value,
            "nav": nav,
            "benchmark_value": float(benchmark_value),
            "portfolio_return_pct": portfolio_ret_pct,
            "benchmark_return_pct": bench_ret_pct,
            "alpha_pct": alpha_pct,
        }

    def get_performance_summary(
        self,
        market_prices: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Return aggregate portfolio metrics, PnL, win rate, and latest benchmark alpha."""
        state = self.get_account_state()
        cash = float(state["cash"])
        initial_cash = float(state["initial_cash"])
        prices = market_prices or {}

        positions = self.get_positions()
        positions_value = 0.0
        cost_basis = 0.0
        for _, row in positions.iterrows():
            qty = int(row["quantity"])
            avg_px = float(row["avg_price"])
            buy_fee = float(row["buy_fee"])
            mark_px = float(prices.get(str(row["ticker"]), avg_px))
            positions_value += qty * mark_px
            cost_basis += qty * avg_px + buy_fee

        total_nav = cash + positions_value
        total_return_pct = ((total_nav / initial_cash) - 1.0) * 100.0
        unrealized_pnl = positions_value - cost_basis

        trades = self.get_trades(limit=10_000)
        sells = trades[trades["side"] == "SELL"] if not trades.empty else pd.DataFrame()
        realized_pnl = float(sells["realized_pnl"].sum()) if not sells.empty else 0.0
        win_count = int((sells["realized_pnl"] > 0.0).sum()) if not sells.empty else 0
        win_rate_pct = (win_count / len(sells) * 100.0) if len(sells) > 0 else 0.0

        nav_df = self.get_nav_history()
        if not nav_df.empty:
            bench_ret_pct = float(nav_df["benchmark_return_pct"].iloc[-1])
            alpha_pct = total_return_pct - bench_ret_pct
        else:
            bench_ret_pct = 0.0
            alpha_pct = total_return_pct

        return {
            "initial_cash": initial_cash,
            "cash": cash,
            "positions_value": positions_value,
            "total_nav": total_nav,
            "total_return_pct": total_return_pct,
            "benchmark_name": str(state["benchmark_name"]),
            "benchmark_return_pct": bench_ret_pct,
            "alpha_pct": alpha_pct,
            "realized_pnl": realized_pnl,
            "unrealized_pnl": unrealized_pnl,
            "total_trades": int(len(trades)),
            "closed_trades": int(len(sells)),
            "win_rate_pct": win_rate_pct,
            "open_positions_count": int(len(positions)),
        }


class KISOrderBridge:
    """Korea Investment & Securities (KIS) OpenAPI order bridge with safe dry_run mode.

    Defaults to ``dry_run=True`` and ``is_virtual=True`` so callers can inspect and
    audit exact KIS OpenAPI payloads without ever risking live order transmission.
    """

    ORDER_ENDPOINT = "/uapi/domestic-stock/v1/trading/order-cash"
    TR_IDS = {
        (True, "BUY"): "VTTC0802U",   # 모의투자 현금 매수
        (True, "SELL"): "VTTC0801U",  # 모의투자 현금 매도
        (False, "BUY"): "TTTC0802U",  # 실전투자 현금 매수
        (False, "SELL"): "TTTC0801U", # 실전투자 현금 매도
    }

    def __init__(
        self,
        account_no: str = "50123456-01",
        app_key: str = "",
        app_secret: str = "",
        is_virtual: bool = True,
        dry_run: bool = True,
    ) -> None:
        self.account_no = account_no
        self.app_key = app_key
        self.app_secret = app_secret
        self.is_virtual = bool(is_virtual)
        self.dry_run = bool(dry_run)

    def _split_account(self) -> tuple[str, str]:
        cleaned = self.account_no.replace("-", "").strip()
        if len(cleaned) < 10:
            raise ValueError(
                f"Invalid KIS account_no {self.account_no!r}; expected 8-digit CANO + 2-digit product code."
            )
        return cleaned[:8], cleaned[8:10]

    def build_order_payload(
        self,
        ticker: str,
        side: str,
        quantity: int,
        price: float,
        order_type: str = "00",
    ) -> dict[str, Any]:
        """Build an auditable KIS OpenAPI cash order payload."""
        norm_side = str(side).upper().strip()
        if norm_side not in {"BUY", "SELL"}:
            raise ValueError(f"Unsupported side {side!r}. Expected 'BUY' or 'SELL'.")

        clean_ticker = str(ticker).strip()
        if not clean_ticker:
            raise ValueError("ticker must be non-empty.")

        qty = int(quantity)
        if qty <= 0:
            raise ValueError("quantity must be a positive integer.")

        px = float(price)
        if px < 0.0:
            raise ValueError("price must be non-negative.")
        if order_type == "00" and px <= 0.0:
            raise ValueError("Limit order ('00') requires price > 0.")

        cano, acnt_prdt_cd = self._split_account()
        tr_id = self.TR_IDS[(self.is_virtual, norm_side)]
        base_url = (
            "https://openapivts.koreainvestment.com:29443"
            if self.is_virtual
            else "https://openapi.koreainvestment.com:9443"
        )

        return {
            "audit_id": f"KIS-{uuid.uuid4().hex[:12].upper()}",
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "dry_run": self.dry_run,
            "environment": "VIRTUAL" if self.is_virtual else "LIVE",
            "method": "POST",
            "url": f"{base_url}{self.ORDER_ENDPOINT}",
            "endpoint": self.ORDER_ENDPOINT,
            "headers": {
                "content-type": "application/json; charset=utf-8",
                "tr_id": tr_id,
                "custtype": "P",
                "appkey_configured": bool(self.app_key),
            },
            "body": {
                "CANO": cano,
                "ACNT_PRDT_CD": acnt_prdt_cd,
                "PDNO": clean_ticker,
                "ORD_DVSN": str(order_type),
                "ORD_QTY": str(qty),
                "ORD_UNPR": str(int(round(px))) if str(order_type) == "00" else "0",
            },
        }

    def submit_order(
        self,
        ticker: str,
        side: str,
        quantity: int,
        price: float,
        order_type: str = "00",
    ) -> dict[str, Any]:
        """Submit order in safe dry_run mode; blocks accidental live execution."""
        payload = self.build_order_payload(
            ticker=ticker,
            side=side,
            quantity=quantity,
            price=price,
            order_type=order_type,
        )
        if self.dry_run:
            return {
                "status": "DRY_RUN",
                "executed": False,
                "payload": payload,
                "message": (
                    f"[DRY-RUN] {payload['environment']} {side.upper()} {ticker} "
                    f"{quantity}주 @ {int(round(price)):,}원 (TR_ID={payload['headers']['tr_id']})"
                ),
            }

        if not self.app_key or not self.app_secret:
            raise RuntimeError(
                "Live KIS order submission requires configured app_key and app_secret."
            )
        raise RuntimeError(
            "Direct live order transmission is disabled in this environment. "
            "Keep dry_run=True for auditable payload generation."
        )
