import numpy as np
import pandas as pd


def calculate_beta(portfolio_returns, benchmark_returns):

    data = pd.concat(
        [portfolio_returns, benchmark_returns],
        axis=1
    ).dropna()

    if len(data) < 2:
        raise ValueError("Insufficient data for Beta.")

    covariance = data.iloc[:, 0].cov(data.iloc[:, 1])
    market_variance = data.iloc[:, 1].var()

    if market_variance < 1e-12:
        return None

    return float(covariance / market_variance)


def calculate_sortino_ratio(
    returns,
    risk_free_rate=0.03
):

    daily_target = risk_free_rate / 252

    excess_returns = returns - daily_target

    downside_returns = np.minimum(
        excess_returns,
        0
    )

    downside_deviation = np.sqrt(
        np.mean(downside_returns ** 2)
    )

    if downside_deviation < 1e-12:
        return None

    return float(
        excess_returns.mean()
        / downside_deviation
        * np.sqrt(252)
    )


def calculate_var(returns, confidence=0.95):

    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence level.")

    return float(
        -returns.quantile(1 - confidence)
    )


def calculate_cvar(returns, confidence=0.95):

    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence level.")

    threshold = returns.quantile(
        1 - confidence
    )

    tail_returns = returns[
        returns <= threshold
    ]

    return float(-tail_returns.mean())


def calculate_max_drawdown(values, investment):

    running_peak = values.cummax().clip(
        lower=investment
    )

    drawdown = values / running_peak - 1

    return float(drawdown.min())


def calculate_win_rate(returns):

    return float((returns > 0).mean())


def calculate_correlation_matrix(prices):

    returns = prices.pct_change(
        fill_method=None
    ).dropna()

    return returns.corr()


def analyze_risk(
    portfolio_values,
    benchmark_values,
    stock_prices,
    investment,
    risk_free_rate=0.03,
    confidence=0.95
):

    if investment <= 0:
        raise ValueError("Invalid investment amount.")

    portfolio_returns = portfolio_values.pct_change(
        fill_method=None
    ).dropna()

    benchmark_returns = benchmark_values.pct_change(
        fill_method=None
    ).dropna()

    if len(portfolio_returns) < 2:
        raise ValueError("Insufficient return data.")

    if not np.isfinite(portfolio_returns).all():
        raise ValueError("Invalid portfolio returns.")

    beta = calculate_beta(
        portfolio_returns,
        benchmark_returns
    )

    sortino = calculate_sortino_ratio(
        portfolio_returns,
        risk_free_rate
    )

    var = calculate_var(
        portfolio_returns,
        confidence
    )

    cvar = calculate_cvar(
        portfolio_returns,
        confidence
    )

    max_drawdown = calculate_max_drawdown(
        portfolio_values,
        investment
    )

    win_rate = calculate_win_rate(
        portfolio_returns
    )

    correlation = calculate_correlation_matrix(
        stock_prices
    )

    return {
        "beta": beta,
        "sortino_ratio": sortino,
        "var": var,
        "cvar": cvar,
        "var_amount": var * investment,
        "cvar_amount": cvar * investment,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "best_day": float(portfolio_returns.max()),
        "worst_day": float(portfolio_returns.min()),
        "positive_days": int(
            (portfolio_returns > 0).sum()
        ),
        "negative_days": int(
            (portfolio_returns < 0).sum()
        ),
        "correlation_matrix": correlation
    }