import math
from decimal import Decimal, ROUND_HALF_UP


def to_cents(amount):
    return int(
        (Decimal(str(amount)) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def calculate_transaction_costs(
    weights,
    investment,
    fee_per_trade=9.99
):
    """
    Calculate initial purchase costs and allocate
    the remaining investment in CAD.
    """

    if not math.isfinite(investment) or investment <= 0:
        raise ValueError("Investment must be positive.")

    if not math.isfinite(fee_per_trade) or fee_per_trade < 0:
        raise ValueError("Invalid transaction fee.")

    if any(
        not math.isfinite(w) or w < -1e-8
        for w in weights.values()
    ):
        raise ValueError("Invalid portfolio weights.")

    selected = {
        ticker: weight
        for ticker, weight in weights.items()
        if weight > 1e-6
    }

    if not selected:
        raise ValueError("No stocks selected.")

    total_weight = sum(selected.values())

    if abs(total_weight - 1) > 1e-5:
        raise ValueError("Weights must sum to 100%.")

    number_of_trades = len(selected)

    investment_cents = to_cents(investment)
    fee_cents = to_cents(fee_per_trade)

    total_cost_cents = number_of_trades * fee_cents

    available_cents = investment_cents - total_cost_cents

    if available_cents <= 0:
        raise ValueError(
            "Transaction costs exceed available funds."
        )

    # Calculate exact allocations before rounding
    raw_amounts = {
        ticker: available_cents * weight / total_weight
        for ticker, weight in selected.items()
    }

    allocated_cents = {
        ticker: math.floor(amount)
        for ticker, amount in raw_amounts.items()
    }

    # Distribute remaining cents
    remaining = available_cents - sum(
        allocated_cents.values()
    )

    ranked = sorted(
        selected,
        key=lambda ticker: (
            raw_amounts[ticker] - allocated_cents[ticker]
        ),
        reverse=True
    )

    for ticker in ranked[:remaining]:
        allocated_cents[ticker] += 1

    if any(amount <= 0 for amount in allocated_cents.values()):
        raise ValueError(
            "Investment is too small for all selected stocks."
        )

    allocation = {}

    for ticker, weight in selected.items():

        allocation[ticker] = {
            "weight": weight / total_weight,
            "investment_amount": (
                allocated_cents[ticker] / 100
            ),
            "transaction_fee": fee_cents / 100
        }

    total_invested_cents = sum(allocated_cents.values())

    remaining_cash_cents = (
        investment_cents
        - total_invested_cents
        - total_cost_cents
    )

    return {
        "initial_investment": investment_cents / 100,
        "number_of_trades": number_of_trades,
        "fee_per_trade": fee_cents / 100,
        "total_transaction_cost": total_cost_cents / 100,
        "available_investment": available_cents / 100,
        "total_invested": total_invested_cents / 100,
        "remaining_cash": remaining_cash_cents / 100,
        "cost_percentage": (
            total_cost_cents / investment_cents * 100
        ),
        "allocation": allocation
    }


if __name__ == "__main__":

    weights = {
        "GOOGL": 0.15,
        "RY.TO": 0.15,
        "BNS.TO": 0.15,
        "ENB.TO": 0.15,
        "WMT": 0.15,
        "JPM": 0.09,
        "NVDA": 0.0896,
        "CAT": 0.0486,
        "AVGO": 0.0118,
        "GS": 0.01
    }

    investments = [1000000, 750000, 10000]

    for investment in investments:

        result = calculate_transaction_costs(
            weights=weights,
            investment=investment,
            fee_per_trade=9.99
        )

        print("\n" + "=" * 55)
        print("TRANSACTION COST ANALYSIS")
        print("=" * 55)

        print(
            f"Initial Investment: "
            f"${result['initial_investment']:,.2f}"
        )

        print(
            f"Number of Trades: "
            f"{result['number_of_trades']}"
        )

        print(
            f"Total Fees: "
            f"${result['total_transaction_cost']:,.2f}"
        )

        print(
            f"Total Invested: "
            f"${result['total_invested']:,.2f}"
        )

        print(
            f"Remaining Cash: "
            f"${result['remaining_cash']:,.2f}"
        )

        print(
            f"Cost Percentage: "
            f"{result['cost_percentage']:.4f}%"
        )

        print("\nStock Allocation:")

        for ticker, data in result["allocation"].items():

            print(
                f"{ticker:<10}"
                f"{data['weight']:>8.2%}"
                f"  ${data['investment_amount']:>12,.2f}"
            )

        assert result["number_of_trades"] == 10
        assert result["total_transaction_cost"] == 99.90
        assert result["remaining_cash"] == 0

        assert (
            to_cents(result["total_invested"])
            + to_cents(result["total_transaction_cost"])
            == to_cents(investment)
        )

        print("\nBudget Validation: PASSED")

    print("\nALL TRANSACTION COST TESTS PASSED!")