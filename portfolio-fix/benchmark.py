import numpy as np
import pandas as pd

from market_data import get_stock_prices
from transaction_costs import calculate_transaction_costs


def calculate_performance(
    values,
    investment,
    risk_free_rate=0.03
):

    daily_returns = values.pct_change(
        fill_method=None
    ).dropna()

    if len(daily_returns) < 2:
        raise ValueError("Insufficient benchmark data.")

    total_return = (
        values.iloc[-1] / investment - 1
    )

    annual_return = daily_returns.mean() * 252

    volatility = daily_returns.std() * np.sqrt(252)

    sharpe = (
        (annual_return - risk_free_rate) / volatility
        if volatility > 1e-12
        else np.nan
    )

    running_peak = values.cummax().clip(
        lower=investment
    )

    drawdown = values / running_peak - 1

    return {
        "Final Value": float(values.iloc[-1]),
        "Return (%)": float(total_return * 100),
        "Volatility (%)": float(volatility * 100),
        "Sharpe": float(sharpe),
        "Max Drawdown (%)": float(drawdown.min() * 100)
    }


def equal_weighted_portfolio(
    prices,
    investment,
    fee_per_trade=9.99
):

    tickers = list(prices.columns)

    if not tickers:
        raise ValueError("No stocks provided.")

    weights = {
        ticker: 1 / len(tickers)
        for ticker in tickers
    }

    costs = calculate_transaction_costs(
        weights=weights,
        investment=investment,
        fee_per_trade=fee_per_trade
    )

    amounts = pd.Series({
        ticker: data["investment_amount"]
        for ticker, data in costs["allocation"].items()
    })

    units = amounts / prices.iloc[0]

    values = prices.mul(
        units,
        axis="columns"
    ).sum(axis=1)

    return values


def market_benchmark(
    prices,
    investment,
    fee_per_trade=9.99
):

    available = investment - fee_per_trade

    if available <= 0:
        raise ValueError("Insufficient investment.")

    units = available / prices.iloc[0]

    return prices * units


def compare_benchmarks(
    backtest_result,
    testing_prices,
    test_start,
    test_end,
    risk_free_rate=0.03,
    fee_per_trade=9.99
):

    investment = backtest_result["initial_investment"]

    optimized = backtest_result["portfolio_values"]

    print("\nLoading benchmark data...")

    market_prices = get_stock_prices(
        ["VFV.TO", "XIC.TO"],
        test_start,
        test_end
    )

    # Use the same trading dates as the portfolio
    market_prices = market_prices.reindex(
        optimized.index
    )

    testing_prices = testing_prices.reindex(
        optimized.index
    )

    if (
        market_prices.isna().any().any()
        or testing_prices.isna().any().any()
    ):
        raise ValueError(
            "Missing prices on portfolio trading dates."
        )

    if (
        (market_prices <= 0).any().any()
        or (testing_prices <= 0).any().any()
    ):
        raise ValueError("Invalid benchmark prices.")

    equal_weight = equal_weighted_portfolio(
        testing_prices,
        investment,
        fee_per_trade
    )

    sp500 = market_benchmark(
        market_prices["VFV.TO"],
        investment,
        fee_per_trade
    )

    tsx = market_benchmark(
        market_prices["XIC.TO"],
        investment,
        fee_per_trade
    )

    comparison = pd.DataFrame({
        "Optimized": optimized,
        "Equal Weight": equal_weight,
        "S&P 500 (VFV)": sp500,
        "TSX (XIC)": tsx
    })

    summary = {}

    for name in comparison.columns:

        summary[name] = calculate_performance(
            comparison[name],
            investment,
            risk_free_rate
        )

    summary = pd.DataFrame(summary).T

    return {
        "summary": summary,
        "portfolio_values": comparison
    }