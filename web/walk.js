// Keep a comparison tied to its completed analysis, even across tab switches.
const walkCache = new WeakMap();

function walkView(report, dest) {
  const p = report.parameters;
  const demo = source.includes("SIMULATED");
  dest.innerHTML = `<section id="walk">
    <h3>Rebalancing comparison</h3>
    <p>Does updating the portfolio on a schedule pay for the extra trades?</p>
    <small>${esc(labels[p.strategy])} · ${money(p.investment)} CAD · ${money(p.fee_per_trade)} per buy or sell</small>
    <p>First training window · ${esc(p.train_start)} – ${esc(p.train_end)}<br>
    Test window · ${esc(p.test_start)} – ${esc(p.test_end)} · End dates excluded</p>
    ${
      demo
        ? "<p>The preset contains simulated results only. Choose <b>Run analysis</b> in settings, then return here for historical data.</p>"
        : '<button id="wfRun">Compare schedules →</button><div id="wfOut" aria-live="polite"></div>'
    }
    <details><summary>How the comparison works</summary>
    <p>All five schedules start together. Hold keeps its initial shares. Rolling schedules shift the training dates by one, three or six calendar months at a time and fit new weights using only earlier closes. Orders execute at the first shared close on or after each scheduled date, before the final close.</p>
    <p>Smart checks monthly for a ${num(p.drift_threshold * 100)} percentage point gap or exposure breach. Orders must meet ${money(p.min_trade)} and one-way turnover cannot exceed ${pct(p.turnover_limit)} per review. The fee penalty is ${num(p.fee_penalty)}×. Reviews assume sizing and execution at the same close. Caps can remain breached if trades are skipped.</p>
    <p>Each changed stock incurs one fee, including sales and small adjustments. Turnover is half the sum of absolute weight changes, accumulated after entry. Drawdown includes entry fees. Fractional shares are allowed. Taxes, spreads and slippage are excluded.</p>
    <p>We screen once and use dates shared by all eligible stocks. The selected schedule drives the main report and PDF. Today's candidates and sector labels can bias results.</p></details>
    </section>`;
  if (demo) return;
  const button = $("wfRun"),
    out = $("wfOut");
  async function run() {
    button.disabled = true;
    out.innerHTML =
      '<p>Loading prices and fitting rolling windows…</p><div class="pending"></div>';
    try {
      if (!walkCache.has(report)) {
        walkCache.set(
          report,
          fetch(api + "/walk-forward", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(p),
          }).then(async (response) => {
            const data = await response.json();
            if (!response.ok)
              throw Error(
                typeof data.detail === "string"
                  ? data.detail
                  : "Check your dates and portfolio limits.",
              );
            return data;
          }),
        );
      }
      const data = await walkCache.get(report);
      if (!out.isConnected) return;
      const values = data.runs[p.frequency].values;
      const original = report.backtest.portfolio_values;
      if (
        values.length !== original.length ||
        original.some(
          (d, i) =>
            d.date !== data.dates[i] || Math.abs(d.value - values[i]) > 0.005,
        )
      )
        throw Error(
          "Prices or allocations changed since the report. Run analysis again to compare on matching data.",
        );
      walkResults(data, out);
      button.textContent = "Refresh comparison ↻";
    } catch (error) {
      walkCache.delete(report);
      out.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }
  button.onclick = () => {
    walkCache.delete(report);
    run();
  };
  run();
}

function walkResults(data, out) {
  const { dates, runs } = data,
    names = Object.keys(runs);
  const rows = dates.map((date, i) => {
    const row = { date };
    for (const name of names) row[name] = runs[name].values[i];
    return row;
  });
  const final = (name) => runs[name].values.at(-1);
  const lead = names.slice().sort((a, b) => final(b) - final(a))[0];
  const gap = final(lead) - final("Hold");
  out.innerHTML = `<h4>Portfolio value after fees</h4>
    <small>${dates.length} shared closes · ${data.stocks.length} eligible stocks · CAD</small>
    <div id="figure"></div>
    <p>${
      gap < 0.005
        ? "No rolling schedule finished above Hold."
        : esc(lead) + " finished " + money(gap) + " ahead of Hold after fees."
    }</p>
    ${table(
      [
        "Schedule",
        "Final CAD",
        "Net return",
        "Worst drawdown",
        "Fees",
        "Orders",
        "Turnover",
      ],
      names.map((name) => {
        const r = runs[name];
        return [
          name === data.parameters.frequency ? name + " (selected)" : name,
          money(final(name)),
          pct(r.total_return),
          pct(r.drawdown),
          money(r.fees),
          r.events.reduce((s, e) => s + e.orders.length, 0),
          pct(r.turnover),
        ];
      }),
    )}
    <div class="row"><small>All five schedules and orders</small><button id="wfExport">Download JSON ↓</button></div>
    `;
  chart(rows, names, false);
  $("plot").setAttribute(
    "aria-label",
    "Hold, monthly, quarterly, semiannual and smart portfolio values in CAD",
  );
  $("wfExport").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(data)], { type: "application/json" }),
    );
    a.download = "walk-forward.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
}

function scheduleName(p) {
  return (
    { Hold: "Buy & Hold", Semiannual: "Semi-annually" }[p.frequency] ||
    p.frequency ||
    "Buy & Hold"
  );
}

function sections(dest, views) {
  dest.innerHTML = '<div class="subviews"></div><div class="subcontent"></div>';
  const [nav, body] = dest.children;
  for (const [label, draw] of Object.entries(views)) {
    const btn = document.createElement("button");
    btn.textContent = label;
    btn.onclick = () => {
      for (const el of nav.children)
        el.setAttribute("aria-pressed", el === btn);
      body.replaceChildren();
      draw(body);
      enrich(body);
    };
    nav.append(btn);
  }
  nav.firstChild.click();
}

function performanceTabs(r, dest) {
  const b = r.backtest;
  sections(dest, {
    Overview: (out) => {
      performanceView(
        { ...r.benchmark, summary: r.benchmark.summary.slice(0, 1) },
        out,
      );
      out.querySelector(".hint:last-child")?.remove();
      if (b.events)
        out.insertAdjacentHTML(
          "beforeend",
          stats([
            ["Trading fees", money(b.transaction_cost)],
            ["Orders", b.events.reduce((n, e) => n + e.orders.length, 0)],
            ["Turnover", pct(b.turnover)],
            [
              "Rebalances",
              b.events.slice(1).filter((e) => e.orders.length).length,
            ],
          ]),
        );
    },
    "Benchmark comparison": (out) => performanceView(r.benchmark, out),
    "Rebalancing comparison": (out) => walkView(r, out),
  });
}

function holdingTabs(b, dest) {
  if (!b.events) return holdingsView(b, dest);
  const at = (out, date, positions, fees) => {
    const total = Object.values(positions).reduce((x, y) => x + y, 0);
    const allocation = {},
      weights = {};
    for (const [k, v] of Object.entries(positions)) {
      allocation[k] = { investment_amount: v };
      weights[k] = v / total;
    }
    holdingsView(
      {
        ...b,
        asOf: date,
        sectors: b.all_sectors,
        weights,
        holdings: Object.keys(weights).length,
        transaction_cost: fees,
        costs: { allocation, total_invested: total, remaining_cash: 0 },
      },
      out,
    );
    out.insertAdjacentHTML(
      "afterbegin",
      '<p class="hint">As of ' +
        esc(date) +
        " · CAD · Fees paid through this date</p>",
    );
  };
  sections(dest, {
    "Current holdings": (out) =>
      at(
        out,
        b.portfolio_values.at(-1).date,
        Object.fromEntries(
          Object.entries(b.attribution)
            .filter(([, x]) => x.ending > 0)
            .map(([k, x]) => [k, x.ending]),
        ),
        b.transaction_cost,
      ),
    "Historical holdings": (out) => {
      out.innerHTML =
        '<label>Allocation on<select id="asOf"></select></label><div></div>';
      const select = $("asOf");
      b.events.forEach((e, i) => select.add(new Option(e.date, i)));
      select.onchange = () => {
        const e = b.events[select.value];
        at(
          out.lastElementChild,
          e.date,
          e.positions,
          b.events.slice(0, +select.value + 1).reduce((x, y) => x + y.fees, 0),
        );
      };
      select.onchange();
    },
    "Trade history": (out) => {
      out.innerHTML = '<div id="wfEvents"></div>';
      if (b.frequency === "Smart") {
        const reviews = b.events.slice(1);
        const unresolved = reviews.filter((e) => e.remaining.length);
        out.insertAdjacentHTML(
          "afterbegin",
          `<p>${reviews.length} monthly reviews · ${reviews.filter((e) => !e.orders.length).length} skipped · ${unresolved.length} reviews ended above a cap</p>`,
        );
      }
      $("wfEvents").innerHTML = b.events
        .map(
          (e, i) =>
            `<details><summary>${esc(e.date)} · ${i ? (e.orders.length ? "Rebalance" : "Skipped") : "Entry"} · ${e.orders.length} orders · ${money(e.fees)} fees</summary>
        ${e.reason ? `<p>${esc(e.reason)} Largest target gap · ${num(e.drift * 100)} pp. ${e.alerts.length ? "Above cap before review · " + esc(e.alerts.join(", ")) : ""} ${e.remaining.length ? "Still above cap · " + esc(e.remaining.join(", ")) : ""}</p>` : ""}
        <p>Training closes · ${esc(e.train_first)} – ${esc(e.train_last)}<br>
        Before fees ${money(e.before)} · After fees ${money(e.after)} · Turnover ${pct(e.turnover)}</p>
        ${
          !e.orders.length
            ? ""
            : table(
                ["Stock", "Order", "Trade CAD", "Prior weight", "After trade"],
                e.orders.map((o) => [
                  o.symbol,
                  o.change > 0 ? "Buy" : "Sell",
                  money(Math.abs(o.change)),
                  pct(o.before),
                  pct(o.target),
                ]),
              )
        }
        </details>`,
        )
        .join("");
    },
    Turnover: (out) => {
      out.innerHTML =
        "<h3>" +
        pct(b.turnover) +
        " cumulative turnover</h3><p>Each rebalance counts half the sum of absolute weight changes. Entry orders incur fees but do not count toward turnover.</p>" +
        table(
          ["Date", "Orders", "Fees", "Turnover"],
          b.events.map((e) => [
            e.date,
            e.orders.length,
            money(e.fees),
            pct(e.turnover),
          ]),
        );
    },
  });
}
