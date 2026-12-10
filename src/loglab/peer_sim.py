"""Simulator HTTPS independen agar VM A (Source) dan VM B (Monitor) bisa diuji mandiri.

Tanpa menunggu VM anggota lain:
- `python -m loglab.peer_sim monitor` : menjalankan penerima HTTPS nyata + injeksi gangguan untuk uji Source (Erna).
- `python -m loglab.peer_sim source`  : mengirim skenario Study Case SC-01..SC-08 & beban uji ke Monitor nyata (Arhasya).
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .analysis import iso_z, window_start
from .contract import load_contract, parse_env
from .db import connect, initialize_monitor
from .events import (build_event, build_receipt, parse_utc, utc_now,
                     validate_event, validate_receipt, validate_source_status)
from .security import pseudonym

MAX_BODY_BYTES = 8 * 1024
FAULT_MODES = ("normal", "down_503", "rate_limit_429", "bad_receipt", "reject_422")


def _bearer_ok(request: Request, expected_token: str) -> bool:
    auth = request.headers.get("authorization", "")
    prefix, sep, supplied = auth.partition(" ")
    return sep == " " and prefix.lower() == "bearer" and hmac.compare_digest(supplied, expected_token)


@dataclass
class MonitorPeerState:
    source_id: str
    source_token: str
    db_path: Path
    fault_mode: str = "normal"
    fault_remaining: int | None = None
    stored_count: int = 0
    duplicate_count: int = 0
    rejected_count: int = 0
    recent: list[dict[str, Any]] = field(default_factory=list)

    def consume_fault_mode(self) -> str:
        mode = self.fault_mode
        if mode != "normal" and self.fault_remaining is not None:
            self.fault_remaining -= 1
            if self.fault_remaining <= 0:
                self.fault_mode = "normal"
                self.fault_remaining = None
        return mode


def create_monitor_peer_app(
    *,
    source_token: str,
    db_path: Path,
    source_id: str = "login-lab-a",
    fault_mode: str = "normal",
    contract_version: str = "1.1.0",
) -> FastAPI:
    """Aplikasi peer Monitor HTTPS ringan untuk menguji Source secara mandiri."""
    if fault_mode not in FAULT_MODES:
        raise ValueError(f"fault_mode harus salah satu dari {FAULT_MODES}")
    initialize_monitor(db_path)
    state = MonitorPeerState(
        source_id=source_id,
        source_token=source_token,
        db_path=db_path,
        fault_mode=fault_mode,
    )
    app = FastAPI(title="LogLab Peer Monitor Simulator", docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "service": "loglab-peer-monitor",
            "state": "degraded" if state.fault_mode == "down_503" else "ready",
            "contract_version": contract_version,
            "fault_mode": state.fault_mode,
        }

    @app.get("/_sim/summary")
    def summary() -> dict[str, Any]:
        with connect(state.db_path) as db:
            total = db.execute("SELECT COUNT(*) FROM monitor_events").fetchone()[0]
            status_row = db.execute(
                "SELECT source_id, stream_id, committed_sequence, acknowledged_sequence, "
                "pending_count, held_count, received_at, clock_offset_ms FROM source_status LIMIT 1"
            ).fetchone()
        return {
            "events_total": total,
            "stored_count": state.stored_count,
            "duplicate_count": state.duplicate_count,
            "rejected_count": state.rejected_count,
            "fault_mode": state.fault_mode,
            "last_status": dict(status_row) if status_row else None,
            "recent": state.recent[-10:],
        }

    @app.post("/_sim/fault")
    async def set_fault(request: Request) -> JSONResponse:
        if not _bearer_ok(request, state.source_token):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        mode = body.get("mode", "normal") if isinstance(body, dict) else "normal"
        if mode not in FAULT_MODES:
            return JSONResponse({"error": "invalid_fault_mode", "allowed": list(FAULT_MODES)}, status_code=400)
        rem = body.get("remaining")
        if rem is not None and (type(rem) is not int or rem < 1):
            return JSONResponse({"error": "invalid_remaining"}, status_code=400)
        state.fault_mode = mode
        state.fault_remaining = rem
        return JSONResponse({"fault_mode": state.fault_mode, "remaining": state.fault_remaining})

    @app.post("/api/v1/events")
    async def ingest_event(request: Request) -> JSONResponse:
        if not _bearer_ok(request, state.source_token):
            state.rejected_count += 1
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        mode = state.consume_fault_mode()
        if mode == "down_503":
            return JSONResponse({"error": "service_unavailable"}, status_code=503)
        if mode == "rate_limit_429":
            return JSONResponse({"error": "rate_limited"}, status_code=429)
        raw = await request.body()
        if len(raw) > MAX_BODY_BYTES:
            state.rejected_count += 1
            return JSONResponse({"error": "request_too_large"}, status_code=413)
        try:
            payload = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            state.rejected_count += 1
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        try:
            validate_event(payload)
        except ValueError:
            state.rejected_count += 1
            return JSONResponse({"error": "invalid_event"}, status_code=422)
        if payload["source_id"] != state.source_id:
            state.rejected_count += 1
            return JSONResponse({"error": "unknown_source"}, status_code=401)
        if mode == "reject_422":
            state.rejected_count += 1
            return JSONResponse({"error": "invalid_event"}, status_code=422)
        if mode == "bad_receipt":
            receipt = build_receipt(payload, "stored")
            receipt["event_digest"] = "0" * 64
            return JSONResponse(receipt, status_code=200)

        with connect(state.db_path) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT event_digest FROM monitor_events WHERE source_id=? AND event_id=?",
                (payload["source_id"], payload["event_id"]),
            ).fetchone()
            if existing is not None:
                if existing["event_digest"] == payload["event_digest"]:
                    status = "duplicate"
                    state.duplicate_count += 1
                else:
                    state.rejected_count += 1
                    return JSONResponse({"error": "event_conflict"}, status_code=409)
            else:
                taken = db.execute(
                    "SELECT 1 FROM monitor_events WHERE source_id=? AND stream_id=? AND sequence=?",
                    (payload["source_id"], payload["stream_id"], payload["sequence"]),
                ).fetchone()
                if taken is not None:
                    state.rejected_count += 1
                    return JSONResponse({"error": "sequence_conflict"}, status_code=409)
                db.execute(
                    "INSERT INTO monitor_events(source_id, stream_id, event_id, sequence, occurred_at,"
                    " event_type, account_token, client_token, reason_code, event_digest,"
                    " received_at, payload_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        payload["source_id"], payload["stream_id"], payload["event_id"],
                        payload["sequence"], payload["occurred_at"], payload["event_type"],
                        payload["account_token"], payload["client_token"], payload["reason_code"],
                        payload["event_digest"], utc_now(),
                        json.dumps(payload, sort_keys=True, separators=(",", ":")),
                    ),
                )
                status = "stored"
                state.stored_count += 1
        state.recent.append({
            "event_id": payload["event_id"],
            "sequence": payload["sequence"],
            "event_type": payload["event_type"],
            "status": status,
        })
        if len(state.recent) > 50:
            state.recent = state.recent[-50:]
        return JSONResponse(build_receipt(payload, status), status_code=200)

    @app.post("/api/v1/source-status")
    async def ingest_status(request: Request) -> JSONResponse:
        if not _bearer_ok(request, state.source_token):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        if state.fault_mode == "down_503":
            return JSONResponse({"error": "service_unavailable"}, status_code=503)
        try:
            status = json.loads(await request.body())
        except (ValueError, UnicodeDecodeError):
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        try:
            validate_source_status(status)
        except ValueError:
            return JSONResponse({"error": "invalid_source_status"}, status_code=422)
        if status["source_id"] != state.source_id:
            return JSONResponse({"error": "unknown_source"}, status_code=401)
        received = utc_now()
        offset_ms = int((parse_utc(received) - parse_utc(status["source_time"])).total_seconds() * 1000)
        with connect(state.db_path) as db:
            db.execute(
                "INSERT INTO source_status(source_id, stream_id, committed_sequence,"
                " acknowledged_sequence, pending_count, held_count, rejected_count, offered_count,"
                " accepted_local_count, source_time, received_at, clock_offset_ms)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(source_id, stream_id) DO UPDATE SET"
                " committed_sequence=excluded.committed_sequence,"
                " acknowledged_sequence=excluded.acknowledged_sequence,"
                " pending_count=excluded.pending_count, held_count=excluded.held_count,"
                " rejected_count=excluded.rejected_count, offered_count=excluded.offered_count,"
                " accepted_local_count=excluded.accepted_local_count,"
                " source_time=excluded.source_time, received_at=excluded.received_at,"
                " clock_offset_ms=excluded.clock_offset_ms",
                (
                    status["source_id"], status["stream_id"], status["committed_sequence"],
                    status["acknowledged_sequence"], status["pending_count"], status["held_count"],
                    status["rejected_count"], status["offered_count"], status["accepted_local_count"],
                    status["source_time"], received, offset_ms,
                ),
            )
        return JSONResponse({"status": "accepted", "source_id": status["source_id"],
                             "received_at": received, "clock_offset_ms": offset_ms})

    return app


def _generate_dev_tls(out_dir: Path, sans: list[str]) -> tuple[Path, Path, Path]:
    if shutil.which("openssl") is None:
        raise SystemExit("openssl dibutuhkan untuk membuat sertifikat TLS uji.")
    out_dir.mkdir(parents=True, exist_ok=True)
    ca_crt, ca_key = out_dir / "ca.crt", out_dir / "ca.key"
    tls_crt, tls_key = out_dir / "tls.crt", out_dir / "tls.key"
    if tls_crt.exists() and tls_key.exists() and ca_crt.exists():
        return ca_crt, tls_crt, tls_key
    ext = out_dir / "ext.cnf"
    csr = out_dir / "tls.csr"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
         "-nodes", "-keyout", str(ca_key), "-out", str(ca_crt), "-days", "30",
         "-subj", "/CN=LogLab Peer Simulator CA",
         "-addext", "basicConstraints=critical,CA:TRUE",
         "-addext", "keyUsage=critical,keyCertSign,cRLSign",
         "-addext", "subjectKeyIdentifier=hash"],
        check=True, capture_output=True,
    )
    subprocess.run(
        ["openssl", "req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
         "-nodes", "-keyout", str(tls_key), "-out", str(csr), "-subj", "/CN=loglab-peer-monitor"],
        check=True, capture_output=True,
    )
    formatted = ",".join(
        s if s.startswith(("IP:", "DNS:")) else (f"IP:{s}" if _is_ip(s) else f"DNS:{s}")
        for s in sans if s
    )
    ext.write_text(
        f"subjectAltName={formatted}\nbasicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n"
        "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["openssl", "x509", "-req", "-in", str(csr), "-CA", str(ca_crt), "-CAkey", str(ca_key),
         "-CAcreateserial", "-days", "30", "-extfile", str(ext), "-out", str(tls_crt)],
        check=True, capture_output=True, cwd=out_dir,
    )
    csr.unlink(missing_ok=True)
    ext.unlink(missing_ok=True)
    (out_dir / "ca.srl").unlink(missing_ok=True)
    return ca_crt, tls_crt, tls_key


def _is_ip(text: str) -> bool:
    import ipaddress
    try:
        ipaddress.ip_address(text)
        return True
    except ValueError:
        return False


# ------------------------------------------------------------------ Source peer
SCENARIO_ORDER = ("SC-01", "SC-02", "SC-03", "SC-04", "SC-05", "SC-06", "SC-07", "SC-08")


def _scenario_specs(now: datetime) -> dict[str, dict[str, Any]]:
    """Bangun spesifikasi event Study Case SC-01..SC-08 untuk replay ke Monitor."""
    base_minute = window_start(now)
    # SC-01..SC-06 ditempatkan pada window tertutup di masa lalu (-8m .. -3m)
    # agar langsung memenuhi end + 10 detik dan READY dalam 1 siklus analisis Monitor (~5 detik).
    def win(minutes_ago: int, seq_offset_s: int) -> str:
        return iso_z(base_minute - timedelta(minutes=minutes_ago) + timedelta(seconds=seq_offset_s))

    return {
        "SC-01": {
            "description": "Login harian normal (2 sukses)",
            "events": [
                ("demo-user-01", "login.success", win(8, 5)),
                ("demo-user-02", "login.success", win(8, 25)),
            ],
        },
        "SC-02": {
            "description": "Salah ketik lalu sukses (2 gagal + 1 sukses)",
            "events": [
                ("demo-user-01", "login.failure", win(7, 5)),
                ("demo-user-01", "login.failure", win(7, 15)),
                ("demo-user-01", "login.success", win(7, 25)),
            ],
        },
        "SC-03": {
            "description": "Jam sibuk banyak akun sah (8 sukses, 1 gagal, 7 akun)",
            "events": [
                *((f"staff-{i:02d}", "login.success", win(6, 3 * i)) for i in range(1, 8)),
                ("staff-02", "login.failure", win(6, 30)),
                ("staff-02", "login.success", win(6, 40)),
            ],
        },
        "SC-04": {
            "description": "Brute-force satu akun (12 gagal berturut-turut -> REPEATED_FAILURES)",
            "events": [
                ("demo-user-01", "login.failure", win(5, 2 + i * 3)) for i in range(12)
            ],
        },
        "SC-05": {
            "description": "Password spraying lintas akun (12 gagal, 6 akun -> ACCOUNT_SWEEP)",
            "events": [
                (f"target-{(i % 6) + 1:02d}", "login.failure", win(4, 2 + i * 3)) for i in range(12)
            ],
        },
        "SC-06": {
            "description": "Kasus borderline (8 gagal berturut-turut di bawah threshold rules=10)",
            "events": [
                ("demo-user-02", "login.failure", win(3, 3 + i * 5)) for i in range(8)
            ],
        },
    }


def _load_or_init_stream(state_file: Path | None) -> tuple[str, int]:
    if state_file and state_file.exists():
        data = json.loads(state_file.read_text(encoding="utf-8"))
        return str(data["stream_id"]), int(data["next_sequence"])
    return str(uuid.uuid4()), 1


def _save_stream(state_file: Path | None, stream_id: str, next_sequence: int) -> None:
    if state_file is None:
        return
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(
        json.dumps({"stream_id": stream_id, "next_sequence": next_sequence}, indent=2) + "\n",
        encoding="utf-8",
    )


def _send_json(client: httpx.Client, path: str, payload: dict[str, Any], token: str) -> tuple[int, dict[str, Any], float]:
    t0 = time.monotonic()
    resp = client.post(
        path,
        content=json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    elapsed_ms = (time.monotonic() - t0) * 1000.0
    try:
        body = resp.json()
    except ValueError:
        body = {}
    return resp.status_code, body if isinstance(body, dict) else {}, elapsed_ms


def run_source_replay(
    *,
    client: httpx.Client,
    token: str,
    pseudonym_key: bytes,
    source_id: str = "login-lab-a",
    scenarios: list[str] | None = None,
    state_file: Path | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Kirim skenario SC-01..SC-08 ke Monitor nyata melalui HTTPS dan kembalikan ringkasan hasil."""
    moment = now or datetime.now(timezone.utc)
    base_minute = window_start(moment)
    stream_id, sequence = _load_or_init_stream(state_file)
    chosen = scenarios or list(SCENARIO_ORDER)
    specs = _scenario_specs(moment)
    results: list[dict[str, Any]] = []
    client_token = pseudonym(pseudonym_key, "client", "peer-sim-source")

    def post_event(username: str, event_type: str, occurred_at: str) -> tuple[dict[str, Any], int, dict[str, Any], float]:
        nonlocal sequence
        event = build_event(
            source_id=source_id,
            stream_id=stream_id,
            sequence=sequence,
            occurred_at=occurred_at,
            event_type=event_type,
            account_token=pseudonym(pseudonym_key, "account", username),
            client_token=client_token,
            reason_code="SUCCESS" if event_type == "login.success" else "INVALID_CREDENTIALS",
        )
        code, body, ms = _send_json(client, "/api/v1/events", event, token)
        if code != 200:
            raise RuntimeError(f"Monitor menolak event seq={sequence}: HTTP {code} {body}")
        validate_receipt(body, event)
        sequence += 1
        return event, code, body, ms

    for name in chosen:
        if name in specs:
            spec = specs[name]
            sent = 0
            for uname, etype, stamp in spec["events"]:
                post_event(uname, etype, stamp)
                sent += 1
            results.append({"scenario": name, "description": spec["description"], "sent": sent, "status": "ok"})
        elif name == "SC-07":
            sc7_stamp = iso_z(base_minute - timedelta(minutes=2) + timedelta(seconds=15))
            event, _, first, _ = post_event("demo-user-01", "login.success", sc7_stamp)
            code2, second, _ = _send_json(client, "/api/v1/events", event, token)
            if code2 != 200 or second.get("status") != "duplicate" or first.get("status") != "stored":
                raise RuntimeError(f"SC-07 duplicate check gagal: first={first} second={second}")
            results.append({"scenario": "SC-07", "description": "Retry idempoten (stored -> duplicate)", "sent": 2, "status": "ok"})
        elif name == "SC-08":
            # Kirim event dalam menit berjalan sehingga window selalu OPEN saat dievaluasi
            post_event("demo-user-01", "login.failure", iso_z(moment))
            results.append({"scenario": "SC-08", "description": "Window OPEN (belum layak dilabeli)", "sent": 1, "status": "ok"})
        else:
            raise ValueError(f"Skenario tidak dikenal: {name}")

    committed = sequence - 1
    status_payload = {
        "source_id": source_id,
        "stream_id": stream_id,
        "committed_sequence": committed,
        "acknowledged_sequence": committed,
        "pending_count": 0,
        "held_count": 0,
        "rejected_count": 0,
        "offered_count": committed,
        "accepted_local_count": committed,
        "source_time": iso_z(datetime.now(timezone.utc)),
    }
    validate_source_status(status_payload)
    s_code, s_body, _ = _send_json(client, "/api/v1/source-status", status_payload, token)
    if s_code != 200:
        raise RuntimeError(f"Monitor menolak source-status: HTTP {s_code} {s_body}")
    _save_stream(state_file, stream_id, sequence)
    return {
        "stream_id": stream_id,
        "committed_sequence": committed,
        "scenarios": results,
        "clock_offset_ms": s_body.get("clock_offset_ms"),
    }


def run_load_test(
    *,
    client: httpx.Client,
    token: str,
    pseudonym_key: bytes,
    source_id: str = "login-lab-a",
    count: int = 50,
    rps: float = 5.0,
    state_file: Path | None = None,
) -> dict[str, Any]:
    """Uji beban dan ukur SLI/SLO (success rate dan p95 latency) ke Monitor HTTPS."""
    stream_id, sequence = _load_or_init_stream(state_file)
    client_token = pseudonym(pseudonym_key, "client", "peer-sim-load")
    latencies: list[float] = []
    ok_count = 0
    errors: list[str] = []
    interval = 1.0 / rps if rps > 0 else 0.0
    t_start = time.monotonic()

    for idx in range(count):
        if interval > 0 and idx > 0:
            target = t_start + idx * interval
            wait = target - time.monotonic()
            if wait > 0:
                time.sleep(wait)
        is_fail = (idx % 5 == 0)
        event = build_event(
            source_id=source_id,
            stream_id=stream_id,
            sequence=sequence,
            occurred_at=utc_now(),
            event_type="login.failure" if is_fail else "login.success",
            account_token=pseudonym(pseudonym_key, "account", f"load-user-{(idx % 6) + 1:02d}"),
            client_token=client_token,
            reason_code="INVALID_CREDENTIALS" if is_fail else "SUCCESS",
        )
        try:
            code, body, ms = _send_json(client, "/api/v1/events", event, token)
            latencies.append(ms)
            if code == 200:
                validate_receipt(body, event)
                ok_count += 1
            else:
                errors.append(f"seq={sequence}:http_{code}")
        except (httpx.HTTPError, ValueError) as exc:
            errors.append(f"seq={sequence}:{type(exc).__name__}")
        sequence += 1

    committed = sequence - 1
    status_payload = {
        "source_id": source_id,
        "stream_id": stream_id,
        "committed_sequence": committed,
        "acknowledged_sequence": committed,
        "pending_count": 0,
        "held_count": 0,
        "rejected_count": 0,
        "offered_count": committed,
        "accepted_local_count": committed,
        "source_time": utc_now(),
    }
    _send_json(client, "/api/v1/source-status", status_payload, token)
    _save_stream(state_file, stream_id, sequence)
    latencies.sort()
    p50 = latencies[len(latencies) // 2] if latencies else 0.0
    p95_idx = min(len(latencies) - 1, max(0, math.ceil(0.95 * len(latencies)) - 1))
    p95 = latencies[p95_idx] if latencies else 0.0
    return {
        "total": count,
        "succeeded": ok_count,
        "failed": count - ok_count,
        "success_rate": ok_count / count if count else 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "max_ms": round(max(latencies), 2) if latencies else 0.0,
        "errors": errors[:10],
    }


def _resolve_token_and_key(args: argparse.Namespace, *, need_pseudo: bool) -> tuple[str, bytes, str]:
    env_vals = parse_env(args.env_file) if getattr(args, "env_file", None) else {}
    token = getattr(args, "token", None) or env_vals.get("LOGLAB_SOURCE_TOKEN") or os.environ.get("LOGLAB_SOURCE_TOKEN")
    if not token:
        raise SystemExit("GAGAL: berikan --token, --env-file, atau env LOGLAB_SOURCE_TOKEN.")
    source_id = getattr(args, "source_id", None) or env_vals.get("LOGLAB_SOURCE_ID") or load_contract()["identity"]["source_id"]
    if not need_pseudo:
        return token, b"", source_id
    pseudo_hex = getattr(args, "pseudonym_key", None) or env_vals.get("LOGLAB_PSEUDONYM_KEY") or os.environ.get("LOGLAB_PSEUDONYM_KEY")
    key = bytes.fromhex(pseudo_hex) if pseudo_hex else hashlib.sha256(b"loglab-peer-sim:" + token.encode()).digest()
    return token, key, source_id


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_mon = sub.add_parser("monitor", help="Jalankan server Monitor HTTPS simulator untuk uji Source (Erna)")
    p_mon.add_argument("--host", default="0.0.0.0")
    p_mon.add_argument("--port", type=int, default=9443)
    p_mon.add_argument("--cert", type=Path, help="path tls.crt")
    p_mon.add_argument("--key", type=Path, help="path tls.key")
    p_mon.add_argument("--auto-tls-dir", type=Path, help="buat sertifikat uji otomatis di folder ini jika --cert/--key tidak diisi")
    p_mon.add_argument("--san", default="127.0.0.1,172.16.202.1,DNS:loglab-peer-monitor.internal", help="SAN untuk --auto-tls-dir")
    p_mon.add_argument("--env-file", type=Path, help="ambil token/source_id dari source.env atau monitor.env")
    p_mon.add_argument("--token", help="LOGLAB_SOURCE_TOKEN (opsional jika memakai --env-file / env)")
    p_mon.add_argument("--source-id", help="source_id (default dari kontrak)")
    p_mon.add_argument("--db-path", type=Path, help="SQLite sementara (default folder temp)")
    p_mon.add_argument("--fault-mode", choices=FAULT_MODES, default="normal")

    p_src = sub.add_parser("source", help="Kirim skenario SC-01..SC-08 atau beban uji ke Monitor HTTPS (Arhasya)")
    p_src.add_argument("--monitor-url", required=True, help="contoh: https://172.16.202.22:8443 atau https://127.0.0.1:8443")
    p_src.add_argument("--ca", type=Path, required=True, help="path ca.crt untuk verifikasi TLS")
    p_src.add_argument("--env-file", type=Path, help="ambil token/source_id/pseudonym_key dari env file")
    p_src.add_argument("--token", help="LOGLAB_SOURCE_TOKEN")
    p_src.add_argument("--pseudonym-key", help="LOGLAB_PSEUDONYM_KEY (opsional)")
    p_src.add_argument("--source-id", help="source_id (default dari kontrak)")
    p_src.add_argument("--scenario", default="all", help="all, atau daftar dipisah koma seperti SC-01,SC-04,SC-05")
    p_src.add_argument("--state-file", type=Path, help="simpan stream_id dan sequence antar-run")
    p_src.add_argument("--load-count", type=int, default=0, help="jika >0, jalankan uji beban N event (untuk Modul 14 SLI/SLO)")
    p_src.add_argument("--rps", type=float, default=5.0, help="request per detik saat --load-count > 0")

    args = parser.parse_args(argv)
    if args.command == "monitor":
        token, _, source_id = _resolve_token_and_key(args, need_pseudo=False)
        if args.cert and args.key:
            cert, key = args.cert, args.key
            ca_info = "(gunakan CA pasangan)"
        else:
            tls_dir = args.auto_tls_dir or Path(tempfile.mkdtemp(prefix="loglab-peer-tls-"))
            sans = [s.strip() for s in args.san.split(",") if s.strip()]
            if args.host not in ("0.0.0.0", "::"):
                sans.append(args.host)
            ca_crt, cert, key = _generate_dev_tls(tls_dir, sans)
            ca_info = str(ca_crt)
        db_path = args.db_path or (Path(tempfile.mkdtemp(prefix="loglab-peer-db-")) / "peer-monitor.sqlite3")
        app = create_monitor_peer_app(
            source_token=token,
            db_path=db_path,
            source_id=source_id,
            fault_mode=args.fault_mode,
        )
        print(f"Peer Monitor HTTPS siap di https://{args.host}:{args.port} (CA: {ca_info}, DB: {db_path})")
        uvicorn.run(
            app,
            host=args.host,
            port=args.port,
            ssl_certfile=str(cert),
            ssl_keyfile=str(key),
            access_log=False,
            server_header=False,
            log_level="warning",
        )
        return 0

    token, key, source_id = _resolve_token_and_key(args, need_pseudo=True)
    with httpx.Client(base_url=args.monitor_url, verify=str(args.ca), timeout=5.0) as client:
        if args.load_count > 0:
            report = run_load_test(
                client=client,
                token=token,
                pseudonym_key=key,
                source_id=source_id,
                count=args.load_count,
                rps=args.rps,
                state_file=args.state_file,
            )
            print(json.dumps(report, indent=2))
            return 0 if report["failed"] == 0 else 1
        scenarios = list(SCENARIO_ORDER) if args.scenario == "all" else [s.strip() for s in args.scenario.split(",") if s.strip()]
        summary = run_source_replay(
            client=client,
            token=token,
            pseudonym_key=key,
            source_id=source_id,
            scenarios=scenarios,
            state_file=args.state_file,
        )
        print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
