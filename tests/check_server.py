"""Offline regression tests for desktop and hosted modes."""

import sys, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from server import app, create_app
from main import Analysis
from check_api import Ticker


class Modes(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.plan = dict(
            action="save", name="Test", parameters=Analysis().model_dump(mode="json")
        )

    def test_hosted(self):
        self.assertEqual(self.client.get("/health").json()["storage"], "browser")
        self.assertEqual(
            self.client.post("/api/saved", json=self.plan).status_code, 404
        )
        self.assertEqual(
            self.client.post("/validate-plan", json=self.plan).status_code, 200
        )
        self.plan["parameters"]["tickers"][0] = "<invalid>"
        self.assertEqual(
            self.client.post("/validate-plan", json=self.plan).status_code, 400
        )

    def test_desktop(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(Path, "home", return_value=Path(tmp)),
        ):
            c = TestClient(create_app(True), base_url="http://127.0.0.1:5123")
            self.assertEqual(c.post("/api/saved", json=self.plan).status_code, 403)

            def send(data):
                return c.post(
                    "/api/saved", json=data, headers={"Origin": "http://127.0.0.1:5123"}
                )

            key = send(self.plan).json()[0]["id"]
            self.assertEqual(send(self.plan).status_code, 400)
            self.assertEqual(send(dict(action="list")).json()[0]["name"], "Test")
            self.assertEqual(send(dict(action="delete", id=key)).json(), [])

    def test_web(self):
        import re

        html = self.client.get("/").text
        self.assertIn("Portfolio Lab", html)
        for path in re.findall('(?:src|href)="(/static/[^"]+)"', html):
            self.assertEqual(self.client.get(path).status_code, 200)

    @patch("history_cache.yf.Ticker", Ticker)
    def test_replay(self):
        for window in ["2008", "2020", "2022"]:
            data = self.client.post(
                "/api/stress",
                json=dict(window=window, symbols=["EMPTY", "MSFT", "RY.TO"]),
            ).json()
            self.assertEqual(set(data["returns"]), {"MSFT", "RY.TO"})

    def test_bad_replay(self):
        self.assertEqual(
            self.client.post(
                "/api/stress", json=dict(window="1987", symbols=["MSFT"])
            ).status_code,
            400,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
