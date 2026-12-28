function stressView(b, p, dest) {
  const holdings = Object.entries(b.attribution || {}).filter(([,x])=>x.initial>0).map(([ticker, a]) => ({
    ticker,
    value: a.initial,
    sector:
      (/^Group\d+$/.test(b.sectors[ticker])
        ? tags.get(ticker)?.[0]
        : b.sectors[ticker]) || "Unclassified",
  }));
  const base = p.investment - (b.entry_fee ?? b.transaction_cost),
    invested = holdings.reduce((s, h) => s + h.value, 0);
  if (
    !holdings.length ||
    holdings.length !== b.holdings ||
    !Number.isFinite(invested) ||
    invested > base + 0.005 ||
    base <= 0
  ) {
    dest.innerHTML =
      "<p>Complete allocations required. Run analysis again.</p>";
    return;
  }
  const sectors = [...new Set(holdings.map((h) => h.sector))],
    examples = sectors.map(initialShock);
  const demo = source.includes("SIMULATED");
  dest.innerHTML = `<section id="stress"><h3>Stress test</h3><p>How much would your starting portfolio be worth after a market shock?</p>
 <small>${demo ? "Example allocation" : "Initial allocation"} · ${money(base)} CAD after ${money((b.entry_fee ?? b.transaction_cost))} in fees · ${holdings.length} stocks · ${sectors.length} sectors</small>
 <div class="stModes"><button type="button" aria-pressed="true">Sector shocks</button><button type="button" aria-pressed="false">Historical replay</button></div>
 <div id="stSetup"></div><div id="stResults" aria-live="polite"></div>
 <details><summary>How to read this test</summary><p>Both tests use your initial positions after purchase fees. Cash stays unchanged. Each sector’s contribution is the sum of its stocks’ changes in CAD. Recovery measures the gain required to return to the pre-shock balance. No additional fees, trades, deposits or taxes are modeled.</p>
 <p>Custom shocks are hypothetical one-time changes in CAD. Historical replay applies Yahoo Finance adjusted closing returns in CAD, including USD/CAD changes for US stocks. It uses today’s selected list and sector labels, so it can have survivorship bias. It compares two dates only and does not measure the largest decline in between.</p></details></section>`;
  const setup = $("stSetup"),
    out = $("stResults"),
    modes = dest.querySelectorAll(".stModes button");
  const prefs = inputsFor(b);
  let generation = 0,
    shocks = prefs.shocks?.slice() || examples.slice(),
    windowKey = prefs.windowKey || "2020";
  function show(changes, caption) {
    prefs.test = { changes, caption };
    const missing = holdings.filter((h) => !Number.isFinite(changes[h.ticker])),
      covered = invested - missing.reduce((s, h) => s + h.value, 0);
    const groups = new Map(),
      lines = [];
    for (const h of holdings) {
      const r = changes[h.ticker],
        ok = Number.isFinite(r),
        gain = h.value * r;
      if (ok) groups.set(h.sector, (groups.get(h.sector) || 0) + gain);
      lines.push([
        h.ticker,
        h.sector,
        money(h.value),
        ok ? pct(r) : "Unavailable",
        ok ? signedCash(gain) : "—",
      ]);
    }
    const detail =
      "<details><summary>Stock breakdown · " +
      holdings.length +
      "</summary>" +
      table(
        ["Symbol", "Sector", "Initial CAD", "Change", "Impact CAD"],
        lines,
      ) +
      "</details>";
    if (missing.length) {
      out.innerHTML =
        "<p>" +
        esc(caption) +
        "</p><h4>" +
        pct(covered / invested) +
        " of invested capital covered</h4><p>Missing prices or currency data for " +
        esc(missing.map((h) => h.ticker).join(", ")) +
        ". Full results are hidden. Try another window or check the data connection.</p>" +
        detail;
      return;
    }
    const sorted = [...groups].sort((a, b) => a[1] - b[1]),
      delta = sorted.reduce((s, x) => s + x[1], 0),
      after = Math.abs(base + delta) < 1e-7 ? 0 : base + delta;
    const scale = Math.max(base, after),
      peak = Math.max(0.01, ...sorted.map((x) => Math.abs(x[1])));
    out.innerHTML =
      "<small>" +
      esc(caption) +
      "</small>" +
      stats([
        [
          delta > 0 ? "Estimated gain" : "Estimated loss",
          money(Math.abs(delta)),
          delta < 0 ? "red" : "green",
        ],
        ["Remaining value", money(after)],
        ["Portfolio change", pct(delta / base), delta < 0 ? "red" : "green"],
        [
          "Recovery required",
          after === 0 ? "Impossible" : pct(Math.max(0, -delta / after)),
        ],
      ]) +
      "<h4>Before &amp; after</h4>" +
      [
        ["Before", base],
        ["After", after],
      ]
        .map(
          ([k, v]) =>
            '<div class="stLine"><span>' +
            k +
            '</span><div class="stTrack"><i style="width:' +
            (100 * v) / scale +
            "%;background:var(" +
            (k === "Before" ? "--muted" : delta < 0 ? "--loss" : "--accent") +
            ')"></i></div><span>' +
            money(v) +
            "</span></div>",
        )
        .join("") +
      "<h4>Impact by sector</h4>" +
      sorted
        .map(
          ([k, v]) =>
            '<div class="stLine"><span>' +
            esc(k) +
            '</span><div class="stTrack split"><i style="width:' +
            (50 * Math.abs(v)) / peak +
            "%;" +
            (v < 0
              ? "right:50%;background:var(--loss)"
              : "left:50%;background:var(--accent)") +
            '"></i></div><span>' +
            signedCash(v) +
            "</span></div>",
        )
        .join("") +
      detail;
  }
  function custom() {
    setup.innerHTML =
      '<p>Set a one-time change for each sector, from −100% to +100%. The starting values are examples.</p><div class="stGrid">' +
      sectors
        .map(
          (s, i) =>
            "<label>" +
            esc(s) +
            '<span><input type="number" required min="-100" max="100" step="any" value="' +
            shocks[i] +
            '"> %</span></label>',
        )
        .join("") +
      '</div><div class="stActions"><button type="button">Reset examples</button><button type="button">Set all to zero</button></div>';
    const inputs = [...setup.querySelectorAll("input")];
    function update() {
      if (inputs.some((x) => !x.validity.valid)) {
        prefs.test = { error: "Correct the sector changes under Stress Test." };
        out.textContent =
          "Enter a change between −100% and +100% for every sector.";
        return;
      }
      shocks = inputs.map((x) => x.valueAsNumber);
      prefs.shocks = shocks.slice();
      prefs.history = false;
      show(
        Object.fromEntries(
          holdings.map((h) => [
            h.ticker,
            shocks[sectors.indexOf(h.sector)] / 100,
          ]),
        ),
        "Hypothetical scenario · CAD",
      );
    }
    inputs.forEach((x) => (x.oninput = update));
    setup.querySelectorAll("button").forEach(
      (x, i) =>
        (x.onclick = () => {
          inputs.forEach((el, j) => (el.value = i ? 0 : examples[j]));
          update();
        }),
    );
    update();
  }
  function historical() {
    setup.innerHTML =
      '<p>Apply historical price changes to the same starting positions. These holdings were selected later.</p><div class="stActions"><select aria-label="Historical window"><option value="2008">2008 · Financial crisis</option><option value="2020">2020 · COVID-19 sell-off</option><option value="2022">2022 · Rate hikes</option></select><button type="button">Run replay →</button></div><p></p>';
    const select = setup.querySelector("select"),
      btn = setup.querySelector("button");
    select.value = windowKey;
    select.onchange = () => {
      windowKey = select.value;
      prefs.windowKey = windowKey;
      prefs.history = true;
      prefs.test = {
        error: "Run the selected historical replay or switch to Sector shocks.",
      };
      generation++;
      btn.disabled = false;
      out.textContent = "";
      setup.lastChild.textContent =
        {
          2008: "2007-12-31 → 2008-12-31",
          2020: "2020-02-19 → 2020-03-23",
          2022: "2021-12-31 → 2022-12-30",
        }[windowKey] + " · Close to close";
    };
    select.onchange();
    if (prefs.replay?.key === windowKey)
      show(prefs.replay.changes, prefs.replay.caption);
    btn.onclick = async () => {
      prefs.test = {
        error: "Wait for a successful replay or switch to Sector shocks.",
      };
      prefs.replay = null;
      if (!local) {
        out.textContent =
          "Open the site through launch.py to load historical prices.";
        return;
      }
      const token = ++generation;
      btn.disabled = true;
      out.textContent = "Loading adjusted prices and exchange rates…";
      try {
        const res = await fetch("/api/stress", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            symbols: holdings.map((h) => h.ticker),
            window: windowKey,
          }),
          signal: AbortSignal.timeout(120000),
        });
        if (!res.ok) throw Error();
        const data = await res.json();
        if (token === generation && out.isConnected) {
          const caption =
            "Historical replay · " + data.start + " to " + data.end + " · CAD";
          prefs.replay = { key: windowKey, changes: data.returns, caption };
          show(data.returns, caption);
        }
      } catch {
        if (token === generation)
          out.textContent =
            "Replay unavailable. Check your connection and launch launch.py, then try again.";
      } finally {
        btn.disabled = false;
      }
    };
  }
  modes.forEach(
    (el, i) =>
      (el.onclick = () => {
        generation++;
        modes.forEach((x) => x.setAttribute("aria-pressed", String(x === el)));
        out.textContent = "";
        i ? historical() : custom();
      }),
  );
  if (prefs.history) modes[1].click();
  else custom();
}
