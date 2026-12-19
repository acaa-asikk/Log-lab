from pathlib import Path
from unittest import mock
import json
import secrets
import tempfile
import logging
import unittest

import httpx

from loglab.config import Settings
from loglab.db import connect
from loglab.events import build_event
from loglab.monitor_app import create_app
from loglab.testing import fixture

EVENTS = "/api/v1/events"
STATUS = "/api/v1/source-status"


def make_event(**changes):
    """Buat event valid dari fixture, dengan beberapa field diganti (digest dihitung ulang)."""
    base = {k: v for k, v in fixture("login-success").items()
            if k not in ("event_digest", "schema_version")}
    base.update(changes)
    return build_event(**base)


logging.getLogger("asyncio").setLevel(logging.ERROR)  # bungkam peringatan 'callback lambat' mode debug


class MonitorIngestTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.token = secrets.token_hex(32)
        self.settings = Settings.for_test("monitor", Path(tmp.name), source_token=self.token)
        app = create_app(self.settings)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://test")
        self.addAsyncCleanup(self.client.aclose)
        self.auth = {"Authorization": "Bearer " + self.token}

    def query(self, sql, args=()):
        with connect(self.settings.db_path) as db:
            return [dict(row) for row in db.execute(sql, args)]

    def count(self, table):
        return self.query("SELECT COUNT(*) AS n FROM " + table)[0]["n"]

    async def post(self, path, payload, headers=None):
        return await self.client.post(path, json=payload, headers=self.auth if headers is None else headers)

    # ---- R3-01: event valid tersimpan dan receipt cocok ----
    async def test_r3_01_valid_event_is_stored_and_receipt_matches(self):
        event = fixture("login-success")
        response = await self.post(EVENTS, event)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), fixture("stored-receipt"))
        rows = self.query("SELECT * FROM monitor_events")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event_id"], event["event_id"])
        self.assertEqual(rows[0]["event_digest"], event["event_digest"])
        self.assertEqual(json.loads(rows[0]["payload_json"]), event)
        self.assertTrue(rows[0]["received_at"].endswith("Z"))  # diisi Monitor, bukan Source

    # ---- R3-02: event identik dikirim ulang = satu record, receipt duplicate ----
    async def test_r3_02_identical_event_is_duplicate_not_second_record(self):
        event = fixture("login-success")
        first = await self.post(EVENTS, event)
        second = await self.post(EVENTS, event)
        self.assertEqual(first.json()["status"], "stored")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["status"], "duplicate")
        self.assertEqual(second.json()["event_digest"], event["event_digest"])
        self.assertEqual(self.count("monitor_events"), 1)

    # ---- R3-03: ID/sequence konflik ditolak, data awal tidak berubah ----
    async def test_r3_03_conflicts_are_rejected_and_original_is_kept(self):
        original = fixture("login-success")
        await self.post(EVENTS, original)
        same_id_other_content = make_event(sequence=3)  # event_id sama, isi beda
        response = await self.post(EVENTS, same_id_other_content)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"error": "event_conflict"})
        same_sequence_other_id = make_event(event_id="55555555-5555-4555-8555-555555555555")
        response = await self.post(EVENTS, same_sequence_other_id)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"error": "sequence_conflict"})
        rows = self.query("SELECT * FROM monitor_events")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event_digest"], original["event_digest"])
        self.assertEqual(rows[0]["sequence"], original["sequence"])

    # ---- R3-04: input salah ditolak pada kategori yang benar, tanpa membocorkan secret ----
    async def test_r3_04_bad_requests_are_rejected_safely(self):
        event = fixture("login-success")
        bad_digest = dict(event, event_digest="0" * 64)
        extra_field = dict(event, password="rahasia")
        cases = [
            ("wrong token", dict(json=event, headers={"Authorization": "Bearer salah"}), 401, "unauthorized"),
            ("no token", dict(json=event, headers={}), 401, "unauthorized"),
            ("bad digest", dict(json=bad_digest, headers=self.auth), 422, "invalid_event"),
            ("extra field", dict(json=extra_field, headers=self.auth), 422, "invalid_event"),
            ("not an object", dict(json=[1, 2], headers=self.auth), 422, "invalid_event"),
            ("broken json", dict(content=b"{bukan json", headers=self.auth), 400, "invalid_json"),
            ("too large", dict(content=b"x" * 9000, headers=self.auth), 413, "request_too_large"),
            ("unknown source", dict(json=make_event(source_id="lab-lain"), headers=self.auth), 401, "unknown_source"),
        ]
        for name, kwargs, code, error in cases:
            with self.subTest(name):
                response = await self.client.post(EVENTS, **kwargs)
                self.assertEqual(response.status_code, code)
                self.assertEqual(response.json(), {"error": error})
        self.assertEqual(self.count("monitor_events"), 0)
        rejections = self.query("SELECT * FROM ingest_rejections")
        self.assertEqual(len(rejections), len(cases))
        self.assertNotIn(self.token, json.dumps(rejections))
        self.assertNotIn("rahasia", json.dumps(rejections))

    # ---- R3-05: status sumber tidak menambah event login ----
    async def test_r3_05_source_status_is_validated_and_is_not_an_event(self):
        status = fixture("source-status")
        response = await self.post(STATUS, status)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "accepted")
        self.assertEqual(body["source_id"], status["source_id"])
        self.assertIn("received_at", body)
        self.assertIsInstance(body["clock_offset_ms"], int)
        self.assertEqual(self.count("source_status"), 1)
        self.assertEqual(self.count("monitor_events"), 0)
        await self.post(STATUS, dict(status, committed_sequence=5))  # kirim lagi: diperbarui, bukan dobel
        self.assertEqual(self.count("source_status"), 1)
        self.assertEqual(self.query("SELECT committed_sequence FROM source_status")[0]["committed_sequence"], 5)
        invalid = await self.post(STATUS, dict(status, acknowledged_sequence=100))
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(invalid.json(), {"error": "invalid_source_status"})
        self.assertEqual((await self.post(STATUS, status, headers={})).status_code, 401)
        self.assertEqual(self.count("monitor_events"), 0)

    # ---- startup dasar: /health publik dan entrypoint kontrak ----
    async def test_health_is_public_minimal_and_matches_contract(self):
        response = await self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"service": "loglab-monitor", "state": "ready",
                                           "contract_version": self.settings.contract_version})

    async def test_data_routes_do_not_accept_the_ingest_token_as_operator_session(self):
        response = await self.client.get("/events", headers=self.auth, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/login")


class EntrypointTests(unittest.IsolatedAsyncioTestCase):
    def test_import_has_no_side_effects_and_entrypoint_name_matches_contract(self):
        import importlib
        module = importlib.import_module("loglab.monitor_main")
        self.assertTrue(callable(module.app))
        self.assertIsNone(module.app._app)  # belum ada aplikasi/DB sebelum dipanggil

    async def test_build_app_reports_missing_model_without_stopping_ingest(self):
        import loglab.monitor_main as main
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings.for_test("monitor", Path(tmp))  # model.json tidak ada di folder uji
            with mock.patch.object(main.Settings, "from_env", return_value=settings):
                app = main.build_app()
            client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://test")
            self.addAsyncCleanup(client.aclose)
            self.assertEqual((await client.get("/health")).json()["state"], "ready")
            response = await client.post(EVENTS, json=fixture("login-success"),
                                         headers={"Authorization": "Bearer " + settings.source_token})
            self.assertEqual(response.json()["status"], "stored")  # ingest tetap jalan tanpa model


class MonitorLoggingTests(unittest.TestCase):
    """M10: log INFO milik loglab harus sampai ke handler (journald) setelah configure_logging."""

    def test_configure_logging_enables_info_handler_once(self):
        import io
        import loglab.monitor_main as main
        logger = logging.getLogger("loglab")
        old_level, old_handlers = logger.level, list(logger.handlers)

        def restore():
            logger.setLevel(old_level)
            logger.handlers[:] = old_handlers
        self.addCleanup(restore)

        main.configure_logging()
        main.configure_logging()  # idempoten: tidak menumpuk handler
        ours = [h for h in logger.handlers if getattr(h, "_loglab_monitor", False)]
        self.assertEqual(len(ours), 1)
        self.assertEqual(logger.getEffectiveLevel(), logging.INFO)
        handler = ours[0]
        original = handler.stream
        stream = io.StringIO()
        handler.setStream(stream)
        try:
            logging.getLogger("loglab.monitor").info("analysis_cycle duration_ms=1.00 sealed=1 rules=0 ml=0")
        finally:
            handler.setStream(original)
        self.assertIn("analysis_cycle", stream.getvalue())


class AnalysisCycleLogTests(unittest.IsolatedAsyncioTestCase):
    """M10: log terstruktur analysis_cycle hanya ada saat siklus analisis punya pekerjaan."""

    async def _run_loop(self, cycle_result):
        import asyncio
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings.for_test("monitor", Path(tmp))
            app = create_app(settings, start_analysis=True)
            with mock.patch("loglab.monitor_app.run_cycle", return_value=cycle_result) as run, \
                    mock.patch("loglab.monitor_app.ANALYSIS_INTERVAL_SECONDS", 0.01):
                async with app.router.lifespan_context(app):
                    await asyncio.sleep(0.2)
        return run

    async def test_analysis_cycle_is_logged_when_there_is_work(self):
        with self.assertLogs("loglab.monitor", level="INFO") as cm:
            run = await self._run_loop({"sealed": 2, "rules": 1, "ml": 1})
        self.assertGreaterEqual(run.call_count, 1)
        line = next(m for m in cm.output if "analysis_cycle" in m)
        self.assertIn("duration_ms=", line)
        self.assertIn("sealed=2 rules=1 ml=1", line)

    async def test_analysis_cycle_is_silent_when_idle(self):
        with self.assertNoLogs("loglab.monitor", level="INFO"):
            run = await self._run_loop({"sealed": 0, "rules": 0, "ml": 0})
        self.assertGreaterEqual(run.call_count, 1)


    async def test_analysis_failure_is_logged_and_loop_survives(self):
        import asyncio
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings.for_test("monitor", Path(tmp))
            app = create_app(settings, start_analysis=True)
            with mock.patch("loglab.monitor_app.run_cycle", side_effect=RuntimeError("boom")) as run, \
                    mock.patch("loglab.monitor_app.ANALYSIS_INTERVAL_SECONDS", 0.01), \
                    self.assertLogs("loglab.monitor", level="WARNING") as cm:
                async with app.router.lifespan_context(app):
                    await asyncio.sleep(0.2)
        self.assertGreaterEqual(run.call_count, 2)
        self.assertTrue(any("siklus analisis gagal: RuntimeError" in m for m in cm.output))
        self.assertNotIn("boom", "".join(cm.output))


if __name__ == "__main__":
    unittest.main()
