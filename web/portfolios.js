// Local launches retain the original SQLite profiles. Hosted visitors own their browser data.
async function planRequest(body) {
  const send = (url, body) =>
    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  const mode = await fetch("/health", { cache: "no-store" }).then((r) =>
    r.json(),
  );
  if (mode.storage === "sqlite") return send("/api/saved", body);
  const key = "portfolio-lab.v1.";
  const list = () =>
    Object.keys(localStorage)
      .filter((k) => k.startsWith(key))
      .map((k) => JSON.parse(localStorage.getItem(k)))
      .sort((a, b) => b.updated.localeCompare(a.updated));
  if (body.action === "save") {
    const res = await send("/validate-plan", body);
    if (!res.ok) return res;
    const data = await res.json();
    if (list().some((x) => x.name === data.name))
      return Response.json(
        { error: "That name is already in use." },
        { status: 409 },
      );
    const id = Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-");
    localStorage.setItem(
      key + id,
      JSON.stringify({ ...data, id, updated: new Date().toISOString() }),
    );
  }
  if (body.action === "delete") localStorage.removeItem(key + body.id);
  return Response.json(list());
}
(() => {
  const dialog = $("plans"),
    name = $("planName"),
    file = $("planFile"),
    status = $("planStatus"),
    list = $("planList");
  let busy = false;
  const snap = () => payload(Object.fromEntries(new FormData(form)), false);
  function load(item) {
    if ($("run").disabled) return;
    if (
      !confirm(
        "Load “" +
          item.name +
          "”? This replaces the current settings and clears the displayed results.",
      )
    )
      return;
    const q = {...smartDefaults, frequency:"Hold", ...item.parameters};
    for (const [key, value] of Object.entries(q)) {
      const percentage = smartPercent.includes(key) || fields.some(([k, t]) => k === key && t.includes("%"));
      form.elements.namedItem(key).value =
        key === "tickers"
          ? value.join(", ")
          : percentage
            ? Number((value * 100).toFixed(10))
            : value;
    }
    invalidate();
    describe();
    showRules();
    stockSummary();
    dialog.close();
    $("report").innerHTML =
      "<small>LOADED PORTFOLIO</small><h3>" +
      esc(item.name) +
      "</h3><p>" +
      esc(labels[q.strategy]) + " · " + esc(scheduleName(q)) +
      " · " +
      money(q.investment) +
      " CAD · " +
      q.tickers.length +
      ' stocks</p><p>Review your settings or run a new backtest.</p><button class="plain" id="runPlan">Run analysis →</button>';
    $("report").dataset.screen = "yes";
    $("runPlan").onclick = () => $("run").click();
    info("Portfolio loaded.");
    reveal();
  }
  function download(item) {
    const data = {
      format: "portfolio-lab-v1",
      currency: "CAD",
      name: item.name,
      parameters: item.parameters,
    };
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    a.download =
      "Portfolio-" + item.name.replace(/[^a-z0-9_-]+/gi, "-") + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }
  function display(items) {
    list.replaceChildren();
    if (!items.length) list.textContent = "No portfolios saved yet.";
    for (const item of items) {
      const el = document.createElement("article"),
        q = item.parameters;
      el.innerHTML =
        "<b>" +
        esc(item.name) +
        "</b><small>" +
        esc(labels[q.strategy]) + " · " + esc(scheduleName(q)) +
        " · " +
        money(q.investment) +
        " CAD · " +
        q.tickers.length +
        " stocks · " +
        esc(new Date(item.updated).toLocaleDateString("en-CA")) +
        '</small><div><button class="strong">Load</button><button>Export JSON</button><button>Delete</button></div>';
      const [open, backup, del] = el.querySelectorAll("button");
      open.onclick = () => load(item);
      backup.onclick = () => download(item);
      del.onclick = () => {
        if (confirm("Delete “" + item.name + "” from this computer?"))
          requestPlans({ action: "delete", id: item.id });
      };
      list.append(el);
    }
  }
  async function requestPlans(body) {
    if (busy) return;
    busy = true;
    status.textContent = "Working…";
    dialog
      .querySelectorAll("button:not(#planClose)")
      .forEach((b) => (b.disabled = true));
    try {
      const res = await planRequest(body);
      const items = await res.json();
      if (!res.ok) {
        status.textContent = items.error || "Could not update portfolios.";
        return;
      }
      display(items);
      status.textContent =
        body.action === "save"
          ? "Saved on this computer."
          : body.action === "delete"
            ? "Portfolio deleted."
            : "";
      if (body.action === "save") name.value = "";
    } catch {
      status.textContent =
        "Storage unavailable. Check your browser storage and server connection.";
    } finally {
      busy = false;
      dialog.querySelectorAll("button").forEach((b) => (b.disabled = false));
    }
  }
  $("planOpen").onclick = () => {
    if ($("run").disabled) {
      alert("Wait for the current analysis to finish.");
      return;
    }
    dialog.showModal();
    name.focus();
    requestPlans({ action: "list" });
  };
  $("planClose").onclick = () => dialog.close();
  $("planSave").onclick = () => {
    if (!name.value.trim()) {
      status.textContent = "Enter a portfolio name.";
      name.focus();
      return;
    }
    if (!form.checkValidity()) {
      status.textContent = "Check the highlighted settings before saving.";
      return;
    }
    try {
      requestPlans({
        action: "save",
        name: name.value.trim(),
        parameters: snap(),
      });
    } catch (e) {
      status.textContent = e.message;
    }
  };
  name.onkeydown = (e) => {
    if (e.key === "Enter") $("planSave").click();
  };
  $("planImport").onclick = () => file.click();
  file.onchange = async () => {
    const f = file.files[0];
    file.value = "";
    if (!f) return;
    try {
      if (f.size > 5000000) throw Error();
      const data = JSON.parse(await f.text());
      if (
        !data.parameters ||
        data.currency !== "CAD" ||
        (data.format && data.format !== "portfolio-lab-v1")
      )
        throw Error();
      const imported = prompt(
        "Save imported settings as",
        String(data.name || f.name.replace(/\.json$/i, "")).slice(0, 60),
      );
      if (imported !== null)
        await requestPlans({
          action: "save",
          name: imported,
          parameters: data.parameters,
        });
    } catch {
      status.textContent =
        "Choose a Portfolio Lab CAD settings or analysis JSON file up to 5 MB.";
    }
  };
})();
