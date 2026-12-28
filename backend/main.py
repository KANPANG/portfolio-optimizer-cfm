import math
import logging
from datetime import date
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
import re
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

from walk_forward import compare_schedules, engine
from backtesting import run_backtest
from benchmark import compare_benchmarks
from efficient_frontier import calculate_efficient_frontier
from market_data import get_stock_prices
from optimizer import optimize_portfolio
from risk_analysis import analyze_risk
from screening import screen_stocks
from sector_data import get_sector_map
from transaction_costs import calculate_transaction_costs

app = FastAPI(
    title="Portfolio Optimizer API",
    version="2.0.0",
    description="CAD. End dates exclusive. Use /analyze for one dashboard request.",
)
UNIVERSE = (
    "AAPL MSFT NVDA AMD AVGO SHOP.TO RY.TO TD.TO BMO.TO BNS.TO JPM GS "
    "GOOGL META NFLX AMZN WMT COST MCD KO ENB.TO CNQ.TO SU.TO XOM "
    "JNJ PFE UNH CAT UPS CNR.TO"
).split()
Strategy = Literal["max_return", "min_volatility", "max_sharpe"]


class Symbols(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, validate_default=True
    )
    tickers: list[str] = Field(default=UNIVERSE, min_length=1, max_length=30)

    @field_validator("tickers")
    @classmethod
    def clean(cls, values):
        symbols = [s.strip().upper() for s in values]
        if len(set(symbols)) != len(symbols) or any(
            not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,19}", s) for s in symbols
        ):
            raise ValueError("Check for duplicate or empty symbols.")
        return symbols


class Window(Symbols):
    start_date: date = date(2024, 1, 1)
    end_date: date = date(2026, 1, 1)

    @model_validator(mode="after")
    def dates(self):
        if self.start_date >= self.end_date:
            raise ValueError("Start must precede end.")
        return self


class PortfolioRequest(Window):
    tickers: list[str] = Field(
        default=["AAPL", "MSFT", "NVDA", "RY.TO", "TD.TO"], min_length=2, max_length=30
    )
    investment: float = Field(10000, gt=0)
    strategy: Strategy = "max_sharpe"
    max_weight: float = Field(0.40, gt=0, le=1)
    risk_free_rate: float = Field(0.03, ge=0, le=1)
    max_sector_weight: float | None = Field(None, gt=0, le=1)
    min_holdings: int | None = Field(None, ge=1, le=30)
    max_holdings: int | None = Field(None, ge=1, le=30)
    min_weight: float | None = Field(None, ge=0.0001, le=1)
    fee_per_trade: float = Field(0, ge=0)


class Analysis(Symbols):
    frequency: Literal["Hold", "Monthly", "Quarterly", "Semiannual", "Smart"] = "Hold"
    drift_threshold: float = Field(0.03, ge=0, le=1)
    min_trade: float = Field(100, ge=0, le=1e12)
    turnover_limit: float = Field(0.20, gt=0, le=1)
    fee_penalty: float = Field(1, ge=0, le=100)
    train_start: date = date(2023, 10, 1)
    train_end: date = date(2025, 10, 1)
    test_start: date = date(2025, 10, 1)
    test_end: date = date(2026, 10, 1)
    investment: float = Field(1000000, gt=0)
    strategy: Strategy = "max_sharpe"
    max_weight: float = Field(0.15, gt=0, le=1)
    max_sector_weight: float = Field(0.40, gt=0, le=1)
    min_holdings: int = Field(10, ge=1, le=30)
    max_holdings: int = Field(20, ge=1, le=30)
    min_weight: float = Field(0.01, ge=0.0001, le=1)
    risk_free_rate: float = Field(0.03, ge=0, le=1)
    fee_per_trade: float = Field(9.99, ge=0)
    confidence: float = Field(0.95, gt=0, lt=1)
    num_points: int = Field(50, ge=2, le=150)

    @model_validator(mode="after")
    def check(self):
        if not self.train_start < self.train_end <= self.test_start < self.test_end:
            raise ValueError("Training and test dates overlap or are reversed.")
        n = min(self.max_holdings, len(self.tickers))
        if (
            n < self.min_holdings
            or self.min_weight > self.max_weight
            or n * self.max_weight < 1 - 1e-10
            or self.min_holdings * self.min_weight > 1 + 1e-10
        ):
            raise ValueError("Check holdings and allocation limits.")
        return self


def clean(x):
    """Convert tabular outputs to JSON. Undefined statistics become null."""
    if isinstance(x, pd.DataFrame):
        if isinstance(x.index, pd.DatetimeIndex):
            x = x.copy()
            x.insert(0, "date", x.index.strftime("%Y-%m-%d"))
        return clean(x.to_dict("records"))
    if isinstance(x, pd.Series):
        return clean(x.to_frame("value"))
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (tuple, list)):
        return [clean(v) for v in x]
    if isinstance(x, np.generic):
        return clean(x.item())
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def respond(fn, *args):
    try:
        return clean(fn(*args))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        logging.exception("Analysis failed")
        raise HTTPException(
            500, "Check market data and solver logs in Terminal."
        ) from exc


@app.get("/")
def home():
    return {"message": "Portfolio Optimizer API is running", "status": "success"}


@app.post("/screen")
def screen(request: Window):
    return respond(
        screen_stocks, request.tickers, str(request.start_date), str(request.end_date)
    )


def optimize_one(q):
    sectors = get_sector_map(q.tickers) if q.max_sector_weight is not None else None
    prices = get_stock_prices(q.tickers, str(q.start_date), str(q.end_date))
    minimum = q.min_holdings or (1 if q.min_weight is not None else None)
    r = optimize_portfolio(
        prices,
        q.strategy,
        q.max_weight,
        q.risk_free_rate,
        sectors,
        q.max_sector_weight,
        minimum,
        q.max_holdings,
        q.min_weight or 0.01,
    )
    costs = calculate_transaction_costs(r["weights"], q.investment, q.fee_per_trade)
    return dict(
        strategy=q.strategy,
        currency="CAD",
        investment=q.investment,
        annual_return=round(r["annual_return"] * 100, 4),
        volatility=round(r["volatility"] * 100, 4),
        sharpe_ratio=r["sharpe_ratio"],
        sector_weights_pct={k: v * 100 for k, v in r["sector_weights"].items()},
        transaction_cost=costs["total_transaction_cost"],
        allocation={
            t: dict(
                weight=round(w * 100, 4),
                amount=costs["allocation"].get(t, {}).get("investment_amount", 0),
            )
            for t, w in r["weights"].items()
        },
    )


@app.post("/optimize")
def optimize(request: PortfolioRequest):
    return respond(optimize_one, request)


def analyze_run(q, part):
    args = q.model_dump(
        mode="json",
        exclude={
            "num_points",
            "confidence",
            "frequency",
            "drift_threshold",
            "min_trade",
            "turnover_limit",
            "fee_penalty",
        },
    )
    r = run_backtest(**args, training_only=True) if part == "frontier" else engine(q)
    answer = {
        "currency": "CAD",
        "parameters": q.model_dump(mode="json"),
        "units": "Rates and weights are fractions except columns marked (%).",
    }
    if part in ("backtest", "analyze"):
        answer["backtest"] = {
            k: v for k, v in r.items() if k not in ("training_prices", "testing_prices")
        }
    if part in ("benchmark", "risk", "analyze"):
        b = compare_benchmarks(
            r,
            r["testing_prices"],
            args["test_start"],
            args["test_end"],
            q.risk_free_rate,
            q.fee_per_trade,
        )
        if part != "risk":
            answer["benchmark"] = {
                "summary": b["summary"].rename_axis("name").reset_index(),
                "values": b["portfolio_values"],
            }
        if part != "benchmark":
            risk = analyze_risk(
                r["portfolio_values"],
                b["portfolio_values"]["S&P 500 (VFV)"],
                r["testing_prices"],
                q.investment,
                q.risk_free_rate,
                q.confidence,
            )
            risk["correlation_matrix"] = risk["correlation_matrix"].to_dict()
            answer["risk"] = risk
    if part in ("frontier", "analyze"):
        try:
            answer["frontier"] = calculate_efficient_frontier(
                r["training_prices"],
                r["sectors"],
                q.max_weight,
                q.min_weight,
                q.max_sector_weight,
                q.risk_free_rate,
                q.num_points,
            )
        except (ValueError, RuntimeError) as exc:
            if part == "frontier":
                raise
            answer.update(frontier=[], frontier_warning=str(exc))
    return answer


def register(part):
    def endpoint(request: Analysis):
        return respond(analyze_run, request, part)

    app.post("/" + part, name=part, operation_id=part)(endpoint)


for route in ("backtest", "benchmark", "risk", "frontier", "analyze"):
    register(route)


@app.post("/walk-forward")
def walk_forward(request: Analysis):
    return respond(compare_schedules, request)
