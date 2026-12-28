function panel(i) {
  const {
      backtest: b,
      benchmark: m,
      risk: r,
      frontier: f,
      parameters: p,
    } = result,
    dest = $("panel");
  [
    () => performanceTabs(result, dest),
    () => holdingTabs(b, dest),
    () => riskView(r, p, dest),
    () => frontierView(f, dest),
    () => simulationView(b, p, dest),
    () => stressView(b, p, dest),
    () => screenView(b.screening, dest),
    () => singleNotes(result, dest),
  ][i]();
  enrich($("report"));
}
function chart(rows, keys, front) {
  const colors = ["var(--accent)", "var(--eq)", "var(--us)", "var(--ca)", "#73ac92"],
    all = rows.flatMap((x) => keys.map((k) => x[k])),
    min = Math.min(...all),
    max = Math.max(...all),
    xs = rows.map((x, i) => (front ? x.volatility : i)),
    a = Math.min(...xs),
    b = Math.max(...xs);
  const X = (i) => 8 + (784 * (xs[i] - a)) / (b - a || 1),
    Y = (v) => 213 - (204 * (v - min)) / (max - min || 1),
    fmt = front ? pct : money;
  $("figure").innerHTML =
    keys
      .map(
        (k, j) =>
          `<small style="color:${colors[j]}">● ${esc(front ? "Training frontier" : k)} &nbsp;</small>`,
      )
      .join("") +
    `<div class="row"><small>${fmt(max)}</small><small>Hover or tap to inspect</small></div><svg id="plot" viewBox="0 0 800 225" preserveAspectRatio="none" role="img" aria-label="${front ? "Efficient frontier" : "Portfolio and benchmark values"}">` +
    [9, 60, 111, 162, 213]
      .map(
        (y) =>
          `<path d="M0 ${y}h800" stroke="var(--line)" stroke-dasharray="4 5"/>`,
      )
      .join("") +
    keys
      .map(
        (k, j) =>
          `<polyline pathLength="1" fill="none" stroke="${colors[j]}" stroke-width="${j ? 1.6 : 3}" points="${rows.map((x, i) => X(i) + "," + Y(x[k])).join(" ")}"/>`,
      )
      .join("") +
    '<path id="rule" stroke="var(--muted)"/><circle id="point" r="4" fill="var(--accent)"/></svg><small>' +
    fmt(min) +
    '</small><div class="row"><small>' +
    esc(front ? pct(a) : rows[0].date) +
    "</small><small>" +
    esc(front ? pct(b) : rows.at(-1).date) +
    '</small></div><output id="tip"></output>';
  let current = 0;
  function inspect(i) {
    current = i;
    const d = rows[i];
    $("plot").showWeights?.(d);
    $("rule").setAttribute("d", "M" + X(i) + " 0v225");
    $("point").setAttribute("cx", X(i));
    $("point").setAttribute("cy", Y(d[keys[0]]));
    $("tip").textContent = front
      ? "Volatility " +
        pct(d.volatility) +
        " · Return " +
        pct(d.return) +
        " · Sharpe " +
        num(d.sharpe)
      : d.date + " · " + keys.map((k) => k + " " + money(d[k])).join(" · ");
  }
  $("plot").onpointermove = $("plot").onpointerdown = (e) => {
    const box = $("plot").getBoundingClientRect(),
      x = ((e.clientX - box.left) * 800) / box.width;
    inspect(
      xs.reduce(
        (best, _, i) => (Math.abs(X(i) - x) < Math.abs(X(best) - x) ? i : best),
        0,
      ),
    );
  };
  inspect(rows.length - 1);
  $("plot").setAttribute("tabindex", "0");
  $("plot").onkeydown = (e) => {
    if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
      e.preventDefault();
      inspect(
        Math.max(
          0,
          Math.min(
            rows.length - 1,
            current + (e.key === "ArrowRight" ? 1 : -1),
          ),
        ),
      );
    }
  };
  return inspect;
}
const local = location.protocol === "https:" || location.protocol === "http:";
const info = (text, error = false) => {
  $("status").textContent = text;
  $("status").className = error ? "red" : "green";
};
const offline =
  "Start from the project folder with .venv/bin/python launch.py and open the printed address";
if (local)
  fetch(api + "/openapi.json")
    .then((x) => x.json())
    .then((x) => {
      $("connection").textContent = x.paths?.["/analyze"]
        ? "● Connected · Attribution"
        : "Check API version";
    })
    .catch(() => ($("connection").textContent = "API offline"));
else {
  $("connection").textContent = "Offline · Example available";
  info(offline);
}
function reveal() {
  if (innerWidth <= 900) $("report").scrollIntoView({ block: "start" });
}
function invalidate() {
  resetCompare();
  if (result || $("report").dataset.screen) {
    result = null;
    $("report").dataset.screen = "";
    $("report").innerHTML =
      "<h3>Ready to run</h3>Run analysis to update results.";
  }
  info("");
}
form.oninput = invalidate;
form.onreset = invalidate;
async function request(screen) {
  if (!local) {
    info(offline, true);
    $("report").innerHTML =
      "<h3>Local server required</h3><p>" +
      offline +
      '</p><button class="plain" onclick="example(form.elements.strategy.value)">See a simulated $10,000 example</button>';
    return;
  }
  try {
    const body = payload(Object.fromEntries(new FormData(form)), screen);
    invalidate();
    form
      .querySelectorAll("button,input,textarea,select")
      .forEach((x) => (x.disabled = true));
    $("report").innerHTML =
      '<h3>Loading market data…</h3><div class="pending"></div><p>We’re checking which stocks have enough data. Keep this tab open while the test runs.</p>';
    info("Working on " + body.tickers.length + " symbols…");
    reveal();
    const res = await fetch(api + (screen ? "/screen" : "/analyze"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok)
      throw Error(
        Array.isArray(data.detail)
          ? data.detail.map((x) => x.loc.join(".") + " " + x.msg).join(" · ")
          : data.detail || "Server error",
      );
    if (screen) {
      $("report").classList.add("done");
      screenView(data, $("report"));
      $("report").dataset.screen = "yes";
    } else render(data, "HISTORICAL TEST");
    $("connection").textContent = "● Connected · Attribution";
    info(screen ? "Screening complete." : "Analysis complete.");
    reveal();
  } catch (e) {
    info(/fetch/i.test(e.message) ? offline : e.message, true);
    $("report").innerHTML =
      "<h3>We couldn’t run this test.</h3><p>" +
      esc($("status").textContent) +
      "</p>";
    reveal();
  } finally {
    form
      .querySelectorAll("button,input,textarea,select")
      .forEach((x) => (x.disabled = false));
  }
}
form.addEventListener(
  "invalid",
  (e) => {
    const d = e.target.closest("details");
    if (d) d.open = true;
  },
  true,
);
form.onsubmit = (e) => {
  e.preventDefault();
  request(false);
};
$("screen").onclick = () => request(true);
const goals = {
  min_volatility: [
    "Aim for smaller swings",
    "Favour a mix whose value fluctuated less. It can still lose money.",
  ],
  max_sharpe: [
    "Balance growth and risk",
    "Look for more return above the risk-free rate per unit of volatility.",
  ],
  max_return: [
    "Focus on growth",
    "Favour stocks with higher past average returns. Expect potentially larger swings.",
  ],
};
let stepNow = 0,
  goal = "max_sharpe",
  amount = 10000;
function workspace() {
  enter(true);
  window.scrollTo(0, 0);
}
function guide() {
  if ($("run").disabled) {
    workspace();
    return;
  }
  goal = form.elements.strategy.value;
  amount = local ? Number(form.elements.investment.value) || 10000 : 10000;
  answers = [];
  showStep(0);
  $("wizard").showModal();
}
function showStep(n) {
  quizStep = -1;
  $("next").disabled = false;
  stepNow = n;
  $("step").textContent = "STEP " + (n + 1) + " OF 3";
  $("progress").style.width = ((n + 1) * 100) / 3 + "%";
  $("next").textContent =
    n === 2 ? (local ? "Run simulation →" : "View example →") : "Continue →";
  $("prev").textContent = n ? "← Back" : "Cancel";
  const title = (t) => '<h3 id="question" tabindex="-1">' + t + "</h3>";
  if (n === 0) {
    $("stage").innerHTML =
      title("What would you like to test?") +
      '<p>Pick one way to divide virtual money among stocks. You can change it later.</p><button id="quizLink" onclick="quizPage(0)">Unsure? Try 3 risk questions ↗</button>' +
      Object.entries(goals)
        .map(
          ([k, [name, desc]]) =>
            `<button class="choice" aria-pressed="${goal === k}" onclick="choose(this,'${k}')"><b>${name}</b><span>${desc}</span></button>`,
        )
        .join("");
  } else if (n === 1) {
    $("stage").innerHTML =
      title("How much should we simulate?") +
      '<p>No deposit is required. This is the starting value of your hypothetical portfolio.</p><label>Starting amount in Canadian dollars<input id="amount" type="number" min="0.01" step="0.01" required value="' +
      amount +
      '" ' +
      (local ? "" : "readonly") +
      "></label>" +
      (local
        ? '<div class="row">' +
          [10000, 50000, 100000]
            .map(
              (v) =>
                '<button class="plain" onclick="amount=' +
                v +
                ";$('amount').value=amount\">" +
                money(v).slice(0, -3) +
                "</button>",
            )
            .join("") +
          "</div>"
        : "<p>Offline example uses $10,000 and simulated prices. Start the local app to change the amount.</p>") +
      "<p>Each stock purchase costs $9.99 in this exercise. Fees come out of the starting amount.</p>";
    $("amount").oninput = (e) => (amount = Number(e.target.value));
  } else {
    $("stage").innerHTML =
      title("Review your simulation") +
      "<p><b>" +
      money(amount) +
      " CAD · " +
      goals[goal][0] +
      "</b></p><p>We’ll use prices from October 2023 through September 2025 to select 10–20 stocks from a list of 30. Each stock gets 1–15% of the portfolio, with a 40% limit per sector.</p><p>Then we’ll hold that mix from October 2025 through September 2026 and compare it with two market funds and an equal split.</p><p>" +
      (local
        ? "This run uses the preset stock list and replaces custom settings."
        : "This example uses simulated data.") +
      " Past performance cannot predict future returns.</p>" +
      (local
        ? '<button class="plain" onclick="applySetup();workspace();form.scrollIntoView();openStocks()">Choose stocks &amp; dates ↗</button>'
        : "");
  }
  if (n === 2)
    $("stage").insertAdjacentHTML(
      "beforeend",
      '<p><button class="plain" onclick="applySetup();workspace();compareAll()">Compare all three strategies →</button></p>',
    );
  if ($("wizard").open) $("question").focus();
}
function choose(btn, k) {
  goal = k;
  for (const b of document.querySelectorAll(".choice"))
    b.setAttribute("aria-pressed", b === btn);
}
function applySetup() {
  $("wizard").close();
  form.reset();
  form.elements.strategy.value = goal;
  form.elements.investment.value = amount;
  describe();
}
function forward() {
  if (stepNow === 1) {
    let input = $("amount");
    input.setCustomValidity("");
    if (!input.reportValidity()) return;
    amount = Number(input.value);
    if (amount <= 99.9) {
      input.setCustomValidity(
        "Allow more than $99.90 for at least ten purchases.",
      );
      input.reportValidity();
      return;
    }
  }
  if (stepNow < 2) return showStep(stepNow + 1);
  if (!local) return example(goal);
  applySetup();
  workspace();
  form.requestSubmit();
}
async function example(k) {
  if ($("run").disabled) {
    workspace();
    return;
  }
  $("wizard").close();
  workspace();
  const controls = [...form.elements].filter(el => !el.disabled);
  controls.forEach(el => el.disabled = true);
  info("Loading example…");
  let samples;
  try {
    samples = await loadSamples();
  } catch (error) {
    info(error.message, true);
    return;
  } finally {
    controls.forEach(el => el.disabled = false);
  }
  goal = k;
  amount = 10000;
  applySetup();
  render(samples[k], "SIMULATED PRICES / EXAMPLE");
  $("report").insertAdjacentHTML(
    "afterbegin",
    '<button class="plain" onclick="compareAll(true)">Compare all three examples →</button>',
  );
  info("Example only · Simulated prices and preset inputs.");
  reveal();
}
function describe() {
  $("description").textContent = goals[form.elements.strategy.value][1];
}
form.elements.strategy.onchange = describe;
form.addEventListener("reset", () => setTimeout(describe, 0));
describe();
function gapText(x) {
  return Math.abs(x) < 0.00005
    ? "level with"
    : num(Math.abs(x) * 100) +
        " percentage points " +
        (x > 0 ? "above" : "below");
}
function exposure(r) {
  const b = r.backtest,
    sums = new Map(),
    held = Object.entries(b.weights)
      .filter(([k, w]) => w > 1e-7)
      .sort((a, b) => b[1] - a[1]);
  let demo = false;
  for (const [k, w] of held) {
    let name = b.sectors[k];
    if (/^Group\d+$/i.test(name)) {
      demo = true;
      name = tags.get(k)?.[0];
    }
    name = name || "Unclassified";
    sums.set(name, (sums.get(name) || 0) + w);
  }
  const top = [...sums].sort((a, b) => b[1] - a[1])[0];
  return { held, top, demo, n: sums.size };
}
function note(title, text) {
  return (
    "<section><small>" +
    esc(title) +
    "</small><p>" +
    esc(text) +
    "</p></section>"
  );
}
const signedCash = (x) =>
  (Math.abs(x) < 0.005 ? "" : x < 0 ? "−" : "+") + money(Math.abs(x));
function drivers(left, right = null) {
  const parts = (b) =>
    Object.entries(b.attribution || {}).map(([k, a]) => [k, a.gain]);
  for (const b of [left, right].filter(Boolean)) {
    const fail = (reason) =>
      '<p role="status">' +
      esc(labels[b.strategy] || "Strategy") +
      " · " +
      reason +
      "</p>";
    if (!b.attribution)
      return fail("Missing stock data. Open the new tab from launch.py.");
    if (
      parts(b).length < b.holdings ||
      parts(b).some((x) => !Number.isFinite(x[1]))
    )
      return fail("Incomplete holdings data. Check the exported JSON.");
    const diff =
      parts(b).reduce((s, x) => s + x[1], 0) -
      b.transaction_cost -
      b.profit_loss;
    if (!Number.isFinite(diff) || Math.abs(diff) >= 0.005)
      return fail(
        "Stock gains after fees do not match the portfolio total. Difference in CAD: " +
          signedCash(diff),
      );
  }
  const delta = (fn) => fn(left) - (right ? fn(right) : 0);
  const rows = [
    ...new Set([
      ...Object.keys(left.attribution),
      ...Object.keys(right?.attribution || {}),
    ]),
  ]
    .map((k) => [k, delta((b) => b.attribution[k]?.gain ?? 0)])
    .sort((a, b) => b[1] - a[1]);
  const scale = Math.max(0.01, ...rows.map((x) => Math.abs(x[1])));
  const fees = delta((b) => -b.transaction_cost),
    net = delta((b) => b.profit_loss),
    gross = rows.reduce((s, x) => s + x[1], 0);
  return (
    '<p class="hint">' +
    (right
      ? "Each bar shows the first strategy’s gain on a stock minus the second’s. A stock absent from a portfolio counts as zero."
      : "Each bar shows a stock’s cumulative gain or loss while held, before trading fees. Points measure its share of the return on your starting amount.") +
    '</p><div class="atrList">' +
    rows
      .map(
        ([k, x]) =>
          "<div><span>" +
          esc(k) +
          '</span><i><b style="width:' +
          (Math.abs(x) / scale) * 50 +
          "%;" +
          (x < 0 ? "right:50%;background:var(--red,#ee9b91)" : "left:50%") +
          '"></b></i><span>' +
          signedCash(x) +
          "</span><small>" +
          num((x / left.initial_investment) * 100) +
          " pp</small></div>",
      )
      .join("") +
    '</div><div class="notes">' +
    note(
      right ? "Gross difference" : "Stock gains and losses",
      signedCash(gross),
    ) +
    note(
      right ? "Fee impact on difference" : "Trading fees",
      signedCash(fees),
    ) +
    note(right ? "Net difference" : "Net gain or loss", signedCash(net)) +
    '</div><p class="hint">pp = percentage points of starting capital. Totals use unrounded amounts.</p>'
  );
}
function pairDrivers(bs, names) {
  if (!bs.every((b) => b.initial_investment === bs[0].initial_investment))
    return;
  const host = document.createElement("section");
  host.id = "pairDrivers";
  $("compareTable").after(host);
  const order = bs
    .map((b, i) => i)
    .sort((i, j) => bs[j].final_value - bs[i].final_value);
  const menu = (label, i) =>
    "<label>" +
    label +
    "<select>" +
    names
      .map(
        (n, j) =>
          '<option value="' +
          j +
          '" ' +
          (i === j ? "selected" : "") +
          ">" +
          esc(n) +
          "</option>",
      )
      .join("") +
    "</select></label>";
  host.innerHTML =
    '<h3>What drove the difference?</h3><div class="pairMenu">' +
    menu("First strategy", order[0]) +
    menu("Compared with", order.at(-1)) +
    '</div><div id="driverResult"></div>';
  const [a, b] = host.querySelectorAll("select");
  function draw() {
    $("driverResult").innerHTML =
      a.value === b.value
        ? "<p>Choose two different strategies.</p>"
        : drivers(bs[a.value], bs[b.value]);
  }
  a.onchange = b.onchange = draw;
  draw();
}

function singleNotes(r, dest) {
  const b = r.backtest,
    { held, top, demo, n } = exposure(r),
    cap = r.parameters.max_sector_weight;
  let high = { date: b.portfolio_values[0].date, value: b.initial_investment },
    low = high,
    from = high,
    drop = 0;
  for (const x of b.portfolio_values) {
    if (x.value > high.value) high = x;
    const diff = 1 - x.value / high.value;
    if (diff > drop) {
      drop = diff;
      from = high;
      low = x;
    }
  }
  const recovery = b.portfolio_values.find(
    (x) => x.date > low.date && x.value >= from.value,
  );
  const largest = held.slice(0, 3);
  const benchmarks = r.benchmark.summary.filter(
    (x) => x.name !== "Optimized" && Number.isFinite(x["Return (%)"]),
  );
  dest.innerHTML =
    '<h3>Portfolio insights</h3><div class="notes">' +
    note(
      "Starting mix",
      top[0] +
        " accounted for " +
        pct(top[1]) +
        " of invested money across " +
        n +
        " sectors." +
        (!demo && Number.isFinite(cap) && Math.abs(top[1] - cap) < 0.00005
          ? " This reached your sector limit."
          : "") +
        (demo
          ? " These example labels use the industry map. The optimizer used simulated groups."
          : ""),
    ) +
    note(
      "Largest positions",
      largest.map((x) => x[0]).join(", ") +
        " together made up " +
        pct(largest.reduce((sum, x) => sum + x[1], 0)) +
        " of your initial holdings.",
    ) +
    note(
      "Trading fees",
      money(b.transaction_cost) +
        " went to trading fees, or " +
        pct(b.transaction_cost / b.initial_investment) +
        " of your starting amount. The displayed return already includes these fees.",
    ) +
    "</div><h3>What drove your return?</h3>" +
    drivers(b) +
    "<h3>Largest decline</h3>" +
    "<p>" +
    esc(
      drop
        ? "From " +
            from.date +
            " to " +
            low.date +
            ", the portfolio fell from " +
            money(from.value) +
            " to " +
            money(low.value) +
            " (" +
            pct(drop) +
            "). " +
            (recovery
              ? "It regained that peak on " + recovery.date + "."
              : "It had not regained that peak by the end of the test.")
        : "Daily values never fell below a previous peak.",
    ) +
    "</p>" +
    '<h3>Return versus benchmarks</h3><div class="notes">' +
    benchmarks
      .map((x) =>
        note(
          x.name,
          "Your return was " +
            gapText(b.total_return - x["Return (%)"] / 100) +
            " this benchmark’s " +
            pct(x["Return (%)"] / 100) +
            ".",
        ),
      )
      .join("") +
    '</div><p class="hint">Equal weight splits the money across the initial stocks and holds them. VFV and XIC track US and Canadian equities. All figures cover the full test.</p>';
}
function compareNotes(runs, names, aligned) {
  const bs = runs.map((r) => r.backtest),
    metrics = [
      ["Total return", "total_return", 1, pct],
      ["Lowest volatility", "annual_volatility", -1, pct],
      ["Smallest drawdown", "max_drawdown", 1, pct],
      ["Highest Sharpe", "sharpe_ratio", 1, num],
    ];
  if (!aligned)
    return "<p>Test dates differ. Use matching dates to compare the results.</p>";
  const order = bs
      .map((_, i) => i)
      .sort((i, j) => bs[j].final_value - bs[i].final_value),
    a = order[0],
    z = order.at(-1),
    spread = bs[a].final_value - bs[z].final_value;
  const summary =
    spread < 0.005
      ? "All three finished at the same value."
      : names[a] +
        " finished " +
        money(spread) +
        " ahead of " +
        names[z] +
        " in this test.";
  return (
    '<div class="readout"><h3>Portfolio insights</h3><p>' +
    esc(summary) +
    '</p><div class="notes leaders">' +
    metrics
      .map(([title, k, d, fmt]) => {
        const vals = bs.map((b) => b[k]);
        if (!vals.every(Number.isFinite)) return note(title, "Incomplete data");
        const v = d * Math.max(...vals.map((x) => d * x)),
          winners = names.filter((_, i) => fmt(vals[i]) === fmt(v));
        return note(
          k === "total_return" ? "Highest return" : title,
          fmt(v) +
            " · " +
            (winners.length === 3 ? "All three" : winners.join(" & ")),
        );
      })
      .join("") +
    '</div><details><summary>Why can Maximum return finish behind?</summary><p>Maximum return uses earlier prices to estimate which mix could earn the most. The chart measures what happened afterward. The stocks that led during training may lag during the test.</p><p>Each strategy can pick different stocks. These are the largest initial sector weights. They describe exposure and cannot by themselves explain the return gap.</p><div class="notes">' +
    runs
      .map((r, i) => {
        const { top, demo } = exposure(r);
        return note(
          names[i],
          top[0] + " · " + pct(top[1]) + (demo ? " (example map)" : ""),
        );
      })
      .join("") +
    "</div></details></div>"
  );
}

function story(b, m) {
  const gap =
    b.total_return * 100 -
    m.summary.find((x) => x.name === "Equal Weight")["Return (%)"];
  return (
    '<p class="lead">Your ' +
    money(b.initial_investment) +
    " would have ended at <b>" +
    money(b.final_value) +
    "</b> after " +
    money(b.transaction_cost) +
    " in trading fees. " +
    (Math.abs(gap) < 0.005
      ? "The return matched an equal split held from entry across the original stocks."
      : "That’s " +
        num(Math.abs(gap)) +
        " percentage points " +
        (gap < 0 ? "below" : "above") +
        " an equal split held from entry across the original stocks.") +
    " The largest fall from an earlier peak was " +
    pct(Math.abs(b.max_drawdown)) +
    ".</p>"
  );
}

$("sample").onclick = () => example(form.elements.strategy.value);
