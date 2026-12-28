"""Compare fixed and rolling allocations on a shared CAD trading calendar."""

import numpy as np
import pandas as pd

from smart import review
from history_cache import snapshot
from market_data import get_stock_prices
from optimizer import optimize_portfolio
from screening import screen_stocks
from sector_data import get_sector_map
from transaction_costs import to_cents, calculate_transaction_costs

INTERVALS = {"Hold": 0, "Monthly": 1, "Quarterly": 3, "Semiannual": 6, "Smart": 1}


def allocate(current, capital, weights, fee):
    # Solve for the order count after commissions. Unchanged positions are free.
    for count in range(len(weights) + 1):
        available = capital - count * fee
        if available <= 0:
            break
        target = available * weights
        delta = target - current
        if np.count_nonzero(abs(delta) > 1e-7) == count:
            return target, delta, count * fee
    raise ValueError(
        "Cannot fund exact target orders. Reduce the fee or increase capital."
    )


def optimize(q, prices, sectors):
    options = q.model_dump(
        include={
            "strategy",
            "min_holdings",
            "max_holdings",
            "min_weight",
            "max_weight",
            "max_sector_weight",
            "risk_free_rate",
        }
    )
    return optimize_portfolio(prices, sectors=sectors, **options)


def fit(q, prices, sectors, initial_metrics=None):
    result = optimize(q, prices, sectors)
    if initial_metrics is not None:
        initial_metrics.update(result)
    weights = np.array([result["weights"][t] for t in prices.columns])
    weights[weights < 1e-6] = 0
    return weights / weights.sum()


def schedule(q, prices, sectors, dates, step=1, initial_metrics=None):
    start = pd.Timestamp(q.test_start)
    targets = {}
    for month in range(0, 120, step or 120):
        offset = pd.DateOffset(months=month)
        due = start + offset
        i = dates.searchsorted(due)
        if i >= len(dates) - 1:
            break
        if dates[i] - due > pd.Timedelta(days=10) or i in targets:
            raise ValueError(f"No reliable shared close near {due.date()}.")
        left = pd.Timestamp(q.train_start) + offset
        cutoff = pd.Timestamp(q.train_end) + offset
        window = prices.loc[(prices.index >= left) & (prices.index < cutoff)]
        if len(window) < 20 or cutoff - window.index[-1] > pd.Timedelta(days=10):
            raise ValueError(f"Insufficient training history before {cutoff.date()}.")
        weights = fit(q, window, sectors, initial_metrics if not month else None)
        targets[i] = (month, window.index[0], window.index[-1], weights)
    return targets


def simulate(test, targets, interval, initial, fee, smart=None, sectors=None):
    shares = np.zeros(test.shape[1])
    previous = np.zeros(test.shape[1])
    gains = np.zeros(test.shape[1])
    events, values = [], []
    for i, row in enumerate(test.to_numpy()):
        current = shares * row
        if i:
            gains += current - previous
        nav = float(current.sum()) if i else initial
        if i in targets:
            month, first, last, weights = targets[i]
            if not month or (interval and month % interval == 0):
                decision = {}
                if i and smart is not None:
                    after, delta, cost, decision = review(
                        current, weights, fee, smart, test.columns, sectors
                    )
                    weights = after / (nav - cost)
                else:
                    after, delta, cost = allocate(current, nav, weights, fee)
                shares = after / row
                orders = [
                    dict(symbol=t, change=d, before=c / nav, target=w)
                    for t, d, c, w in zip(test.columns, delta, current, weights)
                    if abs(d) > 1e-7
                ]
                events.append(
                    dict(
                        date=str(test.index[i].date()),
                        train_first=str(first.date()),
                        train_last=str(last.date()),
                        before=nav,
                        after=nav - cost,
                        fees=cost,
                        orders=orders,
                        **decision,
                        positions={t: a for t, a in zip(test.columns, after) if a > 0},
                        turnover=0 if not i else abs(weights - current / nav).sum() / 2,
                    )
                )
                nav -= cost
        previous = shares * row
        values.append(nav)
    path = np.array([initial, *values])
    return dict(
        values=values,
        attribution={
            t: dict(
                initial=events[0]["positions"].get(t, 0),
                ending=a,
                gain=g,
                contribution=g / initial,
            )
            for t, a, g in zip(test.columns, previous, gains)
            if any(t in e["positions"] for e in events)
        },
        events=events,
        fees=sum(e["fees"] for e in events),
        turnover=sum(e["turnover"] for e in events),
        total_return=values[-1] / initial - 1,
        drawdown=(path / np.maximum.accumulate(path) - 1).min(),
    )


@snapshot()
def engine(q, compare=False):
    if (q.test_end - q.test_start).days > 3653 or (
        q.test_end - q.train_start
    ).days > 7306:
        raise ValueError("Use up to 10 test years and 20 years overall.")
    screen = screen_stocks(q.tickers, str(q.train_start), str(q.train_end))
    if screen["reason"].str.startswith("Data error").any():
        raise ValueError("Screening data unavailable. Retry later.")
    stocks = screen.loc[screen.eligible, "ticker"].tolist()
    if len(stocks) < q.min_holdings:
        raise ValueError("Too few eligible stocks in the initial training period.")
    prices = get_stock_prices(stocks, str(q.train_start), str(q.test_end))
    test = prices.loc[prices.index >= pd.Timestamp(q.test_start)]
    if len(test) < 3 or pd.Timestamp(q.test_end) - test.index[-1] > pd.Timedelta(
        days=10
    ):
        raise ValueError("Insufficient shared prices. Check the test end date.")
    if test.index.to_series().diff().max() > pd.Timedelta(days=10):
        raise ValueError(
            "Long gap in shared trading dates. Review candidate histories."
        )
    sectors = get_sector_map(stocks)
    metrics = {}
    targets = schedule(
        q,
        prices,
        sectors,
        test.index,
        1 if compare else INTERVALS[q.frequency],
        metrics,
    )
    fee = to_cents(q.fee_per_trade) / 100
    initial = to_cents(q.investment) / 100
    if not compare:
        run = simulate(
            test,
            targets,
            INTERVALS[q.frequency],
            initial,
            fee,
            q if q.frequency == "Smart" else None,
            sectors,
        )
        train = prices.loc[prices.index < pd.Timestamp(q.train_end)]
        return report(q, run, train, test, sectors, screen, initial, fee, metrics)
    runs = {
        name: simulate(
            test,
            targets,
            interval,
            initial,
            fee,
            q if name == "Smart" else None,
            sectors,
        )
        for name, interval in INTERVALS.items()
    }
    return dict(
        parameters=q.model_dump(mode="json"),
        currency="CAD",
        dates=test.index.strftime("%Y-%m-%d").tolist(),
        runs=runs,
        stocks=stocks,
        fee=fee,
        initial=initial,
    )


def compare_schedules(q):
    return engine(q, compare=True)


def report(q, run, train, test, sectors, screen, initial, fee, metrics):
    entry = run["events"][0]
    selected = list(entry["positions"])
    weights = {k: v / entry["after"] for k, v in entry["positions"].items()}
    costs = calculate_transaction_costs(weights, initial, fee)
    # Fractional order amounts retain full precision throughout the ledger.
    for k, amount in entry["positions"].items():
        costs["allocation"][k]["investment_amount"] = amount
    series = pd.Series(run["values"], index=test.index)
    returns = series.pct_change(fill_method=None).dropna()
    annual = returns.mean() * 252
    vol = returns.std() * np.sqrt(252)
    return dict(
        strategy=q.strategy,
        frequency=q.frequency,
        initial_investment=initial,
        final_value=series.iloc[-1],
        profit_loss=series.iloc[-1] - initial,
        portfolio_values=series,
        daily_returns=returns,
        daily_volatility=returns.std(),
        annual_return=annual,
        annual_volatility=vol,
        sharpe_ratio=(annual - q.risk_free_rate) / vol if vol > 1e-12 else None,
        total_return=run["total_return"],
        drawdown=series / series.cummax().clip(lower=initial) - 1,
        max_drawdown=run["drawdown"],
        entry_fee=entry["fees"],
        transaction_cost=run["fees"],
        holdings=len(selected),
        weights=weights,
        sector_weights=metrics["sector_weights"],
        sectors={t: sectors[t] for t in selected},
        all_sectors=sectors,
        training_prices=train[selected],
        testing_prices=test[selected],
        training_metrics=metrics,
        screening=screen,
        costs=costs,
        events=run["events"],
        turnover=run["turnover"],
        attribution=run["attribution"],
    )
