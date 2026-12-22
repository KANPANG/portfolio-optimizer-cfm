import numpy as np
from scipy.optimize import linprog


def build_constraints(
    tickers,
    sectors,
    max_weight=0.15,
    max_sector_weight=0.40
):
    """
    Build portfolio constraints and find a feasible allocation.
    """

    tickers = list(tickers)
    n = len(tickers)

    if n == 0:
        raise ValueError("No eligible stocks available.")

    if len(set(tickers)) != n:
        raise ValueError("Duplicate tickers are not allowed.")

    if not 0 < max_weight <= 1:
        raise ValueError("Invalid maximum stock weight.")

    if not 0 < max_sector_weight <= 1:
        raise ValueError("Invalid maximum sector weight.")

    if n * max_weight < 1 - 1e-10:
        raise ValueError(
            "Not enough stocks to satisfy maximum stock weight."
        )

    for ticker in tickers:
        sector = sectors.get(ticker)

        if (
            not isinstance(sector, str)
            or sector.strip().lower() in {"", "unknown", "n/a"}
        ):
            raise ValueError(
                f"Missing sector information for {ticker}."
            )

    # Individual stock weight limits
    bounds = [(0, max_weight) for _ in tickers]

    # Total portfolio weight must equal 100%
    A_eq = np.ones((1, n))
    b_eq = np.array([1.0])

    # Sector diversification constraints
    sector_names = sorted({
        sectors[ticker].strip()
        for ticker in tickers
    })

    sector_matrix = []

    for sector in sector_names:
        row = [
            1.0 if sectors[ticker].strip() == sector else 0.0
            for ticker in tickers
        ]

        sector_matrix.append(row)

    A_ub = np.array(sector_matrix)

    b_ub = np.full(
        len(sector_names),
        max_sector_weight
    )

    # Check whether all constraints can be satisfied
    result = linprog(
        c=np.zeros(n),
        A_ub=A_ub,
        b_ub=b_ub,
        A_eq=A_eq,
        b_eq=b_eq,
        bounds=bounds,
        method="highs"
    )

    if result.status == 2:
        raise ValueError(
            "Portfolio constraints are infeasible. "
            "Add more stocks or sectors, or relax the limits."
        )

    if not result.success:
        raise RuntimeError(result.message)

    return {
        "bounds": bounds,
        "A_eq": A_eq,
        "b_eq": b_eq,
        "A_ub": A_ub,
        "b_ub": b_ub,
        "sector_names": sector_names,
        "initial_weights": result.x
    }


def calculate_sector_weights(weights, constraints):
    """
    Calculate total portfolio weight in each sector.
    """

    weights = np.asarray(weights, dtype=float)

    sector_weights = constraints["A_ub"] @ weights

    return dict(
        zip(
            constraints["sector_names"],
            sector_weights.tolist()
        )
    )


def validate_portfolio(weights, constraints):
    """
    Verify that an allocation satisfies all constraints.
    """

    weights = np.asarray(weights, dtype=float)
    tolerance = 1e-6

    if weights.shape != (len(constraints["bounds"]),):
        return False

    if not np.isfinite(weights).all():
        return False

    if abs(weights.sum() - 1) > tolerance:
        return False

    for weight, (lower, upper) in zip(
        weights, constraints["bounds"]
    ):
        if weight < lower - tolerance:
            return False

        if weight > upper + tolerance:
            return False

    sector_weights = constraints["A_ub"] @ weights

    if np.any(
        sector_weights > constraints["b_ub"] + tolerance
    ):
        return False

    return True


if __name__ == "__main__":

    tickers = [
        "AAPL", "MSFT", "NVDA",
        "AMZN", "GOOGL", "META",
        "RY.TO", "TD.TO", "SHOP.TO", "ENB.TO"
    ]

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

    print("\nTest 1 - Feasible Portfolio")
    print("=" * 45)

    constraints = build_constraints(
        tickers,
        sectors,
        max_weight=0.15,
        max_sector_weight=0.40
    )

    weights = constraints["initial_weights"]

    print("\nStock Allocation:")

    for ticker, weight in zip(tickers, weights):
        print(f"{ticker:<10} {weight:.2%}")

    print("\nSector Allocation:")

    sector_weights = calculate_sector_weights(
        weights,
        constraints
    )

    for sector, weight in sector_weights.items():
        print(f"{sector:<26} {weight:.2%}")

    print(f"\nTotal Weight: {weights.sum():.2%}")

    print(
        "Portfolio Valid:",
        validate_portfolio(weights, constraints)
    )

    assert validate_portfolio(weights, constraints)

    print("\nTest 2 - Infeasible Portfolio")
    print("=" * 45)

    try:
        build_constraints(
            ["AAPL", "MSFT", "NVDA", "RY.TO", "TD.TO"],
            sectors,
            max_weight=0.40,
            max_sector_weight=0.40
        )

    except ValueError as error:
        print(f"Correctly rejected: {error}")

    else:
        raise AssertionError(
            "Infeasible portfolio was not rejected."
        )

    print("\nAll constraint tests passed.")