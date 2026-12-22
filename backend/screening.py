import numpy as np
import pandas as pd
import yfinance as yf


def screen_stock(
    ticker,
    start_date,
    end_date,
    min_volume=5000,
    min_trading_days=18,
    min_months=12
):
    """
    Check whether a stock meets the screening criteria.
    """

    ticker = ticker.strip().upper()

    result = {
        "ticker": ticker,
        "eligible": False,
        "currency": None,
        "average_volume": None,
        "trading_days": 0,
        "reason": None
    }

    if not ticker:
        result["reason"] = "Empty ticker"
        return result

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)

    if start >= end:
        raise ValueError("Invalid date range")

    try:
        stock = yf.Ticker(ticker)

        data = stock.history(
            start=start_date,
            end=end_date,
            auto_adjust=True
        )

        # 1. Check data availability
        if data.empty:
            result["reason"] = "No historical data"
            return result

        data.index = data.index.tz_localize(None)

        # 2. Check currency
        currency = stock.history_metadata.get("currency")

        result["currency"] = currency

        if currency not in ["USD", "CAD"]:
            result["reason"] = "Unsupported currency"
            return result

        # 3. Remove invalid observations
        valid = data[
            np.isfinite(data["Close"])
            & np.isfinite(data["Volume"])
            & (data["Close"] > 0)
            & (data["Volume"] > 0)
        ].copy()

        if valid.empty:
            result["reason"] = "No valid trading data"
            return result

        result["trading_days"] = len(valid)

        # 4. Check average daily volume
        average_volume = valid["Volume"].mean()

        result["average_volume"] = round(
            float(average_volume), 2
        )

        if average_volume < min_volume:
            result["reason"] = "Insufficient trading volume"
            return result

        # 5. Identify complete calendar months
        first_month = start.to_period("M")

        if start.day != 1:
            first_month += 1

        last_month = end.to_period("M") - 1

        expected_months = pd.period_range(
            first_month,
            last_month,
            freq="M"
        )

        if len(expected_months) < min_months:
            result["reason"] = "Insufficient historical period"
            return result

        # 6. Check monthly trading days
        monthly_days = (
            valid.groupby(valid.index.to_period("M"))
            .size()
            .reindex(expected_months, fill_value=0)
        )

        failed_months = monthly_days[
            monthly_days < min_trading_days
        ]

        if not failed_months.empty:
            result["reason"] = (
                f"Insufficient trading days in "
                f"{len(failed_months)} month(s)"
            )
            return result

        # Passed all screening criteria
        result["eligible"] = True
        result["reason"] = "Passed"

        return result

    except Exception as error:
        result["reason"] = f"Data error: {error}"
        return result


def screen_stocks(
    tickers,
    start_date,
    end_date,
    min_volume=5000,
    min_trading_days=18,
    min_months=12
):
    """
    Screen multiple stocks and return a summary.
    """

    results = []

    tickers = list(dict.fromkeys(
        ticker.strip().upper()
        for ticker in tickers
    ))

    for ticker in tickers:

        print(f"Screening {ticker}...")

        result = screen_stock(
            ticker,
            start_date,
            end_date,
            min_volume,
            min_trading_days,
            min_months
        )

        results.append(result)

    return pd.DataFrame(results)


# Test the screening module
if __name__ == "__main__":

    tickers = [
        "AAPL",
        "MSFT",
        "NVDA",
        "AMZN",
        "GOOGL",
        "META",
        "RY.TO",
        "TD.TO",
        "SHOP.TO",
        "ENB.TO",
        "INVALIDXYZ123"
    ]

    results = screen_stocks(
        tickers,
        "2024-01-01",
        "2026-01-01"
    )

    print("\nStock Screening Results")
    print("=" * 80)

    print(results.to_string(index=False))

    eligible = results[
        results["eligible"]
    ]["ticker"].tolist()

    rejected = results[
        ~results["eligible"]
    ]["ticker"].tolist()

    print("\nEligible Stocks:")
    print(eligible)

    print("\nRejected Stocks:")
    print(rejected)

    print(f"\nTotal Screened: {len(results)}")
    print(f"Total Eligible: {len(eligible)}")
    print(f"Total Rejected: {len(rejected)}")