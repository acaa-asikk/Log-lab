"""Tes simulator peer HTTPS (Erna & Arhasya independen) dan bundle dev-remote."""
from __future__ import annotations

import asyncio
import json
import secrets
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from loglab.analysis import run_cycle
from loglab.config import Settings
from loglab.contract import ROOT, load_contract, parse_env, validate_pair
from loglab.db import connect
from loglab.model import load_model
from loglab.monitor_app import create_app as create_monitor
from loglab.peer_sim import create_monitor_peer_app, run_source_replay
from loglab.sender import Sender
from loglab.source_service import SourceService


class MonitorPeerSimulatorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.token = secrets.token_hex(32)
        self.app = create_monitor_peer_app(
            source_token=self.token,
            db_path=self.dir / "peer.sqlite3",
        )
        self.auth = {"Authorization": f"Bearer {self.token}"}

    def _req(self, method: str, path: str, **kwargs):
        async def go():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="https://peer") as client:
                return await client.request(method, path, **kwargs)
        return asyncio.run(go())

    def test_sender_delivers_and_recovers_from_injected_503_outage(self):
        settings = Settings.for_test("source", self.dir, source_token=self.token)
        svc = SourceService(settings)
        ok, evt1 = svc.login("demo-user-01", "wrong-pass", "10.0.0.1")
        self.assertFalse(ok)
        self.assertIsNotNone(evt1)

        def post(path: str, payload: dict, token: str):
            r = self._req("POST", path, json=payload, headers={"Authorization": f"Bearer {token}"})
            return r.status_code, r.json()

        # Simulasi Monitor mati 1 request -> event tetap pending di outbox
        fault_resp = self._req("POST", "/_sim/fault", json={"mode": "down_503", "remaining": 1}, headers=self.auth)
        self.assertEqual(fault_resp.status_code, 200)
        sender = Sender(settings, post=post, clock=lambda: 1_700_000_000.0, rng=lambda: 0.0)
        res1 = sender.run_once()
        self.assertEqual(res1["retried"], 1)

        # Setelah 5 detik melewati backoff, Monitor peer sudah kembali normal -> ACK
        sender._clock = lambda: 1_700_000_005.0
        res2 = sender.run_once()
        self.assertEqual(res2["acked"], 1)

        summary = self._req("GET", "/_sim/summary").json()
        self.assertEqual(summary["events_total"], 1)
        self.assertEqual(summary["stored_count"], 1)

    def test_bad_receipt_fault_prevents_ack(self):
        settings = Settings.for_test("source", self.dir, source_token=self.token)
        svc = SourceService(settings)
        svc.login("demo-user-01", "wrong-pass", "10.0.0.2")
        self._req("POST", "/_sim/fault", json={"mode": "bad_receipt", "remaining": 1}, headers=self.auth)

        def post(path: str, payload: dict, token: str):
            r = self._req("POST", path, json=payload, headers={"Authorization": f"Bearer {token}"})
            return r.status_code, r.json()

        sender = Sender(settings, post=post, clock=lambda: 1_700_000_000.0, rng=lambda: 0.0)
        res = sender.run_once()
        self.assertEqual(res["retried"], 1)
        with connect(settings.db_path) as db:
            row = db.execute("SELECT state, last_error FROM outbox").fetchone()
        self.assertEqual(row["state"], "pending")
        self.assertEqual(row["last_error"], "receipt_mismatch")


class SourceScenarioReplayToRealMonitorTests(unittest.TestCase):
    def test_replay_scenarios_produce_expected_rules_and_ml_results(self):
        model_file = ROOT / "models" / "baseline-v1" / "model.json"
        pkg = load_model(model_file)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            token = secrets.token_hex(32)
            mon_settings = Settings.for_test("monitor", base, source_token=token)
            mon_app = create_monitor(mon_settings, model=pkg, start_analysis=False)

            transport = httpx.ASGITransport(app=mon_app)
            # httpx.Client sinkron ke ASGITransport tidak didukung langsung; jalankan via bridge sinkron
            class SyncAsgiAdapter(httpx.BaseTransport):
                def handle_request(self, request: httpx.Request) -> httpx.Response:
                    async def call():
                        async with httpx.AsyncClient(transport=transport, base_url="https://monitor.test") as ac:
                            resp = await ac.request(
                                request.method,
                                str(request.url),
                                headers=request.headers,
                                content=request.read(),
                            )
                            return httpx.Response(
                                status_code=resp.status_code,
                                headers=resp.headers,
                                content=resp.content,
                            )
                    return asyncio.run(call())

            now = datetime.now(timezone.utc)
            with httpx.Client(transport=SyncAsgiAdapter(), base_url="https://monitor.test") as client:
                summary = run_source_replay(
                    client=client,
                    token=token,
                    pseudonym_key=secrets.token_bytes(32),
                    state_file=base / "stream.json",
                    now=now,
                )
            self.assertEqual(len(summary["scenarios"]), 8)

            # Jalankan 1 siklus analisis pada Monitor: SC-01..SC-07 (7 window tertutup) READY + SC-08 tetap OPEN
            cycle = run_cycle(mon_settings.db_path, now + timedelta(seconds=1), package=pkg)
            self.assertEqual(cycle["sealed"], 7)
            with connect(mon_settings.db_path) as db:
                snaps = db.execute("SELECT quality, features_json FROM snapshots ORDER BY window_start").fetchall()
                rules = db.execute(
                    "SELECT state, label, reason FROM analysis_results WHERE result_kind='rules' ORDER BY snapshot_id"
                ).fetchall()
                ml_rows = db.execute(
                    "SELECT state, label, score FROM analysis_results WHERE result_kind='ml' ORDER BY snapshot_id"
                ).fetchall()
            self.assertTrue(all(s["quality"] == "READY" for s in snaps))
            self.assertEqual(len(rules), 7)
            self.assertEqual(len(ml_rows), 7)
            self.assertTrue(all(r["state"] == "succeeded" for r in ml_rows))
            # SC-04 (12 failures) dan SC-05 (12 failures, 6 accounts) memicu rules & ML suspicious
            reasons = {r["reason"] for r in rules}
            self.assertTrue(any("REPEATED_FAILURES" in r for r in reasons))
            self.assertTrue(any("ACCOUNT_SWEEP" in r for r in reasons))
            self.assertEqual(sum(1 for r in ml_rows if r["label"] == "suspicious"), 3)  # SC-04, SC-05, SC-06


class DevRemoteBundleTests(unittest.TestCase):
    def test_make_lab_bundle_dev_remote_creates_valid_sans_and_pair(self):
        if shutil.which("openssl") is None:
            self.skipTest("openssl tidak tersedia")
        import importlib.util
        spec = importlib.util.spec_from_file_location("make_lab_bundle", ROOT / "scripts" / "make_lab_bundle.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bundle"
            files = mod.build(
                out,
                profile="dev-remote",
                monitor_url="https://192.168.50.22:8443",
                monitor_sans=["IP:192.168.50.22", "DNS:monitor.kampus.local"],
            )
            self.assertIn("source/source.env", files)
            src_env = parse_env(out / "source" / "source.env")
            mon_env = parse_env(out / "monitor" / "monitor.env")
            self.assertEqual(src_env["LOGLAB_NETWORK_PROFILE"], "dev-remote")
            self.assertEqual(src_env["LOGLAB_MONITOR_URL"], "https://192.168.50.22:8443")
            validate_pair(load_contract(), src_env, mon_env)
            san = subprocess.run(
                ["openssl", "x509", "-in", str(out / "monitor" / "tls.crt"), "-noout", "-ext", "subjectAltName"],
                capture_output=True, text=True, check=True,
            ).stdout
            self.assertIn("IP Address:192.168.50.22", san)
            self.assertIn("DNS:monitor.kampus.local", san)
            self.assertIn("DNS:loglab-monitor.internal", san)


if __name__ == "__main__":
    unittest.main()
