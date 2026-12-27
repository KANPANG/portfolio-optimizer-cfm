const directory = {
  INTC: "Intel",
  QCOM: "Qualcomm",
  ADBE: "Adobe",
  CRM: "Salesforce",
  DELL: "Dell Technologies",
  MS: "Morgan Stanley",
  BLK: "BlackRock",
  HD: "Home Depot",
  F: "Ford Motor",
  PEP: "PepsiCo",
  "TRP.TO": "TC Energy",
  CVX: "Chevron",
  LLY: "Eli Lilly",
  DE: "Deere & Company",
  FDX: "FedEx",
  NEE: "NextEra Energy",
  DUK: "Duke Energy",
  "FTS.TO": "Fortis",
  PLD: "Prologis",
  O: "Realty Income",
  SPG: "Simon Property Group",
  "AEM.TO": "Agnico Eagle Mines",
  NEM: "Newmont",
  LIN: "Linde",
  APD: "Air Products and Chemicals",

  AAPL: "Apple|",
  MSFT: "Microsoft|",
  NVDA: "NVIDIA|",
  AMD: "Advanced Micro Devices|",
  AVGO: "Broadcom|",
  "SHOP.TO": "Shopify|",
  "RY.TO": "Royal Bank of Canada|RBC ",
  "TD.TO": "Toronto-Dominion Bank|TD ",
  "BMO.TO": "Bank of Montreal|",
  "BNS.TO": "Scotiabank|Bank of Nova Scotia ",
  JPM: "JPMorgan Chase|",
  GS: "Goldman Sachs|",
  GOOGL: "Alphabet|Google ",
  META: "Meta Platforms|Facebook Instagram ",
  NFLX: "Netflix| ",
  AMZN: "Amazon|",
  WMT: "Walmart|",
  COST: "Costco|",
  MCD: "McDonald’s|",
  KO: "Coca-Cola|",
  "ENB.TO": "Enbridge|",
  "CNQ.TO": "Canadian Natural Resources|",
  "SU.TO": "Suncor Energy|",
  XOM: "Exxon Mobil|",
  JNJ: "Johnson & Johnson|",
  PFE: "Pfizer|",
  UNH: "UnitedHealth Group|",
  CAT: "Caterpillar|",
  UPS: "United Parcel Service|",
  "CNR.TO": "Canadian National Railway|",
  MU: "Micron Technology|美光 美光科技 meiguang",
  TSLA: "Tesla|",
  DIS: "Walt Disney|",
  V: "Visa|",
  MA: "Mastercard|",
  SBUX: "Starbucks|",
  "CM.TO": "Canadian Imperial Bank of Commerce|CIBC ",
  "NA.TO": "National Bank of Canada|",
  "CP.TO": "Canadian Pacific Kansas City|CPKC ",
  "BCE.TO": "BCE|Bell Canada ",
  "T.TO": "Telus|",
};
let draft = new Set();
const symbols = () =>
  form.elements.tickers.value.split(/[,\s]+/).filter(Boolean);
const company = (k) => directory[k]?.split("|")[0] || remote.get(k)?.name || k;
function stockSummary() {
  const list = symbols();
  $("selectedN").textContent = list.length + " →";
  $("stockPreview").textContent =
    list.slice(0, 3).map(company).join(", ") +
    (list.length > 3 ? " + " + (list.length - 3) + " more" : "");
}
function openStocks() {
  draft = new Set(symbols());
  $("extra").value = "";
  $("paste").open = false;
  $("stockDialog").showModal();
  preset(null);
  fetchMap();
  $("lookup").focus();
}
function closeStocks() {
  $("stockDialog").close();
}
function preset(use) {
  if (use !== null) draft = new Set(use ? defaults.tickers : []);
  $("lookup").value = "";
  $("only").checked = false;
  $("region").value = "";
  paintStocks();
}
function stockNotice(message = "") {
  const n = draft.size,
    min = Number(form.elements.min_holdings.value);
  $("stockCount").textContent = n + " / 30 selected";
  $("commit").disabled = !n;
  $("advice").textContent =
    message ||
    (n === 30
      ? "List full. Uncheck a stock before adding another."
      : n < min
        ? "Select " +
          (min - n) +
          " more for the current minimum, or adjust the limits before running."
        : "");
}
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9\u4e00-\u9fff]/g, "");
function matches(k, q) {
  return (
    !q ||
    [k, directory[k] || remote.get(k)?.name || ""].some((s) =>
      norm(s).includes(norm(q)),
    )
  );
}
const categories = [
  ["Technology", "Semiconductors", "NVDA AMD AVGO MU INTC QCOM"],
  ["Technology", "Software", "MSFT SHOP.TO ADBE CRM"],
  ["Technology", "Hardware", "AAPL DELL"],
  ["Financials", "Banks", "RY.TO TD.TO BMO.TO BNS.TO CM.TO NA.TO JPM"],
  ["Financials", "Capital markets", "GS MS BLK"],
  ["Financials", "Payments", "V MA"],
  ["Consumer cyclical", "Retail", "AMZN HD"],
  ["Consumer cyclical", "Restaurants", "MCD SBUX"],
  ["Consumer cyclical", "Automobiles", "TSLA F"],
  ["Consumer defensive", "Discount stores", "WMT COST"],
  ["Consumer defensive", "Beverages", "KO PEP"],
  ["Communication", "Internet services", "GOOGL META"],
  ["Communication", "Entertainment", "NFLX DIS"],
  ["Communication", "Telecom", "BCE.TO T.TO"],
  ["Energy", "Pipelines", "ENB.TO TRP.TO"],
  ["Energy", "Oil & gas", "CNQ.TO SU.TO XOM CVX"],
  ["Healthcare", "Pharmaceuticals", "JNJ PFE LLY"],
  ["Healthcare", "Health plans", "UNH"],
  ["Industrials", "Machinery", "CAT DE"],
  ["Industrials", "Logistics", "UPS FDX"],
  ["Industrials", "Railroads", "CNR.TO CP.TO"],
  ["Utilities", "Electric power", "NEE DUK FTS.TO"],
  ["Real estate", "Industrial REITs", "PLD"],
  ["Real estate", "Retail REITs", "O SPG"],
  ["Basic materials", "Gold mining", "AEM.TO NEM"],
  ["Basic materials", "Industrial gases", "LIN APD"],
];
const tags = new Map();
for (const [s, i, codes] of categories)
  for (const k of codes.split(" ")) tags.set(k, [s, i]);
const remote = new Map();
let focusGroup = "",
  serial = 0;
const marketFor = (k) =>
  remote.get(k)?.market ||
  (k.endsWith(".TO") ? "Canada" : directory[k] ? "US" : "Custom");
function focusOn(label) {
  $("lookup").value = label;
  focusGroup = label;
  paintStocks();
}
function switchMode() {
  $("lookup").value = "";
  $("only").checked = false;
  $("region").value = "";
  focusGroup = "";
  paintStocks();
}
function toggleKey(k) {
  if (draft.has(k)) draft.delete(k);
  else if (draft.size < 30) draft.add(k);
  else {
    stockNotice(
      "30 selected. Uncheck one tile or clear the list to make room.",
    );
    return false;
  }
  stockNotice();
  return true;
}
function rowsFor(keys) {
  return (
    '<div class="compact">' +
    keys
      .map((k) => {
        const parts = tags.get(k) || [
          remote.get(k)?.sector,
          remote.get(k)?.industry,
        ];
        return (
          '<label><input type="checkbox" data-key="' +
          k +
          '" ' +
          (draft.has(k) ? "checked" : "") +
          "><span>" +
          esc(company(k)) +
          "<small>" +
          esc([marketFor(k), ...parts].filter(Boolean).join(" · ")) +
          "</small></span><b>" +
          esc(k) +
          "</b></label>"
        );
      })
      .join("") +
    "</div>"
  );
}
let searchTimer,
  onlineKeys = new Set(),
  lastQuery = "";
function searchInput() {
  $("only").checked = false;
  paintStocks();
  const q = $("lookup").value.trim();
  if (
    local &&
    q.length >= 2 &&
    !tags.has(q.toUpperCase()) &&
    !["美光", "美光科技", "meiguang"].includes(norm(q))
  )
    searchTimer = setTimeout(onlineSearch, 450);
}
function paintStocks() {
  clearTimeout(searchTimer);
  serial++;
  const list = $("stockRows"),
    q = $("lookup").value.trim(),
    region = $("region").value;
  if (lastQuery !== q) {
    onlineKeys.clear();
    lastQuery = q;
  }
  const selected = $("only").checked;
  const visible = (k) =>
    (!selected || draft.has(k)) && (!region || marketFor(k) === region);
  const keys = [
    ...new Set([...tags.keys(), ...draft, ...remote.keys()]),
  ].filter(
    (k) =>
      visible(k) &&
      (!q ||
        onlineKeys.has(k) ||
        matches(k, q) ||
        norm((tags.get(k) || []).join(" ")).includes(norm(q))),
  );
  const rank = (k) =>
    norm(k) === norm(q) ? 0 : norm(company(k)).startsWith(norm(q)) ? 1 : 2;
  if (q) keys.sort((a, b) => rank(a) - rank(b));
  list.scrollTop = 0;
  $("hoverBox").hidden = true;
  $("heatTools").hidden = !!q || selected;
  list.classList.toggle("heat", !q && !selected);
  if (q || selected) {
    $("where").innerHTML =
      '<button onclick="switchMode()">← All industries</button> ' +
      keys.length +
      " matches";
    list.innerHTML = keys.length
      ? rowsFor(keys)
      : "No matches under these filters. Try All markets or add a symbol below.";
  } else {
    const groups = new Map();
    for (const [s, i, codes] of categories) {
      const items = codes.split(" ").filter(visible);
      if (!items.length) continue;
      if (!groups.has(s)) groups.set(s, []);
      groups.get(s).push([i, items]);
    }
    const html = drawMap(groups);
    const other = keys.filter((k) => !tags.has(k) && draft.has(k));
    list.innerHTML =
      html + (other.length ? "Other selected stocks" + rowsFor(other) : "");
    updateCells();
  }
  stockNotice();
}
$("stockRows").onclick = (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.focus) return focusOn(b.dataset.focus);
  const k = b.dataset.key;
  if (k && toggleKey(k)) b.setAttribute("aria-pressed", draft.has(k));
};
$("stockRows").onchange = (e) => {
  const k = e.target.dataset.key;
  if (!k) return;
  toggleKey(k);
  e.target.checked = draft.has(k);
  if ($("only").checked && !draft.has(k)) paintStocks();
};
async function onlineSearch() {
  clearTimeout(searchTimer);
  const q = $("lookup").value.trim();
  if (!q) return stockNotice("Enter a company name or ticker first.");
  if (!local)
    return stockNotice(
      "Showing local matches only. Start the local app for online search.",
    );
  const id = ++serial;
  $("where").textContent = "Searching US and Canadian listings…";
  try {
    const response = await fetch("/companies?q=" + encodeURIComponent(q), {
      signal: AbortSignal.timeout(16000),
    });
    if (!response.ok) throw Error();
    const hits = await response.json();
    if (id !== serial) return;
    onlineKeys.clear();
    for (const x of hits) {
      if (!/^[A-Z0-9][A-Z0-9.-]{0,19}$/.test(x.symbol)) continue;
      remote.set(x.symbol, x);
      onlineKeys.add(x.symbol);
    }
    paintStocks();
    if (!onlineKeys.size)
      $("where").innerHTML += " · No additional online results";
  } catch {
    if (id === serial) {
      paintStocks();
      $("where").innerHTML +=
        " · Online search unavailable. Showing local matches.";
    }
  }
}
$("lookup").onkeydown = (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    onlineSearch();
  }
};
function addCodes() {
  const a = $("extra")
    .value.trim()
    .toUpperCase()
    .split(/[,;\s]+/)
    .filter(Boolean);
  if (!a.length || a.some((k) => !/^[A-Z0-9][A-Z0-9.-]{0,19}$/.test(k)))
    return stockNotice("Check your symbols. For example, TSLA or CM.TO.");
  const next = new Set([...draft, ...a]);
  if (next.size > 30)
    return stockNotice(
      "Remove " + (next.size - 30) + " stocks before adding these symbols.",
    );
  draft = next;
  $("extra").value = "";
  $("paste").open = false;
  preset(null);
  $("only").checked = true;
  paintStocks();
  stockNotice("Symbols added. Duplicates are counted once.");
}
function saveStocks() {
  if (!draft.size || draft.size > 30) return;
  if ($("extra").value.trim()) {
    stockNotice("Use Add symbols or clear the pasted text first.");
    return;
  }
  const changed = symbols().join(",") !== [...draft].join(",");
  if (changed) {
    form.elements.tickers.value = [...draft].join(", ");
    invalidate();
    stockSummary();
  }
  closeStocks();
  if (changed)
    info(
      local
        ? "Selection saved. Run analysis to update the results."
        : "Selection saved for preview. Custom runs require the local server. Examples use the original 30 stocks.",
    );
}
form.addEventListener("reset", () => setTimeout(stockSummary, 0));
stockSummary();
