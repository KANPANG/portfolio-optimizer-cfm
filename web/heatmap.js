const spans = ["1D", "1W", "1M", "1Y"],
  limits = [3, 6, 12, 40];
const tones = [
  "#a33f50",
  "#883e49",
  "#693f45",
  "#51423f",
  "#414c43",
  "#315848",
  "#23634e",
  "#167055",
  "#0d7759",
];
const hosts = {
  NVDA: "nvidia.com",
  AMD: "amd.com",
  AVGO: "broadcom.com",
  MU: "micron.com",
  INTC: "intel.com",
  QCOM: "qualcomm.com",
  MSFT: "microsoft.com",
  "SHOP.TO": "shopify.com",
  ADBE: "adobe.com",
  CRM: "salesforce.com",
  AAPL: "apple.com",
  DELL: "dell.com",
  "RY.TO": "rbc.com",
  "TD.TO": "td.com",
  "BMO.TO": "bmo.com",
  "BNS.TO": "scotiabank.com",
  "CM.TO": "cibc.com",
  "NA.TO": "nbc.ca",
  JPM: "jpmorganchase.com",
  GS: "goldmansachs.com",
  MS: "morganstanley.com",
  BLK: "blackrock.com",
  V: "visa.com",
  MA: "mastercard.com",
  AMZN: "amazon.com",
  HD: "homedepot.com",
  MCD: "mcdonalds.com",
  SBUX: "starbucks.com",
  TSLA: "tesla.com",
  F: "ford.com",
  WMT: "walmart.com",
  COST: "costco.com",
  KO: "coca-cola.com",
  PEP: "pepsico.com",
  GOOGL: "google.com",
  META: "meta.com",
  NFLX: "netflix.com",
  DIS: "disney.com",
  "BCE.TO": "bce.ca",
  "T.TO": "telus.com",
  "ENB.TO": "enbridge.com",
  "TRP.TO": "tcenergy.com",
  "CNQ.TO": "cnrl.com",
  "SU.TO": "suncor.com",
  XOM: "exxonmobil.com",
  CVX: "chevron.com",
  JNJ: "jnj.com",
  PFE: "pfizer.com",
  LLY: "lilly.com",
  UNH: "unitedhealthgroup.com",
  CAT: "caterpillar.com",
  DE: "deere.com",
  UPS: "ups.com",
  FDX: "fedex.com",
  "CNR.TO": "cn.ca",
  "CP.TO": "cpkcr.com",
  NEE: "nexteraenergy.com",
  DUK: "duke-energy.com",
  "FTS.TO": "fortisinc.com",
  PLD: "prologis.com",
  O: "realtyincome.com",
  SPG: "simon.com",
  "AEM.TO": "agnicoeagle.com",
  NEM: "newmont.com",
  LIN: "linde.com",
  APD: "airproducts.com",
};
const stockKeys = [...tags.keys()];
let period = 0,
  snapshot = {},
  marketMsg = "",
  timerMap,
  versionMap = 0;
const fixture = Object.fromEntries(
  stockKeys.map((k, i) => {
    const size = (1 + ((i * 71 + 9) % 17) ** 2) * 1e10;
    return [
      k,
      {
        currency: k.endsWith(".TO") ? "CAD" : "USD",
        price: 45 + i * 2.31,
        size,
        cap: k.endsWith(".TO") ? size : size / 1.35,
        changes: Object.fromEntries(
          spans.map((s, j) => [
            s,
            Math.sin(i * 4.92 + j * 13.7 + 2) * limits[j] * 0.87,
          ]),
        ),
      },
    ];
  }),
);
const rowsMap = () => ($("datasetMap").value === "demo" ? fixture : snapshot);
const changeText = (v) =>
  Number.isFinite(v) ? (v > 0 ? "+" : "") + v.toFixed(2) + "%" : "—";
function shade(v) {
  return Number.isFinite(v)
    ? tones[
        4 +
          Math.sign(v) *
            Math.min(4, Math.ceil((Math.abs(v) * 4) / limits[period]))
      ]
    : "#504b48";
}
function setLegend() {
  $("rangeStrip").innerHTML = spans
    .map(
      (s, i) =>
        '<button aria-pressed="' +
        (period === i) +
        '" onclick="period=' +
        i +
        ';setLegend();updateCells()">' +
        s +
        "</button>",
    )
    .join("");
  $("scaleBar").innerHTML = tones
    .map((t) => '<i style="background:' + t + '"></i>')
    .join("");
  $("low").textContent = "−" + limits[period] + "%";
  $("high").textContent = "+" + limits[period] + "%";
}
function mapStatus() {
  if (!$("stockRows").classList.contains("heat")) return;
  const demo = $("datasetMap").value === "demo";
  $("where").textContent =
    (demo ? "Illustration only · Simulated prices and sizes" : marketMsg) +
    " · " +
    ($("sizeMap").value === "cap"
      ? "Larger caps get more space within each industry row."
      : "Equal widths within each row.") +
    " Gold = selected. Grey = unavailable.";
}
function drawMap(groups) {
  const major = ["Technology", "Financials", "Communication"];
  return (
    '<div class="atlas ' +
    ($("region").value ? "filtered" : "") +
    '">' +
    [...groups]
      .sort(([a], [b]) => Number(major.includes(b)) - Number(major.includes(a)))
      .map(
        ([s, sets]) =>
          '<article class="' +
          (major.includes(s) ? "major" : "") +
          '"><button class="head" data-focus="' +
          esc(s) +
          '">' +
          esc(s) +
          "</button>" +
          sets
            .map(
              ([industry, items]) =>
                '<button class="sub" data-focus="' +
                esc(industry) +
                '">' +
                esc(industry) +
                "</button>" +
                (items.length === 7
                  ? [items.slice(0, 4), items.slice(4)]
                  : [items]
                )
                  .map(
                    (batch) =>
                      '<div class="strip">' +
                      batch
                        .map(
                          (k) =>
                            '<button class="cell" data-key="' +
                            k +
                            '" aria-pressed="' +
                            draft.has(k) +
                            '">' +
                            k +
                            "<span></span></button>",
                        )
                        .join("") +
                      "</div>",
                  )
                  .join(""),
            )
            .join("") +
          "</article>",
      )
      .join("") +
    "</div>"
  );
}
function updateCells() {
  $("hoverBox").hidden = true;
  const data = rowsMap();
  for (const b of $("stockRows").querySelectorAll(".cell")) {
    const k = b.dataset.key,
      r = data[k],
      v = r?.changes?.[spans[period]];
    const scale =
      $("sizeMap").value === "cap" && r?.size
        ? Math.max(0.15, Math.sqrt(r.size / 1e11))
        : 1;
    b.style.setProperty("--weight", scale);
    b.style.setProperty("--tone", shade(v));
    b.classList.toggle("big", scale > 3 && k.length < 5);
    b.querySelector("span").textContent = changeText(v);
    b.setAttribute(
      "aria-label",
      company(k) + " " + k + " " + spans[period] + " " + changeText(v),
    );
  }
  mapStatus();
}
async function fetchMap() {
  clearTimeout(timerMap);
  const rev = ++versionMap;
  if (!local || $("datasetMap").value === "demo") {
    updateCells();
    return;
  }
  marketMsg = "Loading Yahoo Finance data…";
  mapStatus();
  try {
    const res = await fetch("/market-map", {
      cache: "no-store",
      signal: AbortSignal.timeout(12000),
    });
    if (!res.ok) throw Error();
    const response = await res.json();
    if (rev !== versionMap) return;
    snapshot = response.rows;
    const n = Object.keys(snapshot).length;
    marketMsg = response.busy
      ? "Loading quotes · " + n + " / " + stockKeys.length
      : n
        ? "Yahoo Finance · May be delayed · " +
          n +
          " / " +
          stockKeys.length +
          " · Checked " +
          new Date(response.fetched).toLocaleTimeString("en-CA")
        : "No price data · Try again later or choose Example";
    if ($("stockDialog").open)
      timerMap = setTimeout(
        fetchMap,
        response.busy ? 3000 : n ? 901000 : 61000,
      );
  } catch {
    if (rev !== versionMap) return;
    marketMsg = "Feed unavailable · Launch with launch.py or choose Example";
    snapshot = {};
  }
  updateCells();
}
function previewTile(b) {
  const box = $("hoverBox"),
    k = b.dataset.key,
    r = rowsMap()[k],
    v = r?.changes?.[spans[period]];
  box.hidden = false;
  box.innerHTML =
    "<strong>" +
    esc(company(k)) +
    "</strong><small>" +
    esc(k + " · " + tags.get(k).join(" / ")) +
    "</small><hr>" +
    (r
      ? esc(
          r.currency +
            " " +
            money(r.price) +
            " · " +
            spans[period] +
            " " +
            changeText(v),
        ) +
        "<br>Market cap · " +
        (r.cap
          ? esc(
              r.currency +
                " " +
                new Intl.NumberFormat("en", {
                  notation: "compact",
                  maximumFractionDigits: 2,
                }).format(r.cap),
            )
          : "—") +
        "<small>" +
        (r.date
          ? "Price date · " + esc(r.date) + " · May be delayed"
          : "Simulated example") +
        "</small>"
      : "Price and market cap unavailable");
  if (hosts[k] && local && $("datasetMap").value === "market") {
    const img = new Image();
    img.referrerPolicy = "no-referrer";
    img.alt = "";
    img.onerror = () => img.remove();
    img.src = "https://" + hosts[k] + "/favicon.ico";
    box.prepend(img);
  }
  const a = b.getBoundingClientRect();
  box.style.left =
    Math.max(6, Math.min(innerWidth - box.offsetWidth - 6, a.left)) + "px";
  box.style.top =
    Math.max(
      6,
      a.top > box.offsetHeight + 10
        ? a.top - box.offsetHeight - 6
        : a.bottom + 6,
    ) + "px";
}
for (const event of ["pointerover", "focusin"])
  $("stockRows").addEventListener(event, (e) => {
    const b = e.target.closest(".cell");
    if (b && !b.contains(e.relatedTarget)) previewTile(b);
  });
for (const event of ["pointerout", "focusout"])
  $("stockRows").addEventListener(event, (e) => {
    const b = e.target.closest(".cell");
    if (b && !b.contains(e.relatedTarget)) $("hoverBox").hidden = true;
  });
$("stockDialog").addEventListener(
  "scroll",
  () => ($("hoverBox").hidden = true),
  true,
);
$("stockDialog").addEventListener("close", () => {
  clearTimeout(timerMap);
  versionMap++;
  $("hoverBox").hidden = true;
});
if (!local) {
  $("datasetMap").value = "demo";
  $("datasetMap").options[0].disabled = true;
}
setLegend();
