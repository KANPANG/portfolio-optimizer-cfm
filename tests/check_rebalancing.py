"""Exercise the historical UI with repeatable provider prices."""

import sys, os, types, threading, time, json, socket
from pathlib import Path
import fitz
import uvicorn
from playwright.sync_api import sync_playwright
from check_api import Ticker

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
sys.modules["yfinance"] = types.SimpleNamespace(Ticker=Ticker)
from server import app

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
server = uvicorn.Server(
    uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
)
threading.Thread(target=server.run, daemon=True).start()
for _ in range(100):
    if server.started:
        break
    time.sleep(0.05)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
    p = browser.new_page(reduced_motion="reduce")
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(15000)
    p.goto(f"http://127.0.0.1:{port}")
    p.evaluate("example('max_return')")
    p.wait_for_selector("#views")
    p.select_option('[name="frequency"]', "Monthly")
    p.click("#run")
    p.wait_for_selector("#views")
    assert "Monthly" in p.inner_text("#report h3")

    def view(name):
        p.locator("#views").get_by_text(name, exact=True).click()

    def sub(name):
        p.locator(".subviews").get_by_text(name, exact=True).click()

    sub("Benchmark comparison")
    assert "VFV" in p.inner_text("#panel")
    sub("Rebalancing comparison")
    with p.expect_download() as dl:
        p.click("#wfExport")
    data = json.load(open(dl.value.path()))
    assert len(data["runs"]) == 5
    assert data["runs"]["Monthly"]["values"][-1] == p.evaluate(
        "result.backtest.final_value"
    )
    view("Holdings")
    p.wait_for_selector("#posRows")
    sub("Historical holdings")
    p.select_option("#asOf", "2")
    sub("Trade history")
    assert p.locator("#wfEvents details").count() == 12
    sub("Turnover")
    view("Risk")
    view("Simulation")
    p.wait_for_selector("#mcFan")
    view("Insights")
    assert "Incomplete" not in p.inner_text("#panel")
    view("Stress Test")
    p.wait_for_selector(".stGrid input")
    with p.expect_download() as dl:
        p.click("#pdfTop")
    with fitz.open(dl.value.path(), filetype="pdf") as doc:
        assert len(doc) == 8 and "Monthly" in doc[0].get_text()
    p.set_viewport_size(dict(width=390, height=820))
    view("Performance")
    sub("Rebalancing comparison")
    p.wait_for_selector("#wfExport")
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    p.select_option('[name="frequency"]', "Semiannual")
    p.click("#run")
    p.wait_for_selector("#views")
    assert p.evaluate("result.backtest.events.length") == 2
    p.select_option('[name="frequency"]', "Smart")
    p.fill('[name="drift_threshold"]',"4")
    p.click("#run")
    p.wait_for_selector("#views")
    assert p.evaluate("result.parameters.drift_threshold===0.04")
    view("Holdings")
    sub("Trade history")
    assert "11 monthly reviews" in p.inner_text("#panel")
    with p.expect_download() as dl:
        p.click("#pdfTop")
    with fitz.open(dl.value.path(), filetype="pdf") as doc:
        assert "Smart monthly review" in doc[5].get_text()
    assert not errors, errors
    browser.close()
    print("PASS integrated rebalancing")
