// Keep the form usable without loading simulation results.
const defaults = {
  "tickers": [
    "AAPL",
    "MSFT",
    "NVDA",
    "AMD",
    "AVGO",
    "SHOP.TO",
    "RY.TO",
    "TD.TO",
    "BMO.TO",
    "BNS.TO",
    "JPM",
    "GS",
    "GOOGL",
    "META",
    "NFLX",
    "AMZN",
    "WMT",
    "COST",
    "MCD",
    "KO",
    "ENB.TO",
    "CNQ.TO",
    "SU.TO",
    "XOM",
    "JNJ",
    "PFE",
    "UNH",
    "CAT",
    "UPS",
    "CNR.TO"
  ],
  "train_start": "2023-10-01",
  "train_end": "2025-10-01",
  "test_start": "2025-10-01",
  "test_end": "2026-10-01",
  "investment": 10000,
  "strategy": "max_sharpe",
  "max_weight": 0.15,
  "max_sector_weight": 0.4,
  "min_holdings": 10,
  "max_holdings": 20,
  "min_weight": 0.01,
  "risk_free_rate": 0.03,
  "fee_per_trade": 9.99,
  "confidence": 0.95,
  "num_points": 50
};

let sampleRequest;
function loadSamples() {
  if (!sampleRequest) {
    sampleRequest = fetch("/static/examples.json", {signal: AbortSignal.timeout(15000)})
      .then(response => {
        if (!response.ok) throw Error();
        return response.json();
      })
      .then(data => {
        for (const key of strategyOrder) {
          if (data?.[key]?.parameters?.strategy !== key ||
              !data[key].backtest?.portfolio_values?.length) throw Error();
        }
        return data;
      })
      .catch(() => {
        sampleRequest = undefined;
        throw Error("Could not load the examples. Check your connection and retry.");
      });
  }
  return sampleRequest;
}
