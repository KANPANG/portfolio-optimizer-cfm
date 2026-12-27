import re, time, json


def company_search(q):
    import yfinance as yf

    rows = yf.Search(q, max_results=30, news_count=0, lists_count=0, timeout=10).quotes
    out = {}
    for item in rows:
        symbol = str(item.get("symbol", "")).upper()
        if item.get("quoteType") != "EQUITY" or not re.fullmatch(
            r"[A-Z0-9][A-Z0-9.-]{0,19}", symbol
        ):
            continue
        ex = item.get("exchange")
        if ex in ("TOR", "VAN", "CNQ", "NEO") or symbol.endswith(
            (".TO", ".V", ".CN", ".NE")
        ):
            market = "Canada"
        elif ex in ("NYQ", "NMS", "NCM", "NGM", "ASE", "PCX", "BTS", "NYE"):
            market = "US"
        else:
            continue
        out[symbol] = dict(
            symbol=symbol,
            market=market,
            name=item.get("longname") or item.get("shortname") or symbol,
            industry=item.get("industry"),
            sector=item.get("sector"),
        )
    return list(out.values())


# A read-only, local snapshot. One refresh per process, shared across tabs.
import threading, math
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

UNIVERSE = [
    "NVDA",
    "AMD",
    "AVGO",
    "MU",
    "INTC",
    "QCOM",
    "MSFT",
    "SHOP.TO",
    "ADBE",
    "CRM",
    "AAPL",
    "DELL",
    "RY.TO",
    "TD.TO",
    "BMO.TO",
    "BNS.TO",
    "CM.TO",
    "NA.TO",
    "JPM",
    "GS",
    "MS",
    "BLK",
    "V",
    "MA",
    "AMZN",
    "HD",
    "MCD",
    "SBUX",
    "TSLA",
    "F",
    "WMT",
    "COST",
    "KO",
    "PEP",
    "GOOGL",
    "META",
    "NFLX",
    "DIS",
    "BCE.TO",
    "T.TO",
    "ENB.TO",
    "TRP.TO",
    "CNQ.TO",
    "SU.TO",
    "XOM",
    "CVX",
    "JNJ",
    "PFE",
    "LLY",
    "UNH",
    "CAT",
    "DE",
    "UPS",
    "FDX",
    "CNR.TO",
    "CP.TO",
    "NEE",
    "DUK",
    "FTS.TO",
    "PLD",
    "O",
    "SPG",
    "AEM.TO",
    "NEM",
    "LIN",
    "APD",
]
_lock = threading.Lock()
_snapshot = dict(rows={}, busy=False, fetched=None, next_time=0)


def positive(v):
    try:
        v = float(v)
        if math.isfinite(v) and v > 0:
            return v
    except (ValueError, TypeError):
        pass


def stock_row(symbol, fx):
    import yfinance as yf
    import pandas as pd

    stock = yf.Ticker(symbol)
    bars = stock.history(period="2y", interval="1d", auto_adjust=False, timeout=10)
    bars = bars.sort_index().dropna(subset=["Close"])
    if bars.empty:
        return
    close = bars["Close"]
    last = close.index[-1]
    cad = symbol.endswith(".TO")
    row = dict(
        date=last.date().isoformat(),
        price=positive(close.iloc[-1]),
        currency="CAD" if cad else "USD",
        cap=None,
        size=None,
        changes={},
    )
    if not row["price"]:
        return
    for label, offset in [
        ("1D", None),
        ("1W", pd.DateOffset(weeks=1)),
        ("1M", pd.DateOffset(months=1)),
        ("1Y", pd.DateOffset(years=1)),
    ]:
        base = close.iloc[:-1] if offset is None else close.loc[: last - offset]
        if not base.empty and positive(base.iloc[-1]):
            row["changes"][label] = round(
                100 * (row["price"] / float(base.iloc[-1]) - 1), 2
            )
    try:
        meta = stock.get_info()
        if meta.get("currency") == row["currency"]:
            row["cap"] = positive(meta.get("marketCap"))
            if row["cap"] and (cad or fx):
                row["size"] = row["cap"] if cad else row["cap"] * fx
    except Exception:
        pass
    return row


def refresh_map():
    try:
        import yfinance as yf

        try:
            fx = positive(
                yf.Ticker("CAD=X")
                .history(period="5d", timeout=8)["Close"]
                .dropna()
                .iloc[-1]
            )
        except Exception:
            fx = None

        def load(symbol):
            try:
                row = stock_row(symbol, fx)
                if row:
                    with _lock:
                        _snapshot["rows"][symbol] = row
            except Exception:
                pass

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(load, UNIVERSE))
    finally:
        with _lock:
            _snapshot.update(
                busy=False,
                fetched=datetime.now(timezone.utc).isoformat(),
                next_time=time.monotonic() + (900 if _snapshot["rows"] else 60),
            )


def map_data():
    with _lock:
        if not _snapshot["busy"] and time.monotonic() >= _snapshot["next_time"]:
            _snapshot.update(busy=True, rows={}, fetched=None)
            threading.Thread(target=refresh_map, daemon=True).start()
        return json.dumps(
            {k: _snapshot[k] for k in ("rows", "busy", "fetched")}, allow_nan=False
        ).encode()
