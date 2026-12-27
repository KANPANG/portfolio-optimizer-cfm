import math
from decimal import Decimal, ROUND_HALF_UP


def to_cents(amount):
    return int(
        (Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )


def calculate_transaction_costs(weights, investment, fee_per_trade=9.99):
    """
    Calculate initial purchase costs and allocate
    the remaining investment in CAD.
    """

    if not math.isfinite(investment) or investment <= 0:
        raise ValueError("Investment must be positive.")

    if not math.isfinite(fee_per_trade) or fee_per_trade < 0:
        raise ValueError("Invalid transaction fee.")

    if any(not math.isfinite(w) or w < -1e-8 for w in weights.values()):
        raise ValueError("Invalid portfolio weights.")

    selected = {ticker: weight for ticker, weight in weights.items() if weight > 1e-6}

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
        raise ValueError("Transaction costs exceed available funds.")

    # Calculate exact allocations before rounding
    raw_amounts = {
        ticker: available_cents * weight / total_weight
        for ticker, weight in selected.items()
    }

    allocated_cents = {
        ticker: math.floor(amount) for ticker, amount in raw_amounts.items()
    }

    # Distribute remaining cents
    remaining = available_cents - sum(allocated_cents.values())

    ranked = sorted(
        selected,
        key=lambda ticker: raw_amounts[ticker] - allocated_cents[ticker],
        reverse=True,
    )

    for ticker in ranked[:remaining]:
        allocated_cents[ticker] += 1

    if any(amount <= 0 for amount in allocated_cents.values()):
        raise ValueError("Investment is too small for all selected stocks.")

    allocation = {}

    for ticker, weight in selected.items():
        allocation[ticker] = {
            "weight": weight / total_weight,
            "investment_amount": (allocated_cents[ticker] / 100),
            "transaction_fee": fee_cents / 100,
        }

    total_invested_cents = sum(allocated_cents.values())

    remaining_cash_cents = investment_cents - total_invested_cents - total_cost_cents

    return {
        "initial_investment": investment_cents / 100,
        "number_of_trades": number_of_trades,
        "fee_per_trade": fee_cents / 100,
        "total_transaction_cost": total_cost_cents / 100,
        "available_investment": available_cents / 100,
        "total_invested": total_invested_cents / 100,
        "remaining_cash": remaining_cash_cents / 100,
        "cost_percentage": (total_cost_cents / investment_cents * 100),
        "allocation": allocation,
    }
