"""Tes scripts/check_monitor_health.py (Modul 10)."""
import importlib.util
import json
import secrets
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

import httpx

from loglab.config import Settings
from loglab.monitor_app import create_app
from loglab.testing import fixture

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_monitor_health.py"
READY = {"service": "loglab-monitor", "state": "ready", "contract_version": "1.1.0"}


def load_module():
    spec = importlib.util.spec_from_file_location("check_monitor_health", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class HealthMonitorScriptTests(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def run_main(self, *args):
        buf = StringIO()
        with redirect_stdout(buf):
            code = self.mod.main(list(args))
        return code, json.loads(buf.getvalue())

    def test_ready_exits_zero(self):
        with mock.patch.object(self.mod.httpx, "get", return_value=httpx.Response(200, json=READY)):
            code, report = self.run_main("--url", "https://monitor.test", "--ca", "/tidak/dipakai.crt")
        self.assertEqual(code, 0)
        self.assertEqual(report["component"], "loglab-monitor")
        self.assertIs(report["reachable"], True)
        self.assertEqual(report["http_status"], 200)
        self.assertEqual(report["state"], "ready")
        self.assertIsNone(report["events_total"])  # tanpa --db

    def test_unreachable_exits_one_with_valid_json(self):
        with mock.patch.object(self.mod.httpx, "get", side_effect=httpx.ConnectError("ditolak")):
            code, report = self.run_main("--url", "https://monitor.test", "--ca", "/tidak/dipakai.crt")
        self.assertEqual(code, 1)
        self.assertIs(report["reachable"], False)
        self.assertIsNone(report["http_status"])
        self.assertIsNone(report["state"])

    def test_http_error_status_exits_one(self):
        down = httpx.Response(503, json={"state": "down"})
        with mock.patch.object(self.mod.httpx, "get", return_value=down):
            code, report = self.run_main("--url", "https://monitor.test", "--ca", "/tidak/dipakai.crt")
        self.assertEqual(code, 1)
        self.assertIs(report["reachable"], True)
        self.assertEqual(report["http_status"], 503)

    def test_script_does_not_reference_sensitive_tables_and_is_read_only(self):
        source = SCRIPT.read_text(encoding="utf-8")
        for word in ("sessions", "operators"):
            self.assertNotIn(word, source)
        self.assertIn("mode=ro", source)


class HealthMonitorDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_reads_summary_without_exposing_operator_data(self):
        mod = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            token = secrets.token_hex(32)
            settings = Settings.for_test("monitor", Path(tmp), source_token=token)
            app = create_app(settings)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="https://test") as client:
                response = await client.post("/api/v1/events", json=fixture("login-success"),
                                             headers={"Authorization": "Bearer " + token})
            self.assertEqual(response.status_code, 200)
            buf = StringIO()
            ready = httpx.Response(200, json=READY)
            with mock.patch.object(mod.httpx, "get", return_value=ready), redirect_stdout(buf):
                code = mod.main(["--url", "https://monitor.test", "--ca", "/tidak/dipakai.crt",
                                 "--db", str(settings.db_path)])
        raw = buf.getvalue()
        report = json.loads(raw)
        self.assertEqual(code, 0)
        self.assertEqual(report["events_total"], 1)
        self.assertIsInstance(report["snapshots_by_quality"], dict)
        self.assertIsInstance(report["analysis_by_kind_state"], dict)
        self.assertIsInstance(report["source_status"], list)
        for word in ("operator", "session", "password"):
            self.assertNotIn(word, raw.lower())


if __name__ == "__main__":
    unittest.main()
