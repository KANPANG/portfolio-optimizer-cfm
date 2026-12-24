import numpy as np


def count_holdings(weights, tolerance=1e-6):
    """
    Count stocks with a positive portfolio allocation.
    """

    weights = np.asarray(weights, dtype=float)

    if not np.isfinite(weights).all():
        raise ValueError("Invalid portfolio weights.")

    return int(np.sum(weights > tolerance))


def validate_holdings(
    weights,
    min_holdings=10,
    max_holdings=20,
    tolerance=1e-6
):
    """
    Check whether the portfolio satisfies holding limits.
    """

    if min_holdings < 1:
        raise ValueError("Minimum holdings must be positive.")

    if max_holdings < min_holdings:
        raise ValueError("Invalid holding limits.")

    count = count_holdings(weights, tolerance)

    return {
        "holdings_count": count,
        "min_holdings": min_holdings,
        "max_holdings": max_holdings,
        "valid": min_holdings <= count <= max_holdings
    }


def check_holdings_feasibility(
    num_stocks,
    min_holdings=10,
    max_holdings=20,
    max_weight=0.15,
    min_weight=0.01
):
    """
    Check basic feasibility before portfolio optimization.
    Sector constraints are checked separately.
    """

    if not 1 <= min_holdings <= max_holdings:
        raise ValueError("Invalid holding limits.")

    if not 0 < min_weight <= max_weight <= 1:
        raise ValueError("Invalid stock weight limits.")

    if num_stocks < min_holdings:
        raise ValueError(
            f"At least {min_holdings} eligible stocks "
            f"are required. Only {num_stocks} available."
        )

    possible_counts = [
        k for k in range(
            min_holdings,
            min(num_stocks, max_holdings) + 1
        )
        if k * max_weight >= 1 - 1e-10
        and k * min_weight <= 1 + 1e-10
    ]

    if not possible_counts:
        raise ValueError(
            "Holding limits and weight limits are incompatible."
        )

    return {
        "minimum_feasible_holdings": min(possible_counts),
        "maximum_feasible_holdings": max(possible_counts),
        "feasible": True
    }


if __name__ == "__main__":

    print("\nTest 1 - Valid Portfolio")

    weights = [0.10] * 10

    result = validate_holdings(weights)

    print(result)
    assert result["valid"]

    print("\nTest 2 - Too Few Holdings")

    weights = [0.125] * 8 + [0, 0]

    result = validate_holdings(weights)

    print(result)
    assert not result["valid"]

    print("\nTest 3 - Too Many Holdings")

    weights = [1 / 25] * 25

    result = validate_holdings(weights)

    print(result)
    assert not result["valid"]

    print("\nTest 4 - Feasibility Check")

    result = check_holdings_feasibility(
        num_stocks=30,
        min_holdings=10,
        max_holdings=20,
        max_weight=0.15,
        min_weight=0.01
    )

    print(result)
    assert result["feasible"]

    print("\nTest 5 - Insufficient Stocks")

    try:
        check_holdings_feasibility(
            num_stocks=8
        )

    except ValueError as error:
        print(f"Correctly rejected: {error}")

    else:
        raise AssertionError("Expected rejection.")

    print("\nAll holdings tests passed.")

def select_holdings(
    scores,
    rules,
    min_holdings=10,
    max_holdings=20,
    min_weight=0.01
):
    from scipy.optimize import (
        milp,
        Bounds,
        LinearConstraint
    )

    scores = np.asarray(scores, dtype=float)
    n = len(scores)

    max_weight = rules["bounds"][0][1]

    check_holdings_feasibility(
        num_stocks=n,
        min_holdings=min_holdings,
        max_holdings=max_holdings,
        max_weight=max_weight,
        min_weight=min_weight
    )

    if not np.isfinite(scores).all():
        raise ValueError("Invalid stock scores.")

    # Variables: portfolio weights and binary selections
    objective = np.concatenate([
        -scores,
        np.zeros(n)
    ])

    integrality = np.concatenate([
        np.zeros(n),
        np.ones(n)
    ])

    lower_bounds = np.zeros(2 * n)

    upper_bounds = np.concatenate([
        np.full(n, max_weight),
        np.ones(n)
    ])

    bounds = Bounds(
        lower_bounds,
        upper_bounds
    )

    identity = np.eye(n)

    # Total weight = 100%
    total_weight = LinearConstraint(
        np.concatenate([
            np.ones(n),
            np.zeros(n)
        ]),
        1.0,
        1.0
    )

    # Number of selected stocks
    holding_count = LinearConstraint(
        np.concatenate([
            np.zeros(n),
            np.ones(n)
        ]),
        min_holdings,
        max_holdings
    )

    # Weight <= max_weight * selection
    upper_link = LinearConstraint(
        np.hstack([
            identity,
            -max_weight * identity
        ]),
        -np.inf,
        0
    )

    # Weight >= min_weight * selection
    lower_link = LinearConstraint(
        np.hstack([
            identity,
            -min_weight * identity
        ]),
        0,
        np.inf
    )

    # Sector weight limits
    sector_matrix = rules["A_ub"]

    sector_constraint = LinearConstraint(
        np.hstack([
            sector_matrix,
            np.zeros_like(sector_matrix)
        ]),
        -np.inf,
        rules["b_ub"]
    )

    result = milp(
        c=objective,
        integrality=integrality,
        bounds=bounds,
        constraints=[
            total_weight,
            holding_count,
            upper_link,
            lower_link,
            sector_constraint
        ]
    )

    if not result.success:
        raise ValueError(
            f"Stock selection failed: {result.message}"
        )

    weights = result.x[:n]
    selected = result.x[n:] > 0.5

    if not min_holdings <= selected.sum() <= max_holdings:
        raise ValueError("Invalid number of selected stocks.")

    if np.any(weights[selected] < min_weight - 1e-6):
        raise ValueError("Minimum weight violated.")

    if np.any(np.abs(weights[~selected]) > 1e-6):
        raise ValueError("Unselected stocks have nonzero weights.")

    return {
        "selected": selected,
        "weights": weights,
        "holdings_count": int(selected.sum())
    }