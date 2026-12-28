function render(r, label) {
  result = r;
  source = label;
  $("report").classList.add("done");
  const b = r.backtest,
    p = r.parameters;
  $("report").innerHTML =
    `<div class="row"><small class="tag">${esc(label)} · CAD</small><button class="green" onclick="form.scrollIntoView({block:'start'})">Edit settings ↗</button></div><h3>${esc(labels[p.strategy])} · ${esc(scheduleName(p))}</h3><small>${money(p.investment)} · ${esc(b.portfolio_values[0].date)} — ${esc(b.portfolio_values.at(-1).date)}</small>` +
    story(b, r.benchmark) +
    stats([
      ["Final value", money(b.final_value)],
      [
        "Total return",
        pct(b.total_return),
        b.total_return >= 0 ? "green" : "red",
      ],
      ["Annual volatility", pct(b.annual_volatility)],
      ["Max drawdown", pct(b.max_drawdown), "red"],
      ["Sharpe", num(b.sharpe_ratio)],
    ]) +
    '<details><summary>How do I read these numbers?</summary><p>Total return measures the change from the starting amount after trading fees. Volatility measures how much daily returns varied, expressed on a yearly scale. Drawdown is the largest drop from an earlier peak. Sharpe compares return above a reference rate with the size of the swings.</p><p>Holdings shows where the money went. Risk explores losses. Frontier shows the trade-offs estimated before the test. Screening explains which stocks qualified.</p></details><nav id="views"></nav><div id="panel"></div><div id="actions" class="row"><small>' +
    (label.startsWith("SIMULATED")
      ? "Simulated prices"
      : "Historical simulation") +
    ' · Trading fees included</small><button id="save">Export JSON ↓</button></div>';
  reportButton(
    comparison?.runs.includes(r) ? comparison.runs : [r],
    label.startsWith("SIMULATED"),
    comparison?.runs.includes(r) ? comparison.runs.indexOf(r) : 0,
  );
  $("save").onclick = () => {
    let a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify({ source, ...r }, null, 2)], {
        type: "application/json",
      }),
    );
    a.download = label.includes("SIMULATED") ? "example.json" : "analysis.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
  [
    "Performance",
    "Holdings",
    "Risk",
    "Frontier",
    "Simulation",
    "Stress Test",
    "Screening",
    "Insights",
  ].forEach((name, i) => {
    const btn = document.createElement("button");
    btn.textContent = name;
    btn.onclick = () => {
      for (const x of $("views").children)
        x.classList.toggle("active", x === btn);
      panel(i);
    };
    $("views").append(btn);
  });
  $("views").firstChild.click();
}
const defs = {
  "Final value": "Portfolio value at the end of the test, after trading fees.",
  "Total return":
    "Change in value relative to the starting amount, including trading fees.",
  "Annual volatility":
    "Daily return variability scaled to a year. Larger numbers mean wider swings.",
  "Max drawdown":
    "Largest percentage fall from a previous peak during the test.",
  Sharpe: "Annualized excess return per unit of volatility.",
  "Beta vs VFV":
    "How strongly daily returns moved with VFV. A beta of 1 implies similar sensitivity.",
  Sortino: "Excess return relative to downside variability.",
  "Win rate": "Share of daily returns above zero.",
  "Daily VaR":
    "Estimated daily loss threshold at the chosen confidence level, based on this test.",
  "Daily CVaR": "Average loss in the tail at or beyond the VaR threshold.",
  "VaR · CAD": "Daily loss threshold multiplied by the initial investment.",
  "CVaR · CAD": "Average tail loss multiplied by the initial investment.",
};
function enrich(scope) {
  for (const el of scope.querySelectorAll(".stats small")) {
    const key = Object.keys(defs).find((k) => el.textContent.startsWith(k));
    if (!key || el.dataset.help) continue;
    el.dataset.help = defs[key];
    el.tabIndex = 0;
    el.setAttribute("aria-label", el.textContent + ". " + defs[key]);
  }
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  for (const el of scope.querySelectorAll(".stats b")) {
    const end = el.textContent,
      v = Number(end.replace(/[$,%]/g, ""));
    if (!Number.isFinite(v) || !v || el.dataset.counted || !end.includes("."))
      continue;
    el.dataset.counted = "1";
    el.setAttribute("aria-label", end);
    const start = performance.now();
    function tick(t) {
      if (!el.isConnected) return;
      const ratio = Math.min(1, Math.max(0, (t - start) / 550));
      el.textContent =
        ratio === 1
          ? end
          : (end.includes("$") ? "$" : "") +
            num(v * (1 - (1 - ratio) ** 3)) +
            (end.includes("%") ? "%" : "");
      if (ratio < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
}
const dashColors = [
  "var(--accent)",
  "var(--us)",
  "var(--eq)",
  "var(--ca)",
  "#8aaf96",
  "#cf8967",
  "#7f94be",
  "#bcb16c",
  "#bf8da2",
  "#68aca9",
  "#ba997e",
];
function holdingsView(b, dest) {
  const positions = Object.entries(b.costs.allocation)
    .filter(([k]) => b.weights[k] > 0)
    .sort(([k], [l]) => b.weights[l] - b.weights[k]);
  const demo = positions.some(([k]) => /^Group\d+$/i.test(b.sectors[k]));
  const sector = (k) =>
    demo ? tags.get(k)?.[0] || "Unclassified" : b.sectors[k] || "Unclassified";
  const totals = new Map();
  for (const [k] of positions)
    totals.set(sector(k), (totals.get(sector(k)) || 0) + b.weights[k]);
  const sectors = [...totals].sort((a, b) => b[1] - a[1]);
  let offset = 0;
  const ring = sectors
    .map(([name, v], j) => {
      const len = 100 * v,
        arc =
          '<circle data-slice="' +
          j +
          '" cx="100" cy="100" r="82" pathLength="100" stroke="' +
          dashColors[j % dashColors.length] +
          '" stroke-width="26" fill="none" stroke-dasharray="' +
          Math.max(0.05, len - 0.35) +
          " " +
          (100 - Math.max(0.05, len - 0.35)) +
          '" stroke-dashoffset="' +
          -offset +
          '" transform="rotate(-90 100 100)"/>';
      offset += len;
      return arc;
    })
    .join("");
  dest.innerHTML =
    stats([
      ["Positions", b.holdings],
      ["Fees", money(b.transaction_cost)],
      ["Invested", money(b.costs.total_invested)],
      ["Cash", money(b.costs.remaining_cash)],
    ]) +
    '<div class="dashHead"><h3>Sector allocation</h3><button id="allPos">All holdings ↗</button></div><div class="alloc"><div class="ring"><svg viewBox="0 0 200 200" aria-label="Sector weights">' +
    ring +
    '</svg><div id="ringLabel"></div></div><div id="allocKey">' +
    sectors
      .map(
        ([s, v], j) =>
          '<button data-slice="' +
          j +
          '" aria-pressed="false"><i style="background:' +
          dashColors[j % dashColors.length] +
          '"></i>' +
          esc(s) +
          "<strong>" +
          pct(v) +
          "</strong></button>",
      )
      .join("") +
    "</div></div>" +
    (demo
      ? '<p class="hint">Example only. Sectors shown here come from the industry map. The sample optimizer used synthetic groups, so its sector limit applies to those groups.</p>'
      : "") +
    '<div id="posRows"></div>';
  let active = -1;
  function highlight(j) {
    $("ringLabel").innerHTML =
      j < 0
        ? "<strong>" + sectors.length + "</strong>Sectors"
        : "<strong>" + pct(sectors[j][1]) + "</strong>" + esc(sectors[j][0]);
    dest
      .querySelectorAll("circle[data-slice]")
      .forEach((c, k) => (c.style.opacity = j === -1 || k === j ? 1 : 0.28));
  }
  function select(j) {
    active = j;
    highlight(j);
    dest
      .querySelectorAll("button[data-slice]")
      .forEach((el, k) => el.setAttribute("aria-pressed", j === k));
    $("posRows").innerHTML = table(
      ["Symbol", "Sector", "Weight", b.asOf ? "Value CAD" : "Initial CAD"],
      positions
        .filter(([k]) => j < 0 || sector(k) === sectors[j][0])
        .map(([k, x]) => [
          k,
          sector(k),
          pct(b.weights[k]),
          money(x.investment_amount),
        ]),
    );
  }
  dest.querySelectorAll("[data-slice]").forEach((el) => {
    const j = +el.dataset.slice;
    el.onmouseenter = el.onfocus = () => highlight(j);
    el.onmouseleave = el.onblur = () => highlight(active);
    el.onclick = () => select(active === j ? -1 : j);
  });
  $("allPos").onclick = () => select(-1);
  select(-1);
}
function riskView(r, p, dest) {
  const m = r.correlation_matrix,
    keys = Object.keys(m);
  const groups = [
    [
      "Daily moves",
      [
        ["Win rate", pct(r.win_rate)],
        ["Best day", pct(r.best_day), r.best_day >= 0 ? "green" : "red"],
        ["Worst day", pct(r.worst_day), r.worst_day < 0 ? "red" : "green"],
      ],
    ],
    [
      "Market sensitivity",
      [
        ["Beta vs VFV", num(r.beta)],
        ["Sortino", num(r.sortino_ratio)],
      ],
    ],
    [
      "Daily losses · " + pct(p.confidence) + " confidence",
      [
        ["Daily VaR", pct(r.var)],
        ["VaR · CAD", money(r.var_amount)],
        ["Daily CVaR", pct(r.cvar)],
        ["CVaR · CAD", money(r.cvar_amount)],
      ],
    ],
  ];
  dest.innerHTML =
    '<div class="riskSet">' +
    groups
      .map(
        ([name, data]) =>
          "<section><small>" + name + "</small>" + stats(data) + "</section>",
      )
      .join("") +
    '</div><div class="dashHead"><h3>Return correlations · initial stocks</h3><small class="rangeKey">−1 &nbsp; <i></i> &nbsp; +1</small></div><p class="hint" id="pairText">Green indicates returns moving together. Red indicates opposite movement. Select a cell for details.</p><div class="scroll matrix"><table><thead><tr><th>Stock</th>' +
    keys.map((k) => "<th>" + esc(k) + "</th>").join("") +
    "</tr></thead><tbody>" +
    keys
      .map(
        (a, i) =>
          "<tr><th>" +
          esc(a) +
          "</th>" +
          keys
            .map((b, j) => {
              const v = m[a][b],
                shade =
                  v == null
                    ? "transparent"
                    : "color-mix(in srgb," +
                      (v >= 0 ? "#258264" : "#b43e53") +
                      " " +
                      Math.min(96, Math.round(94 * Math.sqrt(Math.abs(v)))) +
                      "%,var(--paper))";
              return (
                '<td><button data-a="' +
                i +
                '" data-b="' +
                j +
                '" aria-label="' +
                esc(a + " and " + b + " " + num(v)) +
                '" style="background:' +
                shade +
                ";" +
                (Math.abs(v) > 0.43 ? "color:white" : "") +
                '">' +
                num(Math.abs(v) < 0.005 && v != null ? 0 : v) +
                "</button></td>"
              );
            })
            .join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>";
  dest.querySelectorAll(".matrix button").forEach(
    (el) =>
      (el.onfocus =
        el.onmouseenter =
        el.onclick =
          () => {
            const a = keys[el.dataset.a],
              b = keys[el.dataset.b],
              v = m[a][b];
            $("pairText").textContent =
              a +
              " × " +
              b +
              "  ·  " +
              (v == null
                ? "Unavailable"
                : v.toFixed(3) +
                  "  ·  " +
                  (a === b
                    ? "Each stock is compared with itself."
                    : Math.abs(v) < 0.1
                      ? "Little linear association in this sample."
                      : v > 0
                        ? "Positive association in this sample."
                        : "Negative association in this sample."));
          }),
  );
}
function screenView(rows, dest) {
  dest.innerHTML =
    '<div class="dashHead"><h3>' +
    rows.filter((x) => x.eligible).length +
    " of " +
    rows.length +
    ' eligible</h3><div class="switcher" id="filterStocks"></div></div><p class="hint">Eligibility lets a stock enter the optimization. It does not guarantee a position.</p><div id="screenRows"></div>';
  let which = 0,
    sort = -1,
    asc = true;
  const cols = ["Symbol", "Result", "Currency", "Avg volume", "Days"];
  function draw() {
    const data = rows
      .filter((x) => !which || Boolean(x.eligible) === (which === 1))
      .map((x) => [
        x.ticker,
        x.eligible ? "Passed" : x.reason || "Excluded",
        x.currency,
        x.average_volume,
        x.trading_days,
      ]);
    if (sort >= 0)
      data.sort(
        (a, b) =>
          (asc ? 1 : -1) *
          (sort > 2
            ? (a[sort] ?? -1) - (b[sort] ?? -1)
            : String(a[sort]).localeCompare(String(b[sort]))),
      );
    $("filterStocks").innerHTML = ["All", "Passed", "Excluded"]
      .map(
        (s, j) =>
          '<button aria-pressed="' + (which === j) + '">' + s + "</button>",
      )
      .join("");
    Array.from($("filterStocks").children).forEach(
      (btn, j) =>
        (btn.onclick = () => {
          which = j;
          draw();
        }),
    );
    $("screenRows").innerHTML = data.length
      ? table(
          cols,
          data.map(([a, b, c, d, e]) => [
            a,
            b,
            c,
            d == null ? "—" : Math.round(d).toLocaleString("en-CA"),
            e,
          ]),
        )
      : "<p>No stocks in this group.</p>";
    dest.querySelectorAll("#screenRows th").forEach((th, j) => {
      th.innerHTML =
        "<button>" +
        cols[j] +
        (j === sort ? (asc ? " ↑" : " ↓") : " ↕") +
        "</button>";
      th.firstChild.onclick = () => {
        asc = j === sort ? !asc : j < 3;
        sort = j;
        draw();
      };
    });
  }
  draw();
}
function performanceView(m, dest) {
  const keys = m.summary.map((x) => x.name),
    dates = m.values;
  dest.innerHTML =
    '<div class="dashHead"><h3>Portfolio performance</h3><div class="switcher" id="zoom"></div></div><div id="figure"></div><p class="hint">The chart range changes the view only. The table and headline figures cover the full test, including trading fees.</p>' +
    table(
      [
        "Benchmark",
        "Final CAD",
        "Return %",
        "Volatility %",
        "Sharpe",
        "Drawdown %",
      ],
      m.summary.map((x) => [
        x.name,
        money(x["Final Value"]),
        num(x["Return (%)"]),
        num(x["Volatility (%)"]),
        num(x.Sharpe),
        num(x["Max Drawdown (%)"]),
      ]),
    ) +
    '<p class="hint">Equal weight buys the initial stocks in equal proportions and holds them. VFV and XIC represent US and Canadian equities.</p>';
  const end = new Date(dates.at(-1).date);
  for (const months of [1, 3, 6, 12, 0]) {
    const d = new Date(end);
    d.setUTCDate(1);
    d.setUTCMonth(d.getUTCMonth() - months + 1);
    d.setUTCDate(0);
    d.setUTCDate(Math.min(end.getUTCDate(), d.getUTCDate()));
    const btn = document.createElement("button");
    btn.textContent = months === 12 ? "1Y" : months ? months + "M" : "All";
    btn.disabled =
      !!months &&
      d.getTime() + 4 * 86400000 < new Date(dates[0].date).getTime();
    btn.onclick = () => {
      Array.from($("zoom").children).forEach((x) =>
        x.setAttribute("aria-pressed", x === btn),
      );
      chart(
        months ? dates.filter((x) => new Date(x.date) >= d) : dates,
        keys,
        false,
      );
    };
    $("zoom").append(btn);
  }
  $("zoom").lastChild.click();
}
function frontierView(f, dest) {
  dest.innerHTML =
    '<h3>Efficient frontier</h3><p class="hint">Training estimates for the initial stocks. Moving right increases annual volatility. Height shows estimated annual return.</p><div id="landmarks" class="switcher"></div><div id="figure"></div><div id="weightsHere"></div>';
  if (!f.length) {
    $("figure").textContent = result.frontier_warning || "No feasible curve.";
    return;
  }
  const inspect = chart(f, ["return"], true);
  for (const [label, key, sign, color] of [
    ["Lowest volatility", "volatility", -1, "var(--us)"],
    ["Highest sampled Sharpe", "sharpe", 1, "var(--accent)"],
    ["Highest return", "return", 1, "var(--eq)"],
  ]) {
    let j = -1;
    f.forEach((x, i) => {
      if (
        Number.isFinite(x[key]) &&
        (j < 0 || sign * x[key] > sign * f[j][key])
      )
        j = i;
    });
    if (j < 0) continue;
    const btn = document.createElement("button");
    btn.style.color = color;
    btn.textContent = "● " + label;
    btn.onclick = () => inspect(j);
    $("landmarks").append(btn);
    const point = $("plot").querySelector("polyline").points.getItem(j);
    $("plot").insertAdjacentHTML(
      "beforeend",
      '<circle cx="' +
        point.x +
        '" cy="' +
        point.y +
        '" r="4" fill="' +
        color +
        '"/>',
    );
  }
  function detail(d) {
    const entries = Object.entries(d.weights || {})
      .filter((x) => x[1] > 1e-7)
      .sort((a, b) => b[1] - a[1]);
    $("weightsHere").innerHTML = entries.length
      ? '<small>Training weights at this point</small><div class="chips">' +
        entries
          .map(([k, v]) => "<span>" + esc(k) + " &nbsp; " + pct(v) + "</span>")
          .join("") +
        "</div>"
      : "";
  }
  $("plot").showWeights = detail;
  inspect(0);
}
