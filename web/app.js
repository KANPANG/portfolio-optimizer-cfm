function setPalette(value) {
  if (!["Bordeaux", "Delft", "Espresso", "Midnight"].includes(value)) return;
  document.body.dataset.palette = value;
  for (const select of document.querySelectorAll(".themes"))
    select.value = value;
  try {
    localStorage.setItem("cp-espresso90-palette", value);
  } catch {}
}
try {
  setPalette(localStorage.getItem("cp-espresso90-palette"));
} catch {}

const $ = (id) => document.getElementById(id),
  api = "/api",
  form = $("params");
const labels = {
  max_sharpe: "Maximum Sharpe",
  min_volatility: "Minimum volatility",
  max_return: "Maximum return",
};
function enter(on) {
  $("cover").classList.toggle("away", on);
  $("cover").inert = on;
  $("lab").inert = !on;
  document.body.style.overflow = on ? "auto" : "hidden";
  window.scrollTo(0, 0);
}
enter(false);
const fields = [
  ["min_holdings", "Min holdings"],
  ["max_holdings", "Max holdings"],
  ["min_weight", "Min stock %"],
  ["max_weight", "Max stock %"],
  ["max_sector_weight", "Sector cap %"],
  ["risk_free_rate", "Risk-free %"],
  ["fee_per_trade", "Fee / trade · $"],
  ["confidence", "Confidence %"],
  ["num_points", "Frontier points"],
];
for (const k of ["train_start", "train_end", "test_start", "test_end"])
  $("dates").insertAdjacentHTML(
    "beforeend",
    `<label>${k.replace("train", "Training").replace("test", "Backtest").replace("_", " ")}<input type="date" required name="${k}" value="${defaults[k]}"></label>`,
  );
for (const [k, t] of fields)
  $("limits").insertAdjacentHTML(
    "beforeend",
    `<label>${t}<input type="number" required name="${k}" step="${k.includes("holdings") || k === "num_points" ? 1 : 0.01}" min="0" value="${t.includes("%") ? defaults[k] * 100 : defaults[k]}"></label>`,
  );
const smartDefaults = {drift_threshold:0.03,min_trade:100,turnover_limit:0.2,fee_penalty:1};
const smartPercent = ["drift_threshold","turnover_limit"];
function showRules(){ $("smartRules").open = form.elements.frequency.value==="Smart"; }
form.elements.frequency.addEventListener("change",showRules);
form.addEventListener("reset",()=>setTimeout(showRules,0));
function payload(o, screen) {
  o.tickers = o.tickers
    .trim()
    .toUpperCase()
    .split(/[\s,;]+/)
    .filter(Boolean);
  if (
    !o.tickers.length ||
    o.tickers.length > 30 ||
    new Set(o.tickers).size !== o.tickers.length
  )
    throw Error("Enter 1–30 unique tickers.");
  if (screen)
    return {
      tickers: o.tickers,
      start_date: o.train_start,
      end_date: o.train_end,
    };
  for (const [k, t] of fields)
    o[k] = Number(o[k]) / (t.includes("%") ? 100 : 1);
  for(const key of Object.keys(smartDefaults))
    o[key]=Number(o[key])/(smartPercent.includes(key)?100:1);
  o.investment = Number(o.investment);
  if (o.min_holdings > o.tickers.length)
    throw Error(
      "Reduce minimum holdings under Holdings, sectors & fees or add more tickers.",
    );
  if (Math.min(o.max_holdings, o.tickers.length) * o.max_weight < 0.99999999)
    throw Error(
      "The stock cap cannot cover 100%. Raise the cap or allow more holdings.",
    );
  return o;
}
const esc = (x) =>
  String(x ?? "—")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
const num = (x) =>
    x == null
      ? "—"
      : Number(x).toLocaleString("en-CA", {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        }),
  money = (x) => (x == null ? "—" : "$" + num(x)),
  pct = (x) => (x == null ? "—" : num(x * 100) + "%");
const table = (heads, rows) =>
  '<div class="scroll"><table><thead><tr>' +
  heads.map((x) => "<th>" + esc(x) + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (row) =>
        "<tr>" + row.map((x) => "<td>" + esc(x) + "</td>").join("") + "</tr>",
    )
    .join("") +
  "</tbody></table></div>";
function stats(pairs) {
  return (
    '<div class="stats">' +
    pairs
      .map(
        ([k, v, c]) =>
          `<div><small>${esc(k)}</small><b class="${c || ""}">${esc(v)}</b></div>`,
      )
      .join("") +
    "</div>"
  );
}
function screened(a) {
  return (
    "<h3>" +
    a.filter((x) => x.eligible).length +
    " of " +
    a.length +
    " eligible</h3>" +
    table(
      ["Symbol", "Result", "Currency", "Avg volume", "Days"],
      a.map((x) => [
        x.ticker,
        x.eligible ? "Passed" : x.reason,
        x.currency,
        num(x.average_volume),
        x.trading_days,
      ]),
    )
  );
}
let result, source;
