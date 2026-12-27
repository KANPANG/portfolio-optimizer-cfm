import numpy as np
import pandas as pd

from market_data import get_stock_prices
from screening import screen_stocks
from sector_data import get_sector_map
from optimizer import optimize_portfolio
from transaction_costs import calculate_transaction_costs


from history_cache import snapshot


@snapshot()
def run_backtest(
    tickers,
    train_start,
    train_end,
    test_start,
    test_end,
    investment=10000,
    strategy="max_sharpe",
    max_weight=0.15,
    max_sector_weight=0.40,
    min_holdings=10,
    max_holdings=20,
    min_weight=0.01,
    risk_free_rate=0.03,
    fee_per_trade=9.99,
    *,
    training_only=False,
):

    # All end dates are exclusive
    if not (
        pd.Timestamp(train_start)
        < pd.Timestamp(train_end)
        <= pd.Timestamp(test_start)
        < pd.Timestamp(test_end)
    ):
        raise ValueError("Invalid training or testing dates.")

    # Step 1: Screen stocks using training data only
    print("\nScreening stocks...")

    screening = screen_stocks(tickers, train_start, train_end)

    if screening["reason"].str.startswith("Data error").any():
        raise RuntimeError("Screening data unavailable. Retry or inspect /screen.")
    eligible = screening.loc[screening["eligible"], "ticker"].tolist()

    if len(eligible) < min_holdings:
        raise ValueError("Insufficient eligible stocks.")

    # Step 2: Retrieve sector information
    print("\nLoading sector information...")

    sectors = get_sector_map(eligible)

    # Step 3: Download training prices
    print("\nLoading training data...")

    training_prices = get_stock_prices(eligible, train_start, train_end)

    # Step 4: Optimize using training data
    print("\nOptimizing portfolio...")

    portfolio = optimize_portfolio(
        prices=training_prices,
        strategy=strategy,
        max_weight=max_weight,
        risk_free_rate=risk_free_rate,
        sectors=sectors,
        max_sector_weight=max_sector_weight,
        min_holdings=min_holdings,
        max_holdings=max_holdings,
        min_weight=min_weight,
    )

    if training_only:
        chosen = [t for t, w in portfolio["weights"].items() if w > 1e-6]
        return {
            "training_prices": training_prices[chosen],
            "sectors": {t: sectors[t] for t in chosen},
        }

    # Step 5: Deduct transaction costs
    costs = calculate_transaction_costs(
        weights=portfolio["weights"], investment=investment, fee_per_trade=fee_per_trade
    )

    selected = list(costs["allocation"].keys())

    # Step 6: Retrieve unseen testing prices
    print("\nLoading testing data...")

    testing_prices = get_stock_prices(selected, test_start, test_end)

    if len(testing_prices) < 3:
        raise ValueError("Insufficient testing data.")

    testing_prices = testing_prices[selected].sort_index()

    if (
        not np.isfinite(testing_prices.to_numpy()).all()
        or (testing_prices <= 0).any().any()
    ):
        raise ValueError("Invalid testing prices.")

    # Step 7: Allocate capital at first testing close
    invested_amounts = pd.Series(
        {
            ticker: data["investment_amount"]
            for ticker, data in costs["allocation"].items()
        }
    )

    initial_prices = testing_prices.iloc[0]

    units = invested_amounts / initial_prices

    # Step 8: Buy-and-hold portfolio
    stock_values = testing_prices.mul(units, axis="columns")

    portfolio_values = stock_values.sum(axis=1) + costs["remaining_cash"]

    # Step 9: Calculate performance
    daily_returns = portfolio_values.pct_change(fill_method=None).dropna()

    final_value = float(portfolio_values.iloc[-1])

    total_return = final_value / investment - 1

    daily_volatility = float(daily_returns.std())

    annual_volatility = daily_volatility * np.sqrt(252)

    annual_return = float(daily_returns.mean() * 252)

    sharpe_ratio = (
        (annual_return - risk_free_rate) / annual_volatility
        if annual_volatility > 1e-12
        else None
    )

    # Step 10: Maximum Drawdown
    running_peak = portfolio_values.cummax().clip(lower=investment)

    drawdown = portfolio_values / running_peak - 1

    max_drawdown = float(drawdown.min())

    return {
        "strategy": strategy,
        "initial_investment": investment,
        "final_value": final_value,
        "profit_loss": final_value - investment,
        "attribution": {
            t: {
                "initial": float(invested_amounts[t]),
                "ending": float(stock_values.iloc[-1][t]),
                "gain": float(stock_values.iloc[-1][t] - invested_amounts[t]),
                "contribution": float(
                    (stock_values.iloc[-1][t] - invested_amounts[t]) / investment
                ),
            }
            for t in selected
        },
        "total_return": total_return,
        "daily_volatility": daily_volatility,
        "annual_volatility": annual_volatility,
        "annual_return": annual_return,
        "sharpe_ratio": sharpe_ratio,
        "max_drawdown": max_drawdown,
        "transaction_cost": costs["total_transaction_cost"],
        "holdings": len(selected),
        "weights": portfolio["weights"],
        "sector_weights": portfolio["sector_weights"],
        "portfolio_values": portfolio_values,
        "daily_returns": daily_returns,
        "drawdown": drawdown,
        "screening": screening,
        "training_prices": training_prices[selected],
        "sectors": {t: sectors[t] for t in selected},
        "costs": costs,
        "training_metrics": portfolio,
        "testing_prices": testing_prices,
    }
