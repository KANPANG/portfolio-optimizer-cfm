import yfinance as yf
import pandas as pd
from functools import lru_cache


@lru_cache(maxsize=512)
def get_stock_info(ticker):
    """
    Retrieve company and sector information.
    """

    ticker = ticker.strip().upper()

    stock = yf.Ticker(ticker)
    info = stock.get_info()

    sector = info.get("sector")
    industry = info.get("industry")

    if not sector:
        raise ValueError(f"Sector information unavailable for {ticker}")

    return {
        "ticker": ticker,
        "company": info.get("longName", ticker),
        "sector": sector,
        "industry": industry or "Unknown",
        "currency": info.get("currency"),
        "market_cap": info.get("marketCap"),
    }


def get_sector_data(tickers):
    """
    Retrieve metadata for multiple stocks.
    """

    results = []

    for ticker in tickers:
        ticker = ticker.strip().upper()

        print(f"Loading sector data for {ticker}...")

        try:
            info = get_stock_info(ticker)
            results.append(info.copy())

        except Exception as error:
            results.append(
                {
                    "ticker": ticker,
                    "company": None,
                    "sector": None,
                    "industry": None,
                    "currency": None,
                    "market_cap": None,
                    "error": str(error),
                }
            )

    return pd.DataFrame(results)


def get_sector_map(tickers):
    """
    Create a ticker-to-sector dictionary.
    """

    data = get_sector_data(tickers)

    if data.empty:
        raise ValueError("No tickers provided.")

    missing = data[data["sector"].isna()]

    if not missing.empty:
        failed = missing["ticker"].tolist()

        raise ValueError(f"Missing sector information for {failed}")

    return dict(zip(data["ticker"], data["sector"]))
