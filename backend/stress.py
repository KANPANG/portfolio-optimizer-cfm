"""Replay fixed initial allocations over explicit close-to-close windows."""

from datetime import date, timedelta
import math
import re
from history_cache import history, snapshot
from market_data import get_stock_prices

WINDOWS = {
    "2008": ("2007-12-31", "2008-12-31"),
    "2020": ("2020-02-19", "2020-03-23"),
    "2022": ("2021-12-31", "2022-12-30"),
}


def replay(body):
    if not isinstance(body, dict):
        raise ValueError()
    tickers = body.get("symbols")
    key = body.get("window")
    if (
        not isinstance(key, str)
        or key not in WINDOWS
        or not isinstance(tickers, list)
        or not 1 <= len(tickers) <= 30
    ):
        raise ValueError()
    if any(
        not isinstance(t, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,19}", t)
        for t in tickers
    ):
        raise ValueError()
    start, end = WINDOWS[key]
    stop = (date.fromisoformat(end) + timedelta(days=1)).isoformat()
    returns = {}
    with snapshot():
        for t in dict.fromkeys(tickers):
            try:
                prices = get_stock_prices([t], start, stop)[t]
                if (
                    prices.index[0].date().isoformat() != start
                    or prices.index[-1].date().isoformat() != end
                ):
                    continue
                # Require observed FX at both endpoints, even if the market helper filled a gap.
                _, currency = history(t, start, stop)
                if currency == "USD":
                    fx = history("CAD=X", start, stop)[0]["Close"].dropna()
                    if not {start, end}.issubset(set(fx.index.strftime("%Y-%m-%d"))):
                        continue
                change = float(prices.iloc[-1] / prices.iloc[0] - 1)
                if math.isfinite(change):
                    returns[t] = change
            except Exception:
                continue
    return dict(start=start, end=end, returns=returns)
