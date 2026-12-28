const reportInputs = new WeakMap();
function inputsFor(b) {
  if (!reportInputs.has(b)) reportInputs.set(b, {});
  return reportInputs.get(b);
}
function* monthlyPaths(ratios, start, N, months, seed) {
  const values = new Float64Array(N).fill(start),
    data = [Array(5).fill(start)];
  let state = seed;
  for (let month = 0; month < months; month++) {
    for (let i = 0; i < N; i++) {
      let v = values[i];
      for (let d = 0; d < 21; d++) {
        state ^= state << 13;
        state ^= state >>> 17;
        state ^= state << 5;
        v *= ratios[Math.floor(((state >>> 0) / 4294967296) * ratios.length)];
      }
      values[i] = v;
    }
    const sorted = values.slice().sort();
    if (!Number.isFinite(sorted[N - 1]))
      throw Error("Try a shorter simulation horizon.");
    data.push(
      [0.05, 0.25, 0.5, 0.75, 0.95].map((q) => {
        const x = q * (N - 1),
          i = Math.floor(x);
        return sorted[i] + (sorted[i + 1] - sorted[i]) * (x - i);
      }),
    );
    yield month;
  }
  return { rows: data, end: values };
}
function simulationView(b, p, dest) {
  const series = b.portfolio_values,
    capital = p.investment,
    start = capital - (b.entry_fee ?? b.transaction_cost),
    N = 10000;
  if (
    series.length < 2 ||
    series.some((t) => !Number.isFinite(t.value) || t.value <= 0) ||
    !(start > 0)
  ) {
    dest.innerHTML =
      "<p>Simulation needs positive balances and at least two trading days.</p>";
    return;
  }
  const ratios = series.slice(1).map((t, i) => t.value / series[i].value);
  const demo = source.includes("SIMULATED");
  dest.innerHTML = `<section id="mc"><h3>Monte Carlo simulation</h3>
 <p>What could ${money(capital)} become if daily returns from this test repeated in a different order, with some days drawn more than once?</p>
 <small>${demo ? "Simulated example prices" : "Backtest returns"} · ${ratios.length} daily returns · ${esc(series[0].date)} – ${esc(series.at(-1).date)} · ${esc(labels[p.strategy])} · ${esc(scheduleName(p))}</small>
 <div class="mcControls"><label>Time horizon<select id="mcYears">${[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((y) => '<option value="' + y + '" ' + (y === 5 ? "selected" : "") + ">" + y + " year" + (y === 1 ? "" : "s") + "</option>").join("")}</select></label>
 <label>Target · CAD<input id="mcGoal" type="number" required min="0.01" step="0.01" value="${(capital * 1.5).toFixed(2)}"></label>
 <button id="mcNew" type="button">Resample ↻</button></div>
 <div id="mcOut" aria-live="polite"></div>
 <details><summary>How does this work?</summary><p>Each of 10,000 paths starts with ${money(start)} after ${money((b.entry_fee ?? b.transaction_cost))} in entry fees. Daily returns already include any subsequent trading fees. Each trading day draws one portfolio return at random, with replacement. Returns compound for 21 trading days per month, 252 per year. Changing the target or horizon keeps the same draws for shared months. Resample draws a new set.</p>
 <p>Loss means ending below ${money(capital)}. Success means finishing at or above your target. The bands show percentiles at each month, not individual paths. This assumes independent days and repeats the return distribution of one test period. It can miss prolonged downturns and unseen events. No additional deposits, fees, tax or inflation adjustments. These scenarios are not forecasts.</p></details></section>`;
  const years = $("mcYears"),
    goal = $("mcGoal"),
    out = $("mcOut");
  const prefs = inputsFor(b);
  let seed = prefs.mc?.seed || 23719,
    job = 0,
    rows = [],
    end;
  if (prefs.mc) {
    years.value = prefs.mc.years;
    goal.value = prefs.mc.target;
  }
  function remember() {
    prefs.mc = {
      seed,
      years: +years.value,
      target: goal.value,
      valid: goal.validity.valid && Number.isFinite(goal.valueAsNumber),
    };
  }
  function run() {
    const token = ++job,
      months = 12 * Number(years.value);
    const iter = monthlyPaths(ratios, start, N, months, seed);
    remember();
    end = null;
    out.textContent = "Simulating 10,000 paths…";
    function batch() {
      if (!out.isConnected || token !== job) return;
      try {
        for (let k = 0; k < 6; k++) {
          const step = iter.next();
          if (step.done) {
            rows = step.value.rows;
            end = step.value.end;
            paint();
            return;
          }
        }
        requestAnimationFrame(batch);
      } catch (e) {
        out.textContent = e.message;
      }
    }
    requestAnimationFrame(batch);
  }
  function paint() {
    if (!end) return;
    const target = goal.valueAsNumber,
      valid = goal.validity.valid && Number.isFinite(target),
      last = rows.at(-1),
      M = rows.length - 1;
    let losses = 0,
      hits = 0;
    for (const v of end) {
      if (v < capital) losses++;
      if (v >= target) hits++;
    }
    const lo = Math.min(capital, ...rows.map((r) => r[0])),
      hi = Math.max(capital, ...rows.map((r) => r[4])),
      span = Math.max(hi - lo, capital * 0.02);
    const X = (i) => (i * 800) / M,
      Y = (v) => 20 + (240 * (hi - v)) / span;
    const points = (j) => rows.map((r, i) => X(i) + "," + Y(r[j]));
    const band = (a, z, alpha) =>
      '<polygon fill="var(--accent)" opacity="' +
      alpha +
      '" points="' +
      points(a).concat(points(z).reverse()).join(" ") +
      '"/>';
    const rule = (v, color) =>
      '<path stroke="' +
      color +
      '" stroke-width="1.5" stroke-dasharray="6 6" d="M0 ' +
      Y(v) +
      'h800"/>';
    const visible = valid && Y(target) >= 0 && Y(target) <= 280;
    out.innerHTML =
      `<small>Year ${M / 12} · 10,000 scenarios · CAD</small>` +
      stats([
        ["Median ending value", money(last[2]), "green"],
        ["Loss frequency", pct(losses / N), "red"],
        ["At or above target", valid ? pct(hits / N) : "—"],
        ["5th percentile", money(last[0])],
        ["95th percentile", money(last[4])],
      ]) +
      `<p>${valid ? hits.toLocaleString("en-CA") + " of 10,000 paths finished at or above " + money(target) + "." + (!visible ? " The target falls outside the chart scale." : "") : "Enter a positive target with up to two decimal places."}</p>
 <div class="mcKey"><span>━━ Median</span><span>▰ Middle 50%</span><span>▱ Middle 90%</span><span style="color:var(--muted)">┄ Starting capital</span>${visible ? '<span style="color:var(--us)">┄ Target</span>' : ""}</div>
 <div class="mcPlot"><div>${[0, 1, 2, 3, 4].map((i) => '<small style="top:' + (20 + i * 60) / 2.8 + '%">' + money(hi - (i * span) / 4) + "</small>").join("")}</div>
 <svg id="mcFan" viewBox="0 0 800 280" preserveAspectRatio="none" tabindex="0" role="img" aria-label="Monthly portfolio percentiles. Use arrow keys to inspect a month.">
 ${[20, 80, 140, 200, 260].map((y) => '<path stroke="var(--line)" d="M0 ' + y + 'h800"/>').join("")}
 ${band(0, 4, 0.15) + band(1, 3, 0.27) + rule(capital, "var(--muted)") + (visible ? rule(target, "var(--us)") : "")}
 <polyline fill="none" stroke="var(--accent)" stroke-width="3" points="${points(2).join(" ")}"/>
 <path id="mcLine" stroke="var(--ink)"/><circle id="mcDot" fill="var(--accent)" r="5"/></svg>
 <div></div><div class="mcAxis"><small>Start</small><small>Month ${M / 2}</small><small>Year ${M / 12}</small></div></div>
 <output id="mcRead"></output><p><small>Illustrative scenarios only. 0% or 100% describes this sample only. A short or unusual test period can distort long-term results.</small></p>`;
    const svg = $("mcFan");
    let index = M;
    function inspect(i) {
      index = Math.min(M, Math.max(0, i));
      const r = rows[index];
      $("mcLine").setAttribute("d", "M" + X(index) + " 0v280");
      $("mcDot").setAttribute("cx", X(index));
      $("mcDot").setAttribute("cy", Y(r[2]));
      $("mcRead").textContent =
        "Month " +
        index +
        "  ·  Median " +
        money(r[2]) +
        "  ·  Middle 90% " +
        money(r[0]) +
        " – " +
        money(r[4]);
    }
    svg.onpointerdown = svg.onpointermove = (e) => {
      const box = svg.getBoundingClientRect();
      inspect(Math.round(((e.clientX - box.left) * M) / box.width));
    };
    svg.onkeydown = (e) => {
      if (["ArrowRight", "ArrowLeft"].includes(e.key)) {
        e.preventDefault();
        inspect(index + (e.key === "ArrowRight" ? 1 : -1));
      }
    };
    inspect(M);
  }
  years.onchange = run;
  goal.oninput = () => {
    remember();
    paint();
  };
  $("mcNew").onclick = () => {
    seed = (Math.random() * 4294967296) >>> 0 || 1;
    run();
  };
  run();
}

function initialShock(s) {
  return /tech/i.test(s)
    ? -30
    : /financ/i.test(s)
      ? -20
      : /energy/i.test(s)
        ? -15
        : /health/i.test(s)
          ? -5
          : -10;
}
