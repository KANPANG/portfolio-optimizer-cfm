const strategyOrder = ["min_volatility", "max_sharpe", "max_return"];
const quiz = [
  [
    "When might you need this money?",
    "Imagine the money in this exercise were yours.",
    ["Within two years", "In two to five years", "In more than five years"],
  ],
  [
    "How much of a loss could you absorb?",
    "Suppose $10,000 fell to $8,000. What would happen to your plans?",
    [
      "I would miss an essential payment.",
      "I would need to delay a goal.",
      "My plans could stay on track.",
    ],
  ],
  [
    "Which trade-off would you explore?",
    "All three simulations can lose money.",
    [
      "Smaller swings, even with less growth",
      "A balance of growth and fluctuations",
      "More growth potential, even with larger losses",
    ],
  ],
];
let answers = [],
  quizStep = -1,
  comparison = null;
function quizPage(n) {
  quizStep = n;
  $("step").textContent =
    "RISK PREFERENCES  /  " + (n === 3 ? "SUMMARY" : n + 1 + " OF 3");
  $("progress").style.width = (n === 3 ? 100 : (n * 100) / 3) + "%";
  $("prev").textContent = n ? "← Back" : "← Strategies";
  $("next").disabled = n < 3 && answers[n] == null;
  $("next").textContent =
    n === 3 ? "Use in simulation →" : n === 2 ? "See summary →" : "Continue →";
  const stage = $("stage");
  if (n < 3) {
    const [title, desc, options] = quiz[n];
    stage.innerHTML =
      '<h3 id="question" tabindex="-1">' +
      title +
      "</h3><p>" +
      desc +
      "</p>" +
      options
        .map(
          (t, i) =>
            '<button class="choice" aria-pressed="' +
            (answers[n] === i) +
            '" onclick="answerQuiz(' +
            i +
            ')"><b>' +
            t +
            "</b></button>",
        )
        .join("") +
      '<p class="fine">For practice only. Your answers stay on this page.</p>';
  } else {
    const i = answers.includes(0) ? 0 : answers.every((x) => x === 2) ? 2 : 1;
    const why =
      answers[0] === 0
        ? "You may need the money soon."
        : answers[1] === 0
          ? "A loss could affect essential spending."
          : answers[2] === 0
            ? "You prefer smaller swings."
            : i === 2
              ? "You chose a longer horizon, room for losses and a growth focus."
              : "Your answers include a middle-ground preference.";
    stage.innerHTML =
      '<h3 id="question" tabindex="-1">Explore ' +
      labels[strategyOrder[i]] +
      "</h3><p>" +
      why +
      " " +
      goals[strategyOrder[i]][1] +
      '</p><p class="fine">This exercise uses the lower-volatility example if any answer favours caution, and the growth example only if all three answers favour it. Other combinations show maximum Sharpe. This is not a suitability assessment. Even the lowest-volatility stock mix can fall sharply.</p><button class="plain" onclick="showStep(0)">Choose a different strategy</button>';
    $("next").dataset.goal = strategyOrder[i];
  }
  $("wizard").scrollTop = 0;
  if ($("wizard").open) $("question").focus({ preventScroll: true });
}
function answerQuiz(i) {
  answers[quizStep] = i;
  $("stage")
    .querySelectorAll(".choice")
    .forEach((b, j) => b.setAttribute("aria-pressed", i === j));
  $("next").disabled = false;
}
function quizBack() {
  if (quizStep > 0) quizPage(quizStep - 1);
  else if (quizStep === 0) showStep(0);
  else if (stepNow) showStep(stepNow - 1);
  else $("wizard").close();
}
function quizNext() {
  if (quizStep < 0) return forward();
  if (quizStep < 3) return quizPage(quizStep + 1);
  goal = $("next").dataset.goal;
  showStep(1);
}
function resetCompare() {
  comparison = null;
  $("compare").textContent = local
    ? "Compare all strategies →"
    : "Compare $10,000 examples →";
}
function compareDetails(i) {
  const { runs, demo } = comparison;
  form.elements.strategy.value = strategyOrder[i];
  describe();
  render(runs[i], demo ? "SIMULATED PRICES / EXAMPLE" : "HISTORICAL TEST");
  $("report").insertAdjacentHTML(
    "afterbegin",
    '<button class="plain" onclick="showComparison()">← Back to comparison</button>',
  );
  $("report").scrollIntoView({ block: "start" });
}
function showComparison() {
  const { runs, demo } = comparison,
    bs = runs.map((r) => r.backtest),
    names = strategyOrder.map((k) => labels[k]);
  const series = bs.map(
    (b) => new Map(b.portfolio_values.map((x) => [x.date, x.value])),
  );
  const rows = [...series[0].keys()]
    .filter((d) => series.every((s) => s.has(d)))
    .map((date) =>
      Object.fromEntries([
        ["date", date],
        ...names.map((k, i) => [k, series[i].get(date)]),
      ]),
    );
  const report = $("report");
  report.classList.add("done");
  const metrics = [
    ["Final value", "final_value", money],
    ["Total return", "total_return", pct],
    ["Annual volatility", "annual_volatility", pct],
    ["Max drawdown", "max_drawdown", pct],
    ["Sharpe ratio", "sharpe_ratio", num],
    ["Trading fees", "transaction_cost", money],
    ["Initial holdings", "holdings", (num) => num],
  ];
  const windowDates = bs.map(
    (b) => b.portfolio_values[0].date + " – " + b.portfolio_values.at(-1).date,
  );
  const aligned = new Set(windowDates).size === 1;
  report.innerHTML =
    '<small class="tag">' +
    (demo ? "SIMULATED PRICES / EXAMPLE" : "HISTORICAL TEST") +
    " · CAD</small><h3>Three strategies, side by side</h3><p>" +
    money(bs[0].initial_investment) +
    " each · " +
    runs[0].parameters.tickers.length +
    " candidate stocks · " + esc(scheduleName(runs[0].parameters)) + " · " +
    (aligned
      ? esc(windowDates[0])
      : "Trading dates differ. Check each period below.") +
    '</p><div id="figure"></div><div id="compareTable">' +
    table(
      ["Measure", ...names],
      [
        ...(!aligned ? [["Actual dates", ...windowDates]] : []),
        ...metrics.map(([label, k, fmt]) => [
          label,
          ...bs.map((b) => fmt(b[k])),
        ]),
      ],
    ) +
    "</div>" +
    compareNotes(runs, names, aligned) +
    '<p class="hint">All three use the same settings and fee per order. Each can select different stocks. The chart shows shared trading days. The table uses each full test period. Past results do not predict future returns.</p><h3>Inspect a strategy</h3><div id="inspectRuns">' +
    names
      .map(
        (name, i) =>
          '<button onclick="compareDetails(' + i + ')">' + name + " ↗</button>",
      )
      .join("") +
    "</div>";
  if (aligned) pairDrivers(bs, names);
  reportButton(
    runs,
    demo,
    Math.max(0, strategyOrder.indexOf(form.elements.strategy.value)),
  );
  if (rows.length > 1) {
    chart(rows, names, false);
    $("plot").setAttribute(
      "aria-label",
      "Portfolio values for three strategies in CAD",
    );
  } else
    $("figure").textContent = "Too few shared trading dates to draw the chart.";
  report.scrollIntoView({ block: "start" });
}
async function compareAll(forceDemo = false) {
  if ($("run").disabled) return;
  if (comparison && !forceDemo) return showComparison();
  const demo = forceDemo || !local;
  if (!demo && !form.reportValidity()) return;
  const report = $("report");
  const controls = [
    ...form.querySelectorAll("button,input,textarea,select"),
  ].filter((x) => !x.disabled);
  try {
    const body = demo
      ? null
      : payload(Object.fromEntries(new FormData(form)), false);
    invalidate();
    report.dataset.screen = "yes";
    controls.forEach((x) => (x.disabled = true));
    const runs = [];
    const samples = demo ? await loadSamples() : null;
    for (const strategy of strategyOrder) {
      if (demo) {
        runs.push(samples[strategy]);
        continue;
      }
      report.innerHTML =
        '<small class="tag">COMPARISON / ' +
        (runs.length + 1) +
        " OF 3</small><h3>" +
        labels[strategy] +
        '</h3><div class="pending"></div><p>Testing the same ' +
        body.tickers.length +
        " candidates with each strategy.</p>";
      if (!runs.length) reveal();
      const res = await fetch(api + "/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...body, strategy }),
      });
      const data = await res.json();
      if (!res.ok)
        throw Error(
          Array.isArray(data.detail)
            ? data.detail.map((x) => x.msg).join(" · ")
            : data.detail || "Analysis failed",
        );
      if (
        data.parameters?.strategy !== strategy ||
        !data.backtest?.portfolio_values?.length
      )
        throw Error("Incomplete response for " + labels[strategy]);
      runs.push(data);
    }
    comparison = { runs, demo };
    showComparison();
    info(
      demo
        ? "Preset comparison · Simulated prices only."
        : "All three tests complete.",
    );
  } catch (e) {
    comparison = null;
    report.innerHTML =
      "<h3>Comparison unavailable</h3><p>" +
      esc(e.message) +
      "</p><p>Check your settings and connection, then try again.</p>";
    info("No partial comparison shown.", true);
    reveal();
  } finally {
    controls.forEach((x) => (x.disabled = false));
  }
}
resetCompare();
