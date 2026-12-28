function reportButton(runs, demo, focus) {
  const box = document.createElement("div");
  box.className = "printTools";
  box.innerHTML =
    '<button type="button">Download report ↓</button><small>8 pages · PDF</small>';
  const b = box.firstChild;
  if (runs.length > 1) {
    const m = document.createElement("select");
    m.setAttribute("aria-label", "Featured strategy in report");
    runs.forEach((r, i) => m.add(new Option(labels[r.parameters.strategy], i)));
    m.selectedIndex = focus;
    m.onchange = () => (focus = m.selectedIndex);
    box.prepend("Report focus ", m);
  }
  $("report").querySelector("h3").after(box);
  b.onclick = () => {
    try {
      box.lastChild.textContent = "8 pages · PDF";
      const blob = printLab(runs, demo, focus),
        a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download =
        "Portfolio-Lab-" +
        (demo ? "Example-" : "") +
        runs[focus].parameters.strategy +
        ".pdf";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    } catch (e) {
      console.error(e);
      box.lastChild.textContent = e.message;
      alert("PDF: " + e.message);
    }
  };
}
function printLab(runs, demo, focus) {
  const r = runs[focus],
    b = r.backtest,
    p = r.parameters,
    m = r.benchmark,
    risk = r.risk,
    vals = b.portfolio_values,
    name = labels[p.strategy] + " / " + scheduleName(p),
    period = (v) => v[0].date + "  /  " + v.at(-1).date,
    dates = period(vals);
  const date = new Date().toLocaleDateString("en-CA", {
      month: "short",
      year: "numeric",
      day: "numeric",
    }),
    kind = demo ? "SIMULATED EXAMPLE" : "HISTORICAL TEST";
  const ink = "40332f",
    gold = "edc58e",
    paper = "f9f6ed",
    muted = "725f54",
    rule = "dbd0c2",
    wine = "963e50",
    teal = "256453",
    blue = "476888",
    violet = "816490",
    pal = [ink, wine, blue, violet, teal, "bb864a"];
  const colors = (h) =>
    h
      .match(/../g)
      .map((x) => (parseInt(x, 16) / 255).toFixed(3))
      .join(" ");
  const safe = (x) =>
    String(x)
      .replace(/[–—−]/g, "-")
      .replace(/[’‘]/g, "'")
      .replace(/[^ -~]/g, " ")
      .replace(/[()\\]/g, "\\$&");
  let pages = [],
    out = "",
    dark = false;
  const draw = (s) => (out += s + "\n"),
    rect = (x, y, w, h, c) =>
      draw(colors(c) + " rg " + [x, 842 - y - h, w, h].join(" ") + " re f");
  function line(points, c, w = 1) {
    draw(
      colors(c) +
        " RG " +
        w +
        " w 1 J 1 j " +
        points
          .map(
            ([x, y], i) =>
              x.toFixed(2) + " " + (842 - y).toFixed(2) + (i ? " l" : " m"),
          )
          .join(" ") +
        " S",
    );
  }
  const ctx = document.createElement("canvas").getContext("2d");
  function txt(x, y, t, size = 11, c = ink, f = 1, right = false, max = 510) {
    ctx.font =
      (f === 3 ? "italic " : "") +
      size +
      "px " +
      (f === 2 ? "Arial" : "Times New Roman");
    let width = ctx.measureText(String(t)).width;
    if (width > max) {
      size *= max / width;
      width = max;
    }
    draw(
      "BT /F" +
        f +
        " " +
        size +
        " Tf " +
        colors(c) +
        " rg " +
        (right ? x - width : x) +
        " " +
        (842 - y) +
        " Td (" +
        safe(t) +
        ") Tj ET",
    );
  }
  const h = (y, t) => txt(44, y, t, 23),
    tiny = (x, y, t) => txt(x, y, t, 9, dark ? gold : muted, 2);
  function para(y, t, c = ink, size = 13) {
    let row = "";
    ctx.font = size + "px Times New Roman";
    for (const word of t.split(" ")) {
      if (ctx.measureText(row + " " + word).width > 494) {
        txt(44, y, row, size, c);
        row = "";
        y += size + 5;
      }
      row += (row ? " " : "") + word;
    }
    txt(44, y, row, size, c);
  }
  function page(title, sub, cover = false) {
    if (out) pages.push(out);
    out = "";
    dark = cover;
    const fg = cover ? paper : ink,
      edge = cover ? "806b5c" : rule;
    rect(0, 0, 595, 842, cover ? ink : paper);
    for (let j = 0; j < 5; j++) {
      let y = 34 + [5, 1, 4, -2, -6][j],
        x = 45 + j * 6;
      rect(x, y, 3, 8, cover ? gold : ink);
      rect(x + 1, y - 3, 1, 14, cover ? gold : ink);
    }
    txt(86, 43, "PORTFOLIO LAB", 14, fg);
    txt(551, 42, kind + "   /   CAD", 9, fg, 2, true);
    rect(44, 60, 507, 0.7, edge);
    txt(44, 110, title, 34, fg);
    txt(44, 134, sub, 12, cover ? gold : muted, 3);
    rect(44, 783, 507, 0.7, edge);
    txt(44, 805, "Chloe Pang    /    " + date + "    /    " + name, 10, fg, 2);
    txt(551, 805, "0" + (pages.length + 1) + "   /   08", 10, fg, 2, true);
  }
  function row(y, arr, head = false, ht = 24) {
    let step = 342 / (arr.length - 1);
    if (head) rect(44, y - ht * 0.68, 507, ht, ink);
    arr.forEach((v, i) =>
      txt(
        i ? 545 - (arr.length - 1 - i) * step : 50,
        y,
        v,
        head ? 9 : Math.min(12, ht * 0.72),
        head ? paper : ink,
        head ? 2 : 1,
        !!i,
        i ? step - 5 : 153,
      ),
    );
    if (!head) rect(44, y + ht * 0.32, 507, 0.5, rule);
  }
  function chart(y, H, series, start, end, fmt, cols = pal) {
    const flat = series.flat(),
      lo = Math.min(...flat),
      hi = Math.max(...flat),
      range = hi - lo || 1;
    for (let j = 0; j < 5; j++) {
      let yy = y + (H * j) / 4;
      rect(108, yy, 443, 0.5, dark ? "705e52" : rule);
      txt(
        100,
        yy + 3,
        fmt(hi - (range * j) / 4),
        9,
        dark ? paper : muted,
        2,
        true,
        59,
      );
    }
    for (let i = series.length - 1; i >= 0; i--)
      line(
        series[i].map((v, j) => [
          108 + (443 * j) / Math.max(1, series[i].length - 1),
          y + (H * (hi - v)) / range,
        ]),
        cols[i],
        i ? 1.25 : 2.2,
      );
    txt(108, y + H + 17, start, 9, dark ? paper : muted, 2);
    txt(551, y + H + 17, end, 9, dark ? paper : muted, 2, true);
  }
  const cash = (x) => "$" + Math.round(x).toLocaleString("en-CA"),
    signed = (x) => (x < 0 ? "-" : "+") + money(Math.abs(x)),
    pp = (x) => num(x * 100) + " pp";
  function legend(y, names) {
    names.forEach((n, i) => {
      let x = 44 + (i * 507) / names.length;
      rect(x, y - 7, 10, 6, pal[i]);
      txt(x + 16, y, n, 10, ink, 2, false, 507 / names.length - 20);
    });
  }
  page(
    "Portfolio review",
    dates +
      "     /     " +
      p.tickers.length +
      " candidates     /     " +
      b.holdings +
      " holdings",
    true,
  );
  txt(44, 194, name, 26, paper, 3, false, 505);
  tiny(44, 240, "ENDING VALUE");
  txt(44, 296, money(b.final_value), 54, gold);
  [
    ["STARTING VALUE", money(b.initial_investment)],
    ["NET CHANGE", signed(b.profit_loss)],
    ["TOTAL RETURN", pct(b.total_return)],
  ].forEach(([a, d], i) => {
    tiny(44 + 174 * i, 342, a);
    txt(44 + 174 * i, 371, d, 23, paper, 1, false, 166);
  });
  chart(
    415,
    160,
    [vals.map((x) => x.value)],
    vals[0].date,
    vals.at(-1).date,
    cash,
    [gold],
  );
  const gap = b.total_return - m.summary[1]["Return (%)"] / 100;
  para(
    645,
    "After " +
      money(b.transaction_cost) +
      " in trading fees, the portfolio finished " +
      gapText(gap) +
      " an equal split held from entry. Its largest decline from a previous peak was " +
      pct(Math.abs(b.max_drawdown)) +
      ".",
    paper,
    15,
  );
  tiny(
    44,
    735,
    demo
      ? "ILLUSTRATIVE PRICES ONLY   /   NO ACTUAL MARKET RETURNS"
      : "HISTORICAL SIMULATION   /   NO TRADES EXECUTED",
  );
  const { held } = exposure(r),
    sector = (k) =>
      demo
        ? tags.get(k)?.[0] || "Unclassified"
        : b.sectors[k] || "Unclassified",
    sectors = {};
  held.forEach(
    ([k, w]) => (sectors[sector(k)] = (sectors[sector(k)] || 0) + w),
  );
  page(
    "Portfolio allocation",
    "Initial holdings   /   " +
      money(b.costs.total_invested) +
      " invested   /   " +
      money(b.costs.remaining_cash) +
      " cash",
  );
  let x = 44;
  const groups = Object.entries(sectors).sort((a, b) => b[1] - a[1]),
    g = groups.slice(0, 5);
  if (groups.length > 5)
    g.push(["Other sectors", groups.slice(5).reduce((a, v) => a + v[1], 0)]);
  g.forEach(([k, w], i) => {
    rect(x, 164, w * 507, 14, pal[i]);
    x += w * 507;
    const z = 44 + 172 * (i % 3),
      y = 201 + 20 * Math.floor(i / 3);
    rect(z, y - 7, 7, 7, pal[i]);
    txt(z + 12, y, k + "  " + pct(w), 11, ink, 1, false, 150);
  });
  const ht = Math.min(40, 445 / held.length);
  row(
    265,
    ["Stock / sector", "Weight", "Initial CAD", "Final CAD", "Gain CAD"],
    true,
  );
  held.forEach(([k, w], i) => {
    let a = b.attribution[k];
    row(
      281 + ht * (i + 0.5),
      [
        k + "   /   " + sector(k),
        pct(w),
        money(a.initial),
        money(a.ending),
        signed(a.gain),
      ],
      false,
      ht,
    );
  });
  para(
    751,
    "Weights apply to invested capital. Gains track price changes while held, before fees. Only initial positions appear here." +
      (demo
        ? " Example sector names follow the map. The model used simulated groups."
        : ""),
    muted,
    11,
  );
  const keys = m.summary.map((a) => a.name),
    v = m.values;
  page(
    demo ? "Simulated performance" : "Historical performance",
    "Portfolio value in CAD   /   " + dates,
  );
  legend(175, keys);
  chart(
    200,
    237,
    keys.map((k) => v.map((x) => x[k])),
    v[0].date,
    v.at(-1).date,
    cash,
  );
  h(511, "Market comparison");
  row(
    549,
    ["Benchmark", "Final CAD", "Return", "Volatility", "Sharpe", "Drawdown"],
    true,
  );
  m.summary.forEach((a, i) =>
    row(581 + i * 28, [
      a.name,
      money(a["Final Value"]),
      pct(a["Return (%)"] / 100),
      pct(a["Volatility (%)"] / 100),
      num(a.Sharpe),
      pct(a["Max Drawdown (%)"] / 100),
    ]),
  );
  para(
    710,
    "Equal weight holds the initial stocks. VFV and XIC represent US and Canadian equities through Canadian-listed funds. Each fund incurs one initial purchase fee. Volatility is annualized.",
    muted,
  );
  page(
    "Risk analysis",
    "Decline from the highest portfolio value reached so far, including starting capital",
  );
  let peak = b.initial_investment;
  const dd = vals.map((t) => {
    peak = Math.max(peak, t.value);
    return t.value / peak - 1;
  });
  chart(177, 160, [dd], vals[0].date, vals.at(-1).date, pct, [wine]);
  h(408, "Risk and downside");
  [
    ["Annual volatility", pct(b.annual_volatility)],
    ["Maximum drawdown", pct(b.max_drawdown)],
    ["Sharpe ratio", num(b.sharpe_ratio)],
    ["Sortino ratio", num(risk.sortino_ratio)],
    ["Beta vs VFV", num(risk.beta)],
    ["Best / worst day", pct(risk.best_day) + " / " + pct(risk.worst_day)],
    ["Daily VaR", pct(risk.var) + "   /   " + money(risk.var_amount)],
    ["Daily CVaR", pct(risk.cvar) + "   /   " + money(risk.cvar_amount)],
  ].forEach((a, i) => row(442 + i * 27, a));
  para(
    674,
    "At " +
      pct(p.confidence) +
      " confidence, VaR estimates a daily loss threshold. CVaR averages losses in the tail. Dollar amounts use the starting balance. Losses can exceed both estimates.",
    muted,
  );
  para(
    737,
    "Daily risk metrics use returns after the opening purchase. Drawdown includes the opening fee. The annual risk-free rate was " +
      pct(p.risk_free_rate) +
      ".",
    muted,
    11,
  );
  const bs = runs.map((q) => q.backtest),
    names = runs.map((q) => labels[q.parameters.strategy]),
    same = new Set(bs.map((q) => period(q.portfolio_values))).size === 1;
  if (bs.length > 1) {
    page(
      "Strategy comparison",
      same
        ? "Same starting capital and date range   /   " + dates
        : "Different test windows. Dates are shown for each strategy below.",
    );
    const maps = bs.map(
        (q) => new Map(q.portfolio_values.map((t) => [t.date, t.value])),
      ),
      common = [...maps[0].keys()].filter((d) => maps.every((a) => a.has(d)));
    legend(170, names);
    if (common.length > 1)
      chart(
        196,
        180,
        maps.map((a) => common.map((d) => a.get(d))),
        common[0],
        common.at(-1),
        cash,
      );
    else para(260, "Too few shared dates to compare paths.");
    row(444, ["Measure", ...names], true);
    [
      ["First observation", (q) => q.portfolio_values[0].date],
      ["Last observation", (q) => q.portfolio_values.at(-1).date],
      ["Final value", (q) => money(q.final_value)],
      ["Total return", (q) => pct(q.total_return)],
      ["Annual volatility", (q) => pct(q.annual_volatility)],
      ["Maximum drawdown", (q) => pct(q.max_drawdown)],
      ["Sharpe ratio", (q) => num(q.sharpe_ratio)],
      ["Trading fees", (q) => money(q.transaction_cost)],
      ["Positions", (q) => q.holdings],
    ].forEach(([a, fn], i) => row(474 + 25 * i, [a, ...bs.map(fn)]));
    para(
      710,
      "The chart uses shared trading days. The table covers each full test. Strategy names describe training objectives. Performance is measured afterward on a separate set of dates.",
      muted,
    );
  } else {
    page(
      "Efficient frontier",
      "Training estimates for the initial holdings   /   " +
        p.train_start +
        " to " +
        p.train_end +
        " (end excluded)",
    );
    let f = (r.frontier || []).filter(
      (t) => Number.isFinite(t.volatility) && Number.isFinite(t.return),
    );
    if (f.length) {
      const xs = f.map((t) => t.volatility),
        ys = f.map((t) => t.return),
        min = Math.min(...xs),
        max = Math.max(...xs),
        bottom = Math.min(...ys),
        top = Math.max(...ys);
      tiny(44, 180, "ESTIMATED ANNUAL RETURN");
      for (let i = 0; i < 5; i++) {
        rect(105, 212 + i * 52, 446, 0.5, rule);
        txt(
          95,
          215 + i * 52,
          pct(top - ((top - bottom) * i) / 4),
          10,
          muted,
          2,
          true,
        );
      }
      const pts = f.map((t) => [
        105 + (446 * (t.volatility - min)) / (max - min || 1),
        212 + (208 * (top - t.return)) / (top - bottom || 1),
      ]);
      line(pts, teal, 2);
      txt(105, 440, pct(min));
      txt(551, 440, pct(max), 11, ink, 1, true);
      tiny(262, 461, "ANNUAL VOLATILITY");
      row(516, ["Sampled portfolio", "Volatility", "Return", "Sharpe"], true);
      [
        ["Lowest volatility", "volatility", 1],
        ["Highest Sharpe", "sharpe", -1],
        ["Highest return", "return", -1],
      ].forEach(([label, k, d], i) => {
        const a = f
          .filter((t) => Number.isFinite(t[k]))
          .sort((a, b) => d * (a[k] - b[k]))[0];
        if (!a) return;
        const [x, y] = pts[f.indexOf(a)];
        rect(x - 3, y - 3, 6, 6, wine);
        row(550 + i * 30, [
          label,
          pct(a.volatility),
          pct(a.return),
          num(a.sharpe),
        ]);
      });
    } else
      para(
        232,
        "No feasible frontier was returned for these training data and constraints.",
      );
    para(
      664,
      "The curve shows estimated risk and return as the model changes the weights on these stocks. The highest sampled Sharpe ratio applies only to the points tested.",
      muted,
    );
    para(
      738,
      "Choose Compare all strategies in Portfolio Lab to include a three-strategy comparison on this page.",
      muted,
      11,
    );
  }
  const picks = [...document.querySelectorAll("#pairDrivers select")].map(
    (el) => +el.value,
  );
  const pair = same && picks.length === 2 && picks[0] !== picks[1],
    a = pair ? bs[picks[0]] : b,
    z = pair ? bs[picks[1]] : null;
  const diff = (fn) => fn(a) - (z ? fn(z) : 0),
    gain = (t, k) => t.attribution[k]?.gain ?? 0;
  const entries = [
    ...new Set([
      ...Object.keys(a.attribution),
      ...Object.keys(z?.attribution || {}),
    ]),
  ]
    .map((k) => [k, diff((t) => gain(t, k))])
    .sort((u, v) => Math.abs(v[1]) - Math.abs(u[1]));
  const total = entries.reduce((s, t) => s + t[1], 0),
    fees = diff((t) => -t.transaction_cost),
    net = diff((t) => t.profit_loss);
  if (
    !Number.isFinite(total + fees - net) ||
    Math.abs(total + fees - net) > 0.005
  )
    throw Error("Reconciliation failed");
  page(
    "Performance attribution",
    pair
      ? names[picks[0]] +
          " minus " +
          names[picks[1]] +
          "   /   difference in CAD gains"
      : name + "   /   contribution to net profit or loss",
  );
  const shown = entries.slice(0, 8);
  if (entries.length > 8)
    shown.push([
      "Other stocks",
      entries.slice(8).reduce((s, t) => s + t[1], 0),
    ]);
  const scale = Math.max(0.01, ...shown.map((t) => Math.abs(t[1])));
  tiny(44, 164, "LARGEST DRIVERS BY MAGNITUDE");
  tiny(392, 164, "CAD");
  tiny(510, 164, "POINTS");
  shown.forEach(([k, v], i) => {
    let y = 188 + i * 22,
      w = (110 * Math.abs(v)) / scale;
    txt(44, y, k, 11, ink, 1, false, 80);
    rect(240, y - 12, 0.5, 17, rule);
    rect(v < 0 ? 240 - w : 240, y - 7, w, 6, v < 0 ? wine : teal);
    txt(440, y, signed(v), 11, ink, 1, true);
    txt(550, y, pp(v / a.initial_investment), 11, ink, 1, true);
  });
  row(
    405,
    ["Stock gains", "Fee impact", pair ? "Net difference" : "Net change"],
    true,
  );
  row(433, [signed(total), signed(fees), signed(net)]);
  para(
    469,
    "Points are percentages of starting capital. Totals use unrounded amounts. " +
      (pair
        ? "A stock absent from a strategy contributes zero to that side."
        : "Each contribution is the gain while held, before trading fees."),
    muted,
    11,
  );
  h(531, "Method and limits");
  para(
    561,
    "Training ran from " +
      p.train_start +
      " to " +
      p.train_end +
      " (end excluded). The model used " +
      p.min_holdings +
      " to " +
      p.max_holdings +
      " holdings, " +
      pct(p.min_weight) +
      " to " +
      pct(p.max_weight) +
      " per position and a " +
      pct(p.max_sector_weight) +
      " sector cap. Each buy or sell cost " +
      money(p.fee_per_trade) +
      ".",
    ink,
    12,
  );
  para(
    618,
    "The model scores stocks before optimizing weights. This can miss a global optimum. The test allows fractional holdings with no final liquidation fees, slippage or taxes. " +
      (demo
        ? "All prices and optimization groups in this example are simulated."
        : "Adjusted prices from Yahoo Finance are expressed in CAD. Current classifications and a preset universe can bias historical results."),
    ink,
    12,
  );
  if(p.frequency==="Smart")
    para(687,"Smart monthly review / "+num(p.drift_threshold*100)+" pp drift / "+money(p.min_trade)+" minimum / "+pct(p.turnover_limit)+" turnover cap / "+num(p.fee_penalty)+"x fees",muted,10);
  para(
    717,
    "Educational simulation only. Past results do not predict future returns. This report does not provide investment advice.",
    wine,
    13,
  );
  {
    const prefs = inputsFor(b),
      base = p.investment - (b.entry_fee ?? b.transaction_cost);
    const mc = prefs.mc || {
      seed: 23719,
      years: 5,
      target: (p.investment * 1.5).toFixed(2),
      valid: true,
    };
    if (!mc.valid) throw Error("Enter a valid CAD target under Simulation.");
    if (prefs.test?.error) throw Error(prefs.test.error);
    const years = mc.years,
      goal = +mc.target;
    page(
      "Monte Carlo simulation",
      name +
        "   /   " +
        years +
        "-year horizon   /   10,000 paths   /   " +
        (prefs.mc ? "Current settings" : "Default settings"),
    );
    function trio(y, items) {
      items.forEach(([k, v, c], i) => {
        tiny(44 + 173 * i, y, k);
        txt(44 + 173 * i, y + 28, v, 21, c || ink, 1, false, 160);
      });
    }
    const ratios = vals.slice(1).map((x, i) => x.value / vals[i].value);
    if (!ratios.length || ratios.some((x) => !(x > 0 && Number.isFinite(x))))
      para(210, "Insufficient daily returns to run this simulation.");
    else {
      const iter = monthlyPaths(ratios, base, 10000, 12 * years, mc.seed);
      let step;
      do {
        step = iter.next();
      } while (!step.done);
      const { rows, end } = step.value,
        last = rows.at(-1),
        hits = end.filter((x) => x >= goal).length,
        losses = end.filter((x) => x < p.investment).length;
      trio(176, [
        ["MEDIAN ENDING VALUE", money(last[2])],
        ["LOSS FREQUENCY", pct(losses / 10000), wine],
        ["AT OR ABOVE TARGET", pct(hits / 10000), teal],
      ]);
      const high = Math.max(p.investment, ...rows.map((x) => x[4])),
        low = Math.min(p.investment, ...rows.map((x) => x[0])),
        span = Math.max(high - low, p.investment * 0.02);
      const Y = (v) => 270 + (183 * (high - v)) / span,
        points = (k) =>
          rows.map((x, i) => [108 + (443 * i) / (rows.length - 1), Y(x[k])]);
      function shade(u, v, c) {
        draw(
          colors(c) +
            " rg " +
            points(u)
              .concat(points(v).reverse())
              .map(
                ([x, y], i) =>
                  x.toFixed(2) + " " + (842 - y).toFixed(2) + (i ? " l" : " m"),
              )
              .join(" ") +
            " h f",
        );
      }
      shade(0, 4, "f0e2cc");
      shade(1, 3, "dfba86");
      for (let i = 0; i < 5; i++) {
        let y = 270 + (183 * i) / 4;
        rect(108, y, 443, 0.4, rule);
        txt(101, y + 3, cash(high - (span * i) / 4), 9, muted, 2, true, 57);
      }
      const inside = Y(goal) >= 270 && Y(goal) <= 453;
      [
        ["Middle 90%", "f0e2cc"],
        ["Middle 50%", "dfba86"],
        ["Median", ink],
        ["Capital", wine],
        ...(inside ? [["Target", blue]] : []),
      ].forEach(([k, c], i) => {
        rect(44 + 104 * i, 232, 12, 7, c);
        txt(61 + 104 * i, 239, k, 10, ink, 2);
      });
      draw("[4 3] 0 d");
      for (const [v, c] of [
        [p.investment, wine],
        ...(inside ? [[goal, blue]] : []),
      ])
        line(
          [
            [108, Y(v)],
            [551, Y(v)],
          ],
          c,
          1.1,
        );
      draw("[] 0 d");
      line(points(2), ink, 2);
      txt(108, 471, "Start", 9, muted, 2);
      txt(329, 471, "Month " + years * 6, 9, muted, 2, true);
      txt(551, 471, "Year " + years, 9, muted, 2, true);
      row(
        512,
        ["Ending values", "5th percentile", "Median", "95th percentile"],
        true,
      );
      row(539, [
        "Year " + years,
        money(last[0]),
        money(last[2]),
        money(last[4]),
      ]);
      para(
        579,
        hits.toLocaleString("en-CA") +
          " of 10,000 paths finished at or above " +
          money(goal) +
          ". " +
          losses.toLocaleString("en-CA") +
          " ended below the original " +
          money(p.investment) +
          "." +
          (inside ? "" : " The target falls outside the chart scale."),
        ink,
        13,
      );
      h(641, "How to read the bands");
      para(
        665,
        "Each path starts at " +
          money(base) +
          " after fees. We draw from " +
          ratios.length +
          " test returns with replacement, using 252 draws per year. Shading shows the middle 50% and 90% of values each month. Seed " +
          mc.seed +
          ".",
        muted,
        12,
      );
      para(
        735,
        "These scenarios assume independent days. They may miss long downturns and unfamiliar events. The frequencies describe this simulation only.",
        wine,
        11,
      );
    }
    const positions = Object.entries(b.attribution).filter(([,x])=>x.initial>0).map(([ticker, x]) => ({
      ticker,
      initial: x.initial,
      group: sector(ticker),
    }));
    const replay = prefs.history && prefs.test;
    const caption =
      prefs.test?.caption.replaceAll("·", " / ") ||
      "Default hypothetical sector shocks   /   CAD";
    page("Stress test", caption + "   /   " + name);
    const groups = new Map(),
      missing = [];
    for (const x of positions) {
      const change = prefs.test
        ? prefs.test.changes[x.ticker]
        : initialShock(x.group) / 100;
      if (!Number.isFinite(change)) {
        missing.push(x);
        continue;
      }
      const q = groups.get(x.group) || { amount: 0, gain: 0 };
      q.amount += x.initial;
      q.gain += x.initial * change;
      groups.set(x.group, q);
    }
    if (missing.length) {
      const invested = positions.reduce((s, x) => s + x.initial, 0);
      tiny(44, 188, "INVESTED CAPITAL COVERED");
      txt(
        44,
        236,
        pct(1 - missing.reduce((s, x) => s + x.initial, 0) / invested),
        36,
        wine,
      );
      para(
        290,
        "The full portfolio change cannot be calculated for this window. Missing stock or currency prices have not been treated as zero returns.",
      );
      h(375, "Unavailable holdings");
      para(411, missing.map((x) => x.ticker).join(", "), muted);
      para(
        692,
        "Select another window under Historical replay or use Sector shocks to test the entire allocation.",
        muted,
      );
    } else {
      const sorted = [...groups].sort((a, b) => a[1].gain - b[1].gain);
      const delta = sorted.reduce((s, x) => s + x[1].gain, 0),
        after = Math.abs(base + delta) < 1e-7 ? 0 : base + delta;
      trio(176, [
        [
          "ESTIMATED " + (delta > 0 ? "GAIN" : "LOSS"),
          money(Math.abs(delta)),
          delta < 0 ? wine : teal,
        ],
        ["PORTFOLIO CHANGE", pct(delta / base)],
        [
          "RECOVERY REQUIRED",
          after === 0 ? "Impossible" : pct(Math.max(0, -delta / after)),
        ],
      ]);
      [
        ["Before", base, muted],
        ["After", after, delta < 0 ? wine : teal],
      ].forEach(([k, v, c], i) => {
        const y = 249 + i * 28;
        txt(44, y, k, 12);
        rect(100, y - 9, 337, 8, rule);
        rect(100, y - 9, (337 * v) / Math.max(base, after), 8, c);
        txt(551, y, money(v), 12, ink, 1, true, 110);
      });
      h(330, "Impact by sector");
      row(
        365,
        [
          "Sector",
          "Initial CAD",
          replay ? "Sector return" : "Shock",
          "Impact CAD",
        ],
        true,
      );
      if (sorted.length > 12) {
        const rest = sorted.splice(11);
        sorted.push([
          "Other sectors",
          rest.reduce(
            (s, [k, x]) => ({
              amount: s.amount + x.amount,
              gain: s.gain + x.gain,
            }),
            { amount: 0, gain: 0 },
          ),
        ]);
      }
      const ht = Math.min(34, 270 / sorted.length);
      sorted.forEach(([k, x], i) =>
        row(
          380 + ht * (i + 0.6),
          [k, money(x.amount), pct(x.gain / x.amount), signed(x.gain)],
          false,
          ht,
        ),
      );
      para(
        682,
        "The starting balance excludes " +
          money(b.entry_fee ?? b.transaction_cost) +
          " in entry fees. Cash stays unchanged. Recovery measures the gain needed to return to " +
          money(base) +
          " after the shock.",
        muted,
        12,
      );
      para(
        733,
        replay
          ? "This replay applies Yahoo Finance adjusted CAD returns between two closing dates to positions selected later. It does not measure the worst decline within the period."
          : "These one-time sector moves are hypothetical. All stocks in each sector receive the same shock. The test does not estimate how likely this scenario is.",
        wine,
        11,
      );
    }
  }

  pages.push(out);
  const obj = [
    "",
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Count 8 /Kids [6 0 R 8 0 R 10 0 R 12 0 R 14 0 R 16 0 R 18 0 R 20 0 R] >>",
    ...["Times-Roman", "Helvetica", "Times-Italic"].map(
      (f) => "<< /Type /Font /Subtype /Type1 /BaseFont /" + f + " >>",
    ),
  ];
  pages.forEach((s, i) => {
    if (/NaN|Infinity/.test(s)) throw Error("Invalid chart");
    obj.push(
      "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> /Contents " +
        (7 + 2 * i) +
        " 0 R >>",
      "<< /Length " + s.length + " >>\nstream\n" + s + "endstream",
    );
  });
  let pdf = "%PDF-1.4\n",
    xref = "xref\n0 " + obj.length + "\n0000000000 65535 f \n";
  for (let i = 1; i < obj.length; i++) {
    xref += String(pdf.length).padStart(10, "0") + " 00000 n \n";
    pdf += i + " 0 obj\n" + obj[i] + "\nendobj\n";
  }
  return new Blob(
    [
      pdf +
        xref +
        "trailer\n<< /Size " +
        obj.length +
        " /Root 1 0 R >>\nstartxref\n" +
        pdf.length +
        "\n%%EOF\n",
    ],
    { type: "application/pdf" },
  );
}
