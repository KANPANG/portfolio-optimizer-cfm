import numpy as np
import pandas as pd

from scipy.optimize import minimize
from scipy.optimize import linprog


def portfolio_return(weights, mean_returns):
    return np.dot(weights, mean_returns)


def portfolio_volatility(weights, cov_matrix):
    variance = weights @ cov_matrix @ weights
    return np.sqrt(max(variance, 0))


def portfolio_sharpe(
    weights,
    mean_returns,
    cov_matrix,
    risk_free_rate=0.03
):
    ret = portfolio_return(weights, mean_returns)
    vol = portfolio_volatility(weights, cov_matrix)

    if vol < 1e-12:
        return np.nan

    return (ret - risk_free_rate) / vol


def optimize_portfolio(
    prices,
    strategy="max_sharpe",
    max_weight=0.40,
    risk_free_rate=0.03
):
    from metrics import (
        calculate_returns,
        annualized_return,
        covariance_matrix
    )

    returns = calculate_returns(prices)

    if len(returns) < 2:
        raise ValueError("Insufficient price history")

    mean_returns = annualized_return(returns).to_numpy()
    cov_matrix = covariance_matrix(returns).to_numpy()

    n = len(mean_returns)

    if n == 0 or not 0 < max_weight <= 1:
        raise ValueError("Invalid portfolio constraints")

    if n * max_weight < 1 - 1e-10:
        raise ValueError("Maximum weight is too low")

    if not (
        np.isfinite(mean_returns).all()
        and np.isfinite(cov_matrix).all()
    ):
        raise ValueError("Invalid financial data")

    # Start with equal weights
    initial_weights = np.ones(n) / n

    # No short selling
    bounds = [(0, max_weight)] * n

    # All weights must sum to 100%
    constraints = {
        "type": "eq",
        "fun": lambda w: np.sum(w) - 1
    }

    if strategy == "max_return":

        result = linprog(
            -mean_returns,
            A_eq=np.ones((1, n)),
            b_eq=[1],
            bounds=bounds,
            method="highs"
        )

    elif strategy in ("min_volatility", "max_sharpe"):

        def objective(w):

            if strategy == "min_volatility":
                return w @ cov_matrix @ w

            vol = portfolio_volatility(w, cov_matrix)

            return -(
                portfolio_return(w, mean_returns)
                - risk_free_rate
            ) / max(vol, 1e-12)

        result = minimize(
            objective,
            initial_weights,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={
                "maxiter": 1000,
                "ftol": 1e-12
            }
        )

    else:
        raise ValueError("Invalid strategy")

    if not result.success:
        raise ValueError(result.message)

    weights = result.x

    if (
        not np.isfinite(weights).all()
        or abs(weights.sum() - 1) > 1e-6
        or weights.min() < -1e-6
        or weights.max() > max_weight + 1e-6
    ):
        raise ValueError("Invalid optimized weights")

    ret = portfolio_return(weights, mean_returns)

    vol = portfolio_volatility(weights, cov_matrix)

    sharpe = portfolio_sharpe(
        weights,
        mean_returns,
        cov_matrix,
        risk_free_rate
    )

    if strategy == "max_sharpe" and not np.isfinite(sharpe):
        raise ValueError("Sharpe ratio is undefined")

    return {
        "strategy": strategy,
        "weights": dict(zip(prices.columns, weights.tolist())),
        "annual_return": float(ret),
        "volatility": float(vol),
        "sharpe_ratio": float(sharpe) if np.isfinite(sharpe) else None
    }


# Test the optimizer
if __name__ == "__main__":

    from market_data import get_stock_prices

    tickers = ["AAPL", "MSFT", "NVDA", "RY.TO", "TD.TO"]

    prices = get_stock_prices(
        tickers,
        "2024-01-01",
        "2026-01-01"
    )

    strategies = [
        "max_return",
        "min_volatility",
        "max_sharpe"
    ]

    for strategy in strategies:

        result = optimize_portfolio(prices, strategy)

        print("\n" + "=" * 45)
        print(strategy.upper())
        print("=" * 45)

        for ticker, weight in result["weights"].items():
            print(f"{ticker}: {weight:.2%}")

        print(f"\nAnnual Return: {result['annual_return']:.2%}")
        print(f"Volatility: {result['volatility']:.2%}")

        sharpe = result["sharpe_ratio"]

        if sharpe is not None:
            print(f"Sharpe Ratio: {sharpe:.4f}")
        else:
            print("Sharpe Ratio: N/A")

        print(
            f"Total Weight: {sum(result['weights'].values()):.2%}"
        )