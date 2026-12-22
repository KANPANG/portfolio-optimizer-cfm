from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from typing import Literal
from datetime import date

from market_data import get_stock_prices
from optimizer import optimize_portfolio


app = FastAPI(
    title="Portfolio Optimizer API",
    description="Portfolio optimization and financial analytics",
    version="1.0.0"
)


# Allow local frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


class PortfolioRequest(BaseModel):

    tickers: list[str] = Field(
        default=["AAPL", "MSFT", "NVDA", "RY.TO", "TD.TO"],
        min_length=2,
        max_length=30
    )

    start_date: date = date(2024, 1, 1)
    end_date: date = date(2026, 1, 1)

    investment: float = Field(
        default=10000,
        gt=0,
        allow_inf_nan=False
    )

    strategy: Literal[
        "max_return",
        "min_volatility",
        "max_sharpe"
    ] = "max_sharpe"

    max_weight: float = Field(
        default=0.40,
        gt=0,
        le=1
    )

    risk_free_rate: float = Field(
        default=0.03,
        ge=0,
        le=1
    )

    @field_validator("tickers")
    @classmethod
    def validate_tickers(cls, tickers):

        cleaned = [t.strip().upper() for t in tickers]

        if any(not t for t in cleaned):
            raise ValueError("Empty ticker")

        if len(cleaned) != len(set(cleaned)):
            raise ValueError("Duplicate tickers")

        return cleaned


@app.get("/")
def home():

    return {
        "message": "Portfolio Optimizer API is running",
        "status": "success"
    }


@app.post("/optimize")
def optimize(request: PortfolioRequest):

    if request.start_date >= request.end_date:
        raise HTTPException(
            status_code=400,
            detail="Invalid date range"
        )

    if len(request.tickers) * request.max_weight < 1 - 1e-10:
        raise HTTPException(
            status_code=400,
            detail="Maximum weight is too low"
        )

    try:

        prices = get_stock_prices(
            request.tickers,
            str(request.start_date),
            str(request.end_date)
        )

        result = optimize_portfolio(
            prices,
            request.strategy,
            request.max_weight,
            request.risk_free_rate
        )

        allocation = {}

        for ticker, weight in result["weights"].items():

            allocation[ticker] = {
                "weight": round(weight * 100, 4),
                "amount": round(
                    weight * request.investment, 2
                )
            }

        return {
            "strategy": result["strategy"],
            "currency": "CAD",
            "investment": request.investment,
            "annual_return": round(
                result["annual_return"] * 100, 4
            ),
            "volatility": round(
                result["volatility"] * 100, 4
            ),
            "sharpe_ratio": result["sharpe_ratio"],
            "allocation": allocation
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to process portfolio"
        ) from error