"""Reuse identical adjusted histories only during one analysis."""

from contextvars import ContextVar
from contextlib import contextmanager
from functools import lru_cache
import yfinance as yf

_current = ContextVar("history", default=None)


def _load(symbol, start, end):
    stock = yf.Ticker(symbol)
    frame = stock.history(start=start, end=end, auto_adjust=True)
    currency = None if frame.empty else stock.history_metadata.get("currency")
    return frame, currency


@contextmanager
def snapshot():
    token = _current.set(lru_cache(maxsize=80)(_load))
    try:
        yield
    finally:
        _current.reset(token)


def history(symbol, start, end):
    frame, currency = (_current.get() or _load)(symbol, str(start), str(end))
    return frame.copy(), currency
