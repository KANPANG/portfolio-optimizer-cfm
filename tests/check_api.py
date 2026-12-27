"""Run as a separate process. Only the data provider is simulated."""

import sys
import types
import unittest
from collections import Counter
import numpy as np
import pandas as pd

calls = Counter()


class Ticker:
    def __init__(self, symbol):
        self.symbol = symbol
        self.history_metadata = {"currency": "CAD" if symbol.endswith(".TO") else "USD"}

    def history(self, start, end, auto_adjust):
        calls[self.symbol, start, end] += 1
        dates = pd.bdate_range(start, end, inclusive="left")
        if self.symbol == "EMPTY":
            return pd.DataFrame()
        seed = sum((i + 1) * ord(c) for i, c in enumerate(self.symbol))
        rng = np.random.default_rng(seed + int(start[:4]))
        close = 100 * np.exp(rng.normal(0.0006, 0.012, len(dates)).cumsum())
        if self.symbol == "CAD=X":
            close = 1.35
        return pd.DataFrame({"Close": close, "Volume": 500000}, index=dates)

    def get_info(self):
        from main import UNIVERSE

        return {"sector": "Group" + str(UNIVERSE.index(self.symbol) % 6)}


if __name__ == "__main__":
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    from fastapi.testclient import TestClient

    sys.modules["yfinance"] = types.SimpleNamespace(Ticker=Ticker)
    from main import app, UNIVERSE

    client = TestClient(app)

    class Api(unittest.TestCase):
        def post(self, path, data=None, status=200):
            response = client.post("/" + path, json=data or {})
            self.assertEqual(response.status_code, status, response.text[:300])
            return response.json()

        def test_routes(self):
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(len(client.get("/openapi.json").json()["paths"]), 8)
            for part in ("risk", "benchmark", "frontier", "backtest"):
                self.assertIn(part, self.post(part))

        def test_screen(self):
            a, b = self.post("screen", {"tickers": ["aapl", "EMPTY"]})
            self.assertTrue(a["eligible"])
            self.assertFalse(b["eligible"])

        def test_legacy(self):
            r = self.post("optimize")
            self.assertAlmostEqual(
                sum(a["amount"] for a in r["allocation"].values()), 10000
            )

        def test_invalid(self):
            self.post("analyze", {"train_end": "2025-11-01"}, 422)
            self.post("analyze", {"max_holdings": 8}, 422)
            self.post("optimize", {"tickers": ["aapl", "AAPL"]}, 422)
            self.post("backtest", {"tickers": ["EMPTY"] + UNIVERSE[:9]}, 400)

        def test_full(self):
            for strategy in ("max_return", "max_sharpe", "min_volatility"):
                calls.clear()
                r = self.post("analyze", {"strategy": strategy})
                self.assertEqual(max(calls.values()), 1)
                b = r["backtest"]
                self.assertTrue(10 <= b["holdings"] <= 20)
                self.assertAlmostEqual(
                    b["costs"]["total_invested"] + b["transaction_cost"], 1e6
                )
                self.assertEqual(len(r["frontier"]), 50, r.get("frontier_warning"))
                self.assertEqual(len(r["benchmark"]["summary"]), 4)
                self.assertAlmostEqual(
                    r["benchmark"]["summary"][0]["Return (%)"], 100 * b["total_return"]
                )
                self.assertEqual(set(r["frontier"][0]["weights"]), set(b["sectors"]))
                self.assertEqual(len(r["risk"]["correlation_matrix"]), b["holdings"])
                self.assertAlmostEqual(r["risk"]["max_drawdown"], b["max_drawdown"])
                self.assertGreaterEqual(r["risk"]["cvar"], r["risk"]["var"])
                self.assertTrue(
                    all(
                        abs(sum(p["weights"].values()) - 1) < 1e-6
                        for p in r["frontier"]
                    )
                )

        def test_twenty(self):
            r = self.post("backtest", {"max_weight": 0.05})
            self.assertEqual(r["backtest"]["holdings"], 20)
            self.post("backtest", {"max_weight": 0.049}, 422)

    unittest.main(verbosity=2)
