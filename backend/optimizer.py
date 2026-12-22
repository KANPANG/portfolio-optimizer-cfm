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
    risk_free_rate=0.03,
    sectors=None,
    max_sector_weight=None,
    min_holdings=None,
    max_holdings=None,
    min_weight=0.01
):
    from metrics import (
        calculate_returns,
        annualized_return,
        covariance_matrix
    )

    from constraints import (
        build_constraints,
        calculate_sector_weights,
        validate_portfolio
    )

    tickers = list(prices.columns)
    returns = calculate_returns(prices)

    if len(returns) < 2:
        raise ValueError("Insufficient historical data.")

    mean_returns = annualized_return(returns).to_numpy()
    cov_matrix = covariance_matrix(returns).to_numpy()

    if not np.isfinite(mean_returns).all():
        raise ValueError("Invalid expected returns.")

    if not np.isfinite(cov_matrix).all():
        raise ValueError("Invalid covariance matrix.")

    # Allow the existing API to work without sector limits
    if sectors is None:
        if max_sector_weight is not None:
            raise ValueError("Sector information is required.")

        sector_map = {
            ticker: "All Assets" for ticker in tickers
        }
    else:
        sector_map = sectors

    sector_limit = (
        1.0 if max_sector_weight is None
        else max_sector_weight
    )

    rules = build_constraints(
        tickers=tickers,
        sectors=sector_map,
        max_weight=max_weight,
        max_sector_weight=sector_limit
    )

    bounds = rules["bounds"]
    initial_weights = rules["initial_weights"]

    if min_holdings is not None or max_holdings is not None:

        from holdings import select_holdings

        if min_holdings is None:
            min_holdings = 1

        if max_holdings is None:
            max_holdings = len(tickers)

        stock_volatility = np.sqrt(
            np.maximum(np.diag(cov_matrix), 0)
        )

        if strategy == "max_return":
            scores = mean_returns

        elif strategy == "min_volatility":
            scores = -stock_volatility

        elif strategy == "max_sharpe":
            scores = (
                (mean_returns - risk_free_rate)
                / np.maximum(stock_volatility, 1e-12)
            )

        else:
            raise ValueError("Unsupported strategy.")

        selection = select_holdings(
            scores=scores,
            rules=rules,
            min_holdings=min_holdings,
            max_holdings=max_holdings,
            min_weight=min_weight
        )

        selected = selection["selected"]

        bounds = [
            (min_weight, max_weight)
            if included else (0.0, 0.0)
            for included in selected
        ]

        initial_weights = np.clip(
            selection["weights"],
            [lower for lower, upper in bounds],
            [upper for lower, upper in bounds]
        )

        rules["bounds"] = bounds

    # Constraints for nonlinear optimization
    constraints = [
        {
            "type": "eq",
            "fun": lambda w: np.sum(w) - 1
        },
        {
            "type": "ineq",
            "fun": lambda w: (
                rules["b_ub"] - rules["A_ub"] @ w
            )
        }
    ]

    # Strategy 1: Maximum Return
    if strategy == "max_return":

        result = linprog(
            c=-mean_returns,
            A_ub=rules["A_ub"],
            b_ub=rules["b_ub"],
            A_eq=rules["A_eq"],
            b_eq=rules["b_eq"],
            bounds=bounds,
            method="highs"
        )

    # Strategy 2: Minimum Volatility
    elif strategy == "min_volatility":

        result = minimize(
            fun=lambda w: w @ cov_matrix @ w,
            x0=initial_weights,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={
                "maxiter": 1000,
                "ftol": 1e-12
            }
        )

    # Strategy 3: Maximum Sharpe Ratio
    elif strategy == "max_sharpe":

        def negative_sharpe(w):

            expected_return = w @ mean_returns

            volatility = np.sqrt(
                max(w @ cov_matrix @ w, 0)
            )

            return -(
                (expected_return - risk_free_rate)
                / max(volatility, 1e-12)
            )

        result = minimize(
            fun=negative_sharpe,
            x0=initial_weights,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={
                "maxiter": 1000,
                "ftol": 1e-12
            }
        )

    else:
        raise ValueError("Unsupported optimization strategy.")

    if not result.success:
        raise ValueError(
            f"Optimization failed: {result.message}"
        )

    weights = result.x

    if not validate_portfolio(weights, rules):
        raise ValueError(
            "Optimized portfolio violates constraints."
        )

    expected_return = float(weights @ mean_returns)

    volatility = float(
        np.sqrt(max(weights @ cov_matrix @ weights, 0))
    )

    sharpe = (
        (expected_return - risk_free_rate) / volatility
        if volatility > 1e-12 else None
    )

    sector_weights = calculate_sector_weights(
        weights,
        rules
    )

    return {
        "strategy": strategy,
        "weights": dict(zip(tickers, weights.tolist())),
        "sector_weights": (
            sector_weights if sectors is not None else {}
        ),
        "annual_return": expected_return,
        "volatility": volatility,
        "sharpe_ratio": sharpe,
        "holdings_count": int(np.sum(weights > 1e-6)),
        "constraints_valid": True
    }


if __name__ == "__main__":

    from market_data import get_stock_prices

    sectors = {
        "AAPL": "Technology",
        "MSFT": "Technology",
        "NVDA": "Technology",
        "AMZN": "Consumer Cyclical",
        "GOOGL": "Communication Services",
        "META": "Communication Services",
        "RY.TO": "Financial Services",
        "TD.TO": "Financial Services",
        "SHOP.TO": "Technology",
        "ENB.TO": "Energy"
    }

    tickers = list(sectors)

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

        result = optimize_portfolio(
            prices=prices,
            strategy=strategy,
            max_weight=0.15,
            risk_free_rate=0.03,
            sectors=sectors,
            max_sector_weight=0.40,
            min_holdings=10,
            max_holdings=20,
            min_weight=0.01
        )

        print("\n" + "=" * 50)
        print(strategy.upper())
        print("=" * 50)

        print("\nStock Allocation:")

        for ticker, weight in result["weights"].items():
            print(f"{ticker:<10} {weight:.2%}")

        print("\nSector Allocation:")

        for sector, weight in result["sector_weights"].items():
            print(f"{sector:<26} {weight:.2%}")

        print("\nPortfolio Metrics:")

        print(f"Annual Return: {result['annual_return']:.2%}")
        print(f"Volatility: {result['volatility']:.2%}")

        if result["sharpe_ratio"] is not None:
            print(f"Sharpe Ratio: {result['sharpe_ratio']:.4f}")

        print(f"Holdings: {result['holdings_count']}")

        print(
            f"Total Weight: "
            f"{sum(result['weights'].values()):.2%}"
        )

        print(
            f"Constraints Valid: "
            f"{result['constraints_valid']}"
        )