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
        def test_no_future_prices(self):
            from walk_forward import schedule
            from main import Analysis
            from unittest.mock import patch
            q = Analysis(train_end="2025-09-01")
            dates = pd.bdate_range(q.train_start, q.test_end, inclusive="left")
            prices = pd.DataFrame({"A": np.arange(len(dates)) + 1.}, index=dates)
            test_dates = dates[dates >= pd.Timestamp(q.test_start)]
            with patch("walk_forward.fit", side_effect=lambda q, p, s, metrics: p.sum().to_numpy()):
                first = schedule(q, prices, {}, test_dates)
                prices.loc["2025-10-01":] *= 100
                changed = schedule(q, prices, {}, test_dates)
            self.assertEqual(first[0][3][0], changed[0][3][0])
            feb = next(i for i, t in first.items() if t[0] == 4)
            self.assertEqual(str(test_dates[feb].date()), "2026-02-02")
            self.assertLess(first[feb][2], pd.Timestamp("2026-01-01"))
            self.assertNotEqual(first[feb][3][0], changed[feb][3][0])

        def test_walk_forward(self):
            for strategy in ("max_sharpe", "min_volatility", "max_return"):
                data = self.post("walk-forward", {"strategy": strategy})
                runs = data["runs"]
                for name, periods in (("Hold", 1), ("Monthly", 12), ("Quarterly", 4), ("Semiannual", 2)):
                    r = runs[name]
                    self.assertEqual(len(r["events"]), periods)
                    self.assertEqual(len(data["dates"]), len(r["values"]))
                    self.assertEqual(r["values"][:20], runs["Hold"]["values"][:20])
                    self.assertAlmostEqual(r["fees"], sum(e["fees"] for e in r["events"]))
                    for i, e in enumerate(r["events"]):
                        self.assertLess(e["train_last"], e["date"])
                        self.assertAlmostEqual(e["fees"], 9.99 * len(e["orders"]))
                        self.assertAlmostEqual(e["before"] - e["fees"], e["after"])
                        self.assertAlmostEqual(sum(o["change"] for o in e["orders"]),
                                               -e["fees"] if i else e["after"], places=5)
            self.post("walk-forward", {"investment": 10}, 400)
            self.post("walk-forward", {"test_end": "2040-01-01"}, 400)

        def test_integrated_schedules(self):
            q = {"investment":10000, "strategy":"max_return"}
            runs = self.post("walk-forward", q)["runs"]
            for name, expected in runs.items():
                result = self.post("analyze", dict(q, frequency=name))
                b = result["backtest"]
                self.assertEqual([d["value"] for d in b["portfolio_values"]], expected["values"])
                self.assertAlmostEqual(b["max_drawdown"],result["risk"]["max_drawdown"])
                self.assertAlmostEqual(sum(a["gain"] for a in b["attribution"].values())-b["transaction_cost"],b["profit_loss"])
                self.assertAlmostEqual(b["sharpe_ratio"],result["benchmark"]["summary"][0]["Sharpe"])
                self.assertAlmostEqual(sum(a["ending"] for a in b["attribution"].values()),b["final_value"])
            self.post("analyze",{"frequency":"unsupported"},422)

        def test_smart_rules(self):
            from smart import review
            from main import Analysis
            q=Analysis(tickers=["A","B","C"],min_holdings=2,max_holdings=3,
                       max_weight=0.8,max_sector_weight=0.7)
            sectors={"A":"Banks","B":"Banks","C":"Tech"}
            def check(old,target,fee=10,**overrides):
                return review(np.array(old,dtype=float),np.array(target),fee,
                              q.model_copy(update=overrides),list(sectors),sectors)
            old=[4000,2000,4000]
            after,delta,fees,info=check(old,[.41,.19,.40])
            self.assertEqual(fees,0)
            self.assertIn("Within",info["reason"])
            after,delta,fees,info=check(old,[.1,.2,.7])
            self.assertGreater(fees,0)
            self.assertAlmostEqual(after.sum()+fees,10000)
            self.assertLessEqual(abs(after/after.sum()-np.array(old)/10000).sum()/2,.2000001)
            self.assertTrue(all(abs(v)>=99.99999 for v in delta if abs(v)>1e-7))
            after,_,fees,info=check([4500,2600,2900],[.44,.26,.30])
            self.assertEqual(info["alerts"],["Banks"])
            self.assertLessEqual(after[:2].sum()/after.sum(),.7000001)
            after,_,fees,info=check([4500,2600,2900],[.44,.26,.30],min_trade=8000)
            self.assertEqual(info["remaining"],["Banks"])
            self.assertEqual(fees,0)
            self.assertEqual(check(old,[.35,.25,.4],fee_penalty=100)[2],0)
            self.assertGreater(check(old,[.35,.25,.4],fee_penalty=0)[2],0)
            self.post("analyze",{"frequency":"Smart","turnover_limit":0},422)

        def test_walk_accounting(self):
            from walk_forward import simulate
            dates = pd.bdate_range("2025-01-01", periods=4)
            test = pd.DataFrame({"A": [10, 20, 20, 20], "B": [10, 10, 10, 20]}, index=dates)
            targets = {i: (i, dates[0], dates[0], np.array(w)) for i, w in
                       enumerate(([1., 0.], [0., 1.], [0., 1.]))}
            r = simulate(test, targets, 1, 100, 1)
            self.assertEqual(r["values"], [99, 196, 196, 392])
            self.assertEqual(r["fees"], 3)
            self.assertEqual(r["turnover"], 1)
            self.assertEqual(simulate(test, targets, 0, 100, 0)["values"][-1], 200)

        def post(self, path, data=None, status=200):
            response = client.post("/" + path, json=data or {})
            self.assertEqual(response.status_code, status, response.text[:300])
            return response.json()

        def test_routes(self):
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(len(client.get("/openapi.json").json()["paths"]), 9)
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
