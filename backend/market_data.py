import pandas as pd
import yfinance as yf


def get_stock_prices(tickers, start_date, end_date):
    """
    Download adjusted closing prices and convert USD prices to CAD.
    """

    prices = pd.DataFrame()
    exchange_rate = None

    for ticker in tickers:
        ticker = ticker.strip().upper()

        stock = yf.Ticker(ticker)

        data = stock.history(
            start=start_date,
            end=end_date,
            auto_adjust=True
        )

        if data.empty:
            raise ValueError(f"No data available for {ticker}")

        close = data["Close"].copy()
        close.index = close.index.tz_localize(None)

        currency = stock.history_metadata.get("currency")

        # Convert USD prices to CAD
        if currency == "USD":

            if exchange_rate is None:
                fx_data = yf.Ticker("CAD=X").history(
                    start=start_date,
                    end=end_date,
                    auto_adjust=True
                )

                if fx_data.empty:
                    raise ValueError("Exchange rate unavailable")

                exchange_rate = fx_data["Close"].copy()
                exchange_rate.index = (
                    exchange_rate.index.tz_localize(None)
                )

            close = close * exchange_rate.reindex(
                close.index,
                method="ffill"
            )

        elif currency != "CAD":
            raise ValueError(
                f"Unsupported currency for {ticker}: {currency}"
            )

        prices[ticker] = close

    prices = prices.dropna()

    if prices.empty:
        raise ValueError("No overlapping trading dates")

    return prices


# Test the function
if __name__ == "__main__":

    tickers = ["AAPL", "MSFT", "NVDA", "RY.TO", "TD.TO"]

    prices = get_stock_prices(
        tickers,
        "2024-01-01",
        "2026-01-01"
    )

    print("Historical Stock Prices (CAD)")
    print(prices.head())

    print("\nLatest Prices in Selected Period")
    print(prices.tail())

    print("\nDataset Shape")
    print(prices.shape)