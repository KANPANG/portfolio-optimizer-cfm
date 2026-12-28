"""Start the actual hosted app locally and check the bundled example without a feed."""

import os, sys, subprocess, time, socket
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
import fitz

root = Path(__file__).resolve().parents[1]
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
proc = subprocess.Popen(
    [
        sys.executable,
        "-m",
        "uvicorn",
        "server:app",
        "--app-dir",
        "backend",
        "--port",
        str(port),
        "--log-level",
        "warning",
    ],
    cwd=root,
)
try:
    for i in range(150):
        try:
            with urlopen(url + "/health", timeout=1):
                break
        except OSError:
            time.sleep(0.1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)

        def visit():
            p = browser.new_page()
            p.set_default_timeout(9000)
            p.goto(url)
            p.evaluate("example('max_sharpe')")
            return p

        probe = browser.new_page()
        probe.set_default_timeout(9000)
        requests = []
        def serve_sample(route):
            requests.append(route.request.url)
            if len(requests) == 1:
                route.fulfill(status=503)
            else:
                route.continue_()

        probe.route("**/static/examples.json", serve_sample)
        probe.goto(url)
        assert not requests
        probe.get_by_text("Explore a $10,000 example").click()
        probe.wait_for_selector('#status:text("Could not load")')
        assert probe.is_enabled("#run")
        probe.click("#sample")
        probe.click('button:text("Compare all three examples")')
        probe.wait_for_selector('#report h3:text("Three strategies")')
        assert len(requests) == 2
        assert probe.evaluate(
            "async () => JSON.stringify(defaults) === "
            "JSON.stringify((await loadSamples()).max_sharpe.parameters)"
        )
        probe.close()
        print("PASS: lazy data, retry, comparison and shared cache")

        p = visit()
        p.click("#planOpen")
        p.fill("#planName", "Example")
        p.click("#planSave")
        p.wait_for_selector("#planList article")
        q = visit()
        q.click("#planOpen")
        q.wait_for_selector('#planList:text("No portfolios")')
        q.close()
        p.click("#planClose")
        assert p.locator("#views button").count() == 8
        p.click('.subviews button:text("Rebalancing comparison")')
        assert "simulated results only" in p.inner_text("#walk")
        assert not p.locator("#wfRun").count()
        p.click('#views button:text("Simulation")')
        p.select_option("#mcYears", "3")
        p.fill("#mcGoal", "16999")
        p.click("#mcNew")
        p.wait_for_selector("#mcFan")
        median = p.inner_text("#mcOut .stats b >> nth=0")
        p.click('#views button:text("Stress Test")')
        for el in p.locator(".stGrid input").all():
            el.fill("-20")
        with p.expect_download() as ev:
            p.click("#pdfTop")
        with fitz.open(ev.value.path(), filetype="pdf") as doc:
            assert (
                len(doc) == 8
                and median in doc[6].get_text()
                and "16,999" in doc[6].get_text()
                and "25.00%" in doc[7].get_text()
            )
        p.set_viewport_size(dict(width=390, height=820))
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(
            "PASS: storage isolation, simulation, stress test, 8-page PDF and mobile width"
        )
finally:
    proc.terminate()
    proc.wait()
