from screening import screen_stocks
from sector_data import get_sector_map
from market_data import get_stock_prices
from optimizer import optimize_portfolio


tickers = [
    # Technology
    "AAPL", "MSFT", "NVDA", "AMD", "AVGO",
    "SHOP.TO",

    # Financial Services
    "RY.TO", "TD.TO", "BMO.TO", "BNS.TO",
    "JPM", "GS",

    # Communication Services
    "GOOGL", "META", "NFLX",

    # Consumer
    "AMZN", "WMT", "COST", "MCD", "KO",

    # Energy
    "ENB.TO", "CNQ.TO", "SU.TO", "XOM",

    # Healthcare
    "JNJ", "PFE", "UNH",

    # Industrials
    "CAT", "UPS", "CNR.TO"
]

start_date = "2024-01-01"
end_date = "2026-01-01"


def run_test():

    print("\nSTEP 1 - STOCK SCREENING")
    print("=" * 55)

    screening = screen_stocks(
        tickers,
        start_date,
        end_date
    )

    eligible = screening.loc[
        screening["eligible"],
        "ticker"
    ].tolist()

    rejected = screening.loc[
        ~screening["eligible"],
        ["ticker", "reason"]
    ]

    print(f"\nTotal Candidates: {len(tickers)}")
    print(f"Eligible Stocks: {len(eligible)}")

    if not rejected.empty:
        print("\nRejected Stocks:")
        print(rejected.to_string(index=False))

    if len(eligible) < 10:
        raise ValueError("Not enough eligible stocks.")

    print("\nSTEP 2 - SECTOR DETECTION")
    print("=" * 55)

    sectors = get_sector_map(eligible)

    print(f"Unique Sectors: {len(set(sectors.values()))}")

    print("\nSTEP 3 - MARKET DATA")
    print("=" * 55)

    prices = get_stock_prices(
        eligible,
        start_date,
        end_date
    )

    print(f"Dataset Shape: {prices.shape}")

    strategies = [
        "max_return",
        "min_volatility",
        "max_sharpe"
    ]

    print("\nSTEP 4 - PORTFOLIO OPTIMIZATION")

    for strategy in strategies:

        result = optimize_portfolio(
            prices=prices,
            strategy=strategy,
            max_weight=0.15,
            risk_free_rate=0.03,
            sectors=sectors,
            max_sector_weight=0.40,
            min_holdings=10,
            max_holdings=20,
            min_weight=0.01
        )

        print("\n" + "=" * 55)
        print(strategy.upper())
        print("=" * 55)

        selected = {
            ticker: weight
            for ticker, weight in result["weights"].items()
            if weight > 1e-6
        }

        print("\nSelected Stocks:")

        for ticker, weight in sorted(
            selected.items(),
            key=lambda x: x[1],
            reverse=True
        ):
            print(f"{ticker:<12} {weight:.2%}")

        print("\nSector Allocation:")

        for sector, weight in result["sector_weights"].items():
            if weight > 1e-6:
                print(f"{sector:<28} {weight:.2%}")

        print("\nPortfolio Metrics:")

        print(f"Annual Return: {result['annual_return']:.2%}")
        print(f"Volatility: {result['volatility']:.2%}")

        if result["sharpe_ratio"] is not None:
            print(f"Sharpe Ratio: {result['sharpe_ratio']:.4f}")

        print(f"Holdings: {len(selected)}")
        print(f"Total Weight: {sum(selected.values()):.2%}")
        print(f"Minimum Weight: {min(selected.values()):.2%}")
        print(f"Maximum Weight: {max(selected.values()):.2%}")

        print("\nConstraint Validation:")

        assert 10 <= len(selected) <= 20
        assert min(selected.values()) >= 0.01 - 1e-6
        assert max(selected.values()) <= 0.15 + 1e-6
        assert abs(sum(selected.values()) - 1) < 1e-6
        assert max(result["sector_weights"].values()) <= 0.40 + 1e-6

        print("Holdings Limit: PASSED")
        print("Stock Weight Limit: PASSED")
        print("Sector Weight Limit: PASSED")
        print("Total Weight: PASSED")

    print("\nALL PORTFOLIO TESTS PASSED!")


if __name__ == "__main__":
    run_test()