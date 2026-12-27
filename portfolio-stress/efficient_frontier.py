import numpy as np
import pandas as pd

from scipy.optimize import minimize, linprog

from market_data import get_stock_prices
from sector_data import get_sector_map
from metrics import (
    calculate_returns,
    annualized_return,
    covariance_matrix
)

from constraints import (
    build_constraints,
    validate_portfolio
)


def calculate_efficient_frontier(
    prices,
    sectors,
    max_weight=0.15,
    min_weight=0.01,
    max_sector_weight=0.40,
    risk_free_rate=0.03,
    num_points=50
):

    tickers = list(prices.columns)
    n = len(tickers)

    if num_points < 2:
        raise ValueError("At least two points required.")

    if not 0 <= min_weight <= max_weight:
        raise ValueError("Invalid weight limits.")

    returns = calculate_returns(prices)

    if len(returns) < 2:
        raise ValueError("Insufficient price history.")

    mean_returns = annualized_return(
        returns
    ).to_numpy()

    cov_matrix = covariance_matrix(
        returns
    ).to_numpy()

    rules = build_constraints(
        tickers=tickers,
        sectors=sectors,
        max_weight=max_weight,
        max_sector_weight=max_sector_weight
    )

    bounds = [(min_weight, max_weight)] * n

    rules["bounds"] = bounds

    # Find a feasible starting allocation
    feasible = linprog(
        c=np.zeros(n),
        A_ub=rules["A_ub"],
        b_ub=rules["b_ub"],
        A_eq=rules["A_eq"],
        b_eq=rules["b_eq"],
        bounds=bounds,
        method="highs"
    )

    if not feasible.success:
        raise ValueError("Infeasible portfolio constraints.")

    def portfolio_variance(weights):
        return weights @ cov_matrix @ weights

    def variance_gradient(weights):
        return 2 * cov_matrix @ weights

    base_constraints = [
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

    # Minimum volatility portfolio
    min_result = minimize(
        portfolio_variance,
        feasible.x,
        jac=variance_gradient,
        method="SLSQP",
        bounds=bounds,
        constraints=base_constraints,
        options={
            "maxiter": 1000,
            "ftol": 1e-12
        }
    )

    if not min_result.success:
        raise ValueError(min_result.message)

    # Maximum return portfolio
    max_result = linprog(
        c=-mean_returns,
        A_ub=rules["A_ub"],
        b_ub=rules["b_ub"],
        A_eq=rules["A_eq"],
        b_eq=rules["b_eq"],
        bounds=bounds,
        method="highs"
    )

    if not max_result.success:
        raise ValueError(max_result.message)

    min_return = min_result.x @ mean_returns
    max_return = max_result.x @ mean_returns

    if max_return - min_return < 1e-10:
        raise ValueError("Insufficient return range.")

    target_returns = np.linspace(
        min_return,
        max_return,
        num_points
    )

    frontier = []

    for target in target_returns:

        ratio = (
            (target - min_return)
            / (max_return - min_return)
        )

        starting_weights = (
            (1 - ratio) * min_result.x
            + ratio * max_result.x
        )

        constraints = base_constraints + [
            {
                "type": "eq",
                "fun": lambda w, t=target: (
                    w @ mean_returns - t
                )
            }
        ]

        result = minimize(
            portfolio_variance,
            starting_weights,
            jac=variance_gradient,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={
                "maxiter": 1000,
                "ftol": 1e-12
            }
        )

        if not result.success:
            raise RuntimeError(
                f"Frontier optimization failed: "
                f"{result.message}"
            )

        weights = result.x

        if not validate_portfolio(weights, rules):
            raise ValueError("Invalid frontier allocation.")

        expected_return = float(
            weights @ mean_returns
        )

        if abs(expected_return - target) > 1e-6:
            raise ValueError("Target return not achieved.")

        volatility = float(
            np.sqrt(max(portfolio_variance(weights), 0))
        )

        sharpe = (
            (expected_return - risk_free_rate)
            / volatility
            if volatility > 1e-12 else np.nan
        )

        frontier.append({
            "return": expected_return,
            "volatility": volatility,
            "sharpe": sharpe,
            "weights": dict(
                zip(tickers, weights.tolist())
            )
        })

    return pd.DataFrame(frontier)


def plot_frontier(frontier):

    import matplotlib.pyplot as plt
    
    min_vol = frontier.loc[
        frontier["volatility"].idxmin()
    ]

    max_sharpe = frontier.loc[
        frontier["sharpe"].idxmax()
    ]

    max_return = frontier.loc[
        frontier["return"].idxmax()
    ]

    plt.figure(figsize=(11, 7))

    plt.plot(
        frontier["volatility"] * 100,
        frontier["return"] * 100,
        color="#2563EB",
        linewidth=3,
        label="Efficient Frontier"
    )

    plt.scatter(
        min_vol["volatility"] * 100,
        min_vol["return"] * 100,
        color="#16A34A",
        s=150,
        zorder=5,
        label="Minimum Volatility"
    )

    plt.scatter(
        max_sharpe["volatility"] * 100,
        max_sharpe["return"] * 100,
        color="#F59E0B",
        marker="*",
        s=350,
        zorder=5,
        label="Maximum Sharpe (sampled)"
    )

    plt.scatter(
        max_return["volatility"] * 100,
        max_return["return"] * 100,
        color="#DC2626",
        s=150,
        zorder=5,
        label="Maximum Return"
    )

    plt.title(
        "Efficient Frontier",
        fontsize=18,
        fontweight="bold"
    )

    plt.xlabel("Annualized Volatility (%)")
    plt.ylabel("Expected Annual Return (%)")

    plt.grid(alpha=0.25)
    plt.legend()

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":

    tickers = [
        "AAPL", "MSFT", "NVDA",
        "AMZN", "GOOGL", "META",
        "RY.TO", "TD.TO",
        "SHOP.TO", "ENB.TO"
    ]

    prices = get_stock_prices(
        tickers,
        "2023-10-01",
        "2025-10-01"
    )

    sectors = get_sector_map(tickers)

    frontier = calculate_efficient_frontier(
        prices=prices,
        sectors=sectors,
        num_points=50
    )

    print("\nEFFICIENT FRONTIER")
    print("=" * 55)

    print(
        frontier[
            ["return", "volatility", "sharpe"]
        ].round(4).to_string(index=False)
    )

    print(f"\nTotal Portfolios: {len(frontier)}")

    print("\nFRONTIER CALCULATION COMPLETED!")

    plot_frontier(frontier)