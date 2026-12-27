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
    *, training_only=False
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

    screening = screen_stocks(
        tickers,
        train_start,
        train_end
    )

    if screening["reason"].str.startswith("Data error").any():
        raise RuntimeError("Screening data unavailable. Retry or inspect /screen.")
    eligible = screening.loc[
        screening["eligible"],
        "ticker"
    ].tolist()

    if len(eligible) < min_holdings:
        raise ValueError("Insufficient eligible stocks.")

    # Step 2: Retrieve sector information
    print("\nLoading sector information...")

    sectors = get_sector_map(eligible)

    # Step 3: Download training prices
    print("\nLoading training data...")

    training_prices = get_stock_prices(
        eligible,
        train_start,
        train_end
    )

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
        min_weight=min_weight
    )

    if training_only:
        chosen = [t for t, w in portfolio["weights"].items() if w > 1e-6]
        return {"training_prices": training_prices[chosen],
                "sectors": {t: sectors[t] for t in chosen}}

    # Step 5: Deduct transaction costs
    costs = calculate_transaction_costs(
        weights=portfolio["weights"],
        investment=investment,
        fee_per_trade=fee_per_trade
    )

    selected = list(costs["allocation"].keys())

    # Step 6: Retrieve unseen testing prices
    print("\nLoading testing data...")

    testing_prices = get_stock_prices(
        selected,
        test_start,
        test_end
    )

    if len(testing_prices) < 3:
        raise ValueError("Insufficient testing data.")

    testing_prices = testing_prices[selected].sort_index()

    if (
        not np.isfinite(testing_prices.to_numpy()).all()
        or (testing_prices <= 0).any().any()
    ):
        raise ValueError("Invalid testing prices.")

    # Step 7: Allocate capital at first testing close
    invested_amounts = pd.Series({
        ticker: data["investment_amount"]
        for ticker, data in costs["allocation"].items()
    })

    initial_prices = testing_prices.iloc[0]

    units = invested_amounts / initial_prices

    # Step 8: Buy-and-hold portfolio
    stock_values = testing_prices.mul(
        units,
        axis="columns"
    )

    portfolio_values = (
        stock_values.sum(axis=1)
        + costs["remaining_cash"]
    )

    # Step 9: Calculate performance
    daily_returns = portfolio_values.pct_change(
        fill_method=None
    ).dropna()

    final_value = float(portfolio_values.iloc[-1])

    total_return = (
        final_value / investment - 1
    )

    daily_volatility = float(daily_returns.std())

    annual_volatility = (
        daily_volatility * np.sqrt(252)
    )

    annual_return = float(
        daily_returns.mean() * 252
    )

    sharpe_ratio = (
        (annual_return - risk_free_rate)
        / annual_volatility
        if annual_volatility > 1e-12
        else None
    )

    # Step 10: Maximum Drawdown
    running_peak = portfolio_values.cummax().clip(
        lower=investment
    )

    drawdown = portfolio_values / running_peak - 1

    max_drawdown = float(drawdown.min())

    return {
        "strategy": strategy,
        "initial_investment": investment,
        "final_value": final_value,
        "profit_loss": final_value - investment,
        "attribution": {t: {
            "initial": float(invested_amounts[t]),
            "ending": float(stock_values.iloc[-1][t]),
            "gain": float(stock_values.iloc[-1][t] - invested_amounts[t]),
            "contribution": float((stock_values.iloc[-1][t] - invested_amounts[t]) / investment)
        } for t in selected},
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
        "testing_prices": testing_prices
    }


if __name__ == "__main__":

    tickers = [
        "AAPL", "MSFT", "NVDA", "AMD", "AVGO",
        "SHOP.TO", "RY.TO", "TD.TO", "BMO.TO",
        "BNS.TO", "JPM", "GS", "GOOGL", "META",
        "NFLX", "AMZN", "WMT", "COST", "MCD",
        "KO", "ENB.TO", "CNQ.TO", "SU.TO",
        "XOM", "JNJ", "PFE", "UNH", "CAT",
        "UPS", "CNR.TO"
    ]

    result = run_backtest(
        tickers=tickers,
        train_start="2023-10-01",
        train_end="2025-10-01",
        test_start="2025-10-01",
        test_end="2026-10-01",
        investment=1000000,
        strategy="max_sharpe"
    )

    print("\n" + "=" * 55)
    print("HISTORICAL BACKTEST RESULTS")
    print("=" * 55)

    print(f"Strategy: {result['strategy']}")

    print(
        f"Initial Investment: "
        f"${result['initial_investment']:,.2f}"
    )

    print(
        f"Final Portfolio Value: "
        f"${result['final_value']:,.2f}"
    )

    print(
        f"Profit / Loss: "
        f"${result['profit_loss']:,.2f}"
    )

    print(
        f"Total Return: "
        f"{result['total_return']:.2%}"
    )

    print(
        f"Daily Volatility: "
        f"{result['daily_volatility']:.4%}"
    )

    print(
        f"Annual Volatility: "
        f"{result['annual_volatility']:.2%}"
    )

    if result["sharpe_ratio"] is not None:
        print(f"Sharpe Ratio: {result['sharpe_ratio']:.4f}")

    print(
        f"Maximum Drawdown: "
        f"{result['max_drawdown']:.2%}"
    )

    print(
        f"Transaction Costs: "
        f"${result['transaction_cost']:,.2f}"
    )

    print(f"Holdings: {result['holdings']}")

    print("\nSelected Stocks:")

    for ticker, weight in result["weights"].items():
        if weight > 1e-6:
            print(f"{ticker:<12} {weight:.2%}")

    print("\nFirst Five Trading Days:")
    print(result["portfolio_values"].head())

    print("\nLast Five Trading Days:")
    print(result["portfolio_values"].tail())

    print("\nBACKTEST COMPLETED!")

    from benchmark import compare_benchmarks

    comparison = compare_benchmarks(
        backtest_result=result,
        testing_prices=result["testing_prices"],
        test_start="2025-10-01",
        test_end="2026-10-01",
        risk_free_rate=0.03,
        fee_per_trade=9.99
    )

    print("\n" + "=" * 75)
    print("BENCHMARK COMPARISON")
    print("=" * 75)

    print(
        comparison["summary"]
        .round(4)
        .to_string()
    )

    print("\nEXCESS RETURNS")
    print("=" * 75)

    summary = comparison["summary"]

    optimized_return = summary.loc[
        "Optimized",
        "Return (%)"
    ]

    for name in [
        "Equal Weight",
        "S&P 500 (VFV)",
        "TSX (XIC)"
    ]:

        benchmark_return = summary.loc[
            name,
            "Return (%)"
        ]

        excess_return = (
            optimized_return - benchmark_return
        )

        print(
            f"Optimized vs {name}: "
            f"{excess_return:+.2f} percentage points"
        )

    print("\nBENCHMARK COMPARISON COMPLETED!")

    from risk_analysis import analyze_risk

    risk = analyze_risk(
        portfolio_values=result["portfolio_values"],
        benchmark_values=comparison[
            "portfolio_values"
        ]["S&P 500 (VFV)"],
        stock_prices=result["testing_prices"],
        investment=result["initial_investment"],
        risk_free_rate=0.03,
        confidence=0.95
    )

    print("\n" + "=" * 60)
    print("ADVANCED RISK ANALYSIS")
    print("=" * 60)

    if risk["beta"] is not None:
        print(f"Beta (vs VFV): {risk['beta']:.4f}")

    if risk["sortino_ratio"] is not None:
        print(
            f"Sortino Ratio: "
            f"{risk['sortino_ratio']:.4f}"
        )

    print(
        f"Daily VaR (95%): "
        f"{risk['var']:.2%}"
    )

    print(
        f"Daily CVaR (95%): "
        f"{risk['cvar']:.2%}"
    )

    print(
        f"VaR Amount: "
        f"${risk['var_amount']:,.2f}"
    )

    print(
        f"CVaR Amount: "
        f"${risk['cvar_amount']:,.2f}"
    )

    print(
        f"Maximum Drawdown: "
        f"{risk['max_drawdown']:.2%}"
    )

    print(f"Win Rate: {risk['win_rate']:.2%}")

    print(f"Best Day: {risk['best_day']:.2%}")

    print(f"Worst Day: {risk['worst_day']:.2%}")

    print(f"Positive Days: {risk['positive_days']}")

    print(f"Negative Days: {risk['negative_days']}")

    print("\nCORRELATION MATRIX")

    print(
        risk["correlation_matrix"]
        .round(3)
        .to_string()
    )

    print("\nRISK ANALYSIS COMPLETED!")