from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import httpx

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "check_source_health.py"
spec = importlib.util.spec_from_file_location("check_source_health", SCRIPT_PATH)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class TestCheckSourceHealth(unittest.TestCase):
    def test_ready_with_db_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "source.sqlite3"
            with sqlite3.connect(db_path) as conn:
                conn.execute("CREATE TABLE outbox (state TEXT)")
                conn.executemany(
                    "INSERT INTO outbox (state) VALUES (?)",
                    [("acked",), ("acked",), ("pending",)],
                )
                conn.execute("CREATE TABLE counters (key TEXT, value INTEGER)")
                conn.executemany(
                    "INSERT INTO counters (key, value) VALUES (?, ?)",
                    [("offered", 3), ("accepted_local", 3)],
                )

            fake_resp = mock.Mock()
            fake_resp.status_code = 200
            fake_resp.json.return_value = {"state": "ready"}
            with mock.patch.object(mod.httpx, "get", return_value=fake_resp):
                payload, code = mod.check_source_health("https://127.0.0.1:8443", "/etc/loglab/ca.crt", db_path)

            self.assertEqual(code, 0)
            self.assertTrue(payload["reachable"])
            self.assertEqual(payload["http_status"], 200)
            self.assertEqual(payload["state"], "ready")
            self.assertEqual(payload["outbox"], {"pending": 1, "acked": 2, "held": 0})
            self.assertEqual(payload["counters"], {"offered": 3, "accepted_local": 3})

    def test_connection_error_returns_one(self) -> None:
        with mock.patch.object(mod.httpx, "get", side_effect=httpx.ConnectError("refused")):
            payload, code = mod.check_source_health("https://127.0.0.1:8443", "/etc/loglab/ca.crt")

        self.assertEqual(code, 1)
        self.assertFalse(payload["reachable"])
        self.assertIsNone(payload["http_status"])
        self.assertIsNone(payload["state"])


if __name__ == "__main__":
    unittest.main()
