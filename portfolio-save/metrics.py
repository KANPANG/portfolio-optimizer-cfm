import numpy as np
import pandas as pd


TRADING_DAYS = 252


def calculate_returns(prices):
    """Calculate daily percentage returns."""

    return prices.pct_change(fill_method=None).dropna()


def annualized_return(returns):
    """Calculate annualized arithmetic mean returns."""

    return returns.mean() * TRADING_DAYS


def annualized_volatility(returns):
    """Calculate annualized volatility."""

    return returns.std() * np.sqrt(TRADING_DAYS)


def sharpe_ratio(returns, risk_free_rate=0.03):
    """Calculate the annualized Sharpe ratio."""

    annual_return = annualized_return(returns)
    volatility = annualized_volatility(returns)

    return (annual_return - risk_free_rate) / volatility.replace(
        0, np.nan
    )


def covariance_matrix(returns):
    """Calculate annualized covariance matrix."""

    return returns.cov() * TRADING_DAYS


def cumulative_return(returns):
    """Calculate cumulative returns over time."""

    return (1 + returns).cumprod() - 1


def calculate_metrics(prices):
    """Generate a summary of financial metrics."""

    returns = calculate_returns(prices)

    if len(returns) < 2:
        raise ValueError("Insufficient price history")

    metrics = pd.DataFrame({
        "Annual Return (%)": annualized_return(returns) * 100,
        "Volatility (%)": annualized_volatility(returns) * 100,
        "Sharpe Ratio": sharpe_ratio(returns),
        "Total Return (%)": cumulative_return(returns).iloc[-1] * 100
    })

    return metrics.round(4)


# Test the functions
if __name__ == "__main__":

    from market_data import get_stock_prices

    tickers = ["AAPL", "MSFT", "NVDA", "RY.TO", "TD.TO"]

    prices = get_stock_prices(
        tickers,
        "2024-01-01",
        "2026-01-01"
    )

    returns = calculate_returns(prices)

    print("\nDaily Returns:")
    print(returns.head())

    print("\nFinancial Metrics:")
    print(calculate_metrics(prices).to_string())

    print("\nCovariance Matrix:")
    print(covariance_matrix(returns).round(4))