#!/usr/bin/env python3
"""Health check Monitor LogLab (Modul 10).

Mencetak satu objek JSON ke stdout: hasil GET /health ditambah ringkasan database
Monitor (hanya baca). Exit code 0 bila Monitor terjangkau dan state == "ready",
selain itu 1.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

COMPONENT = "loglab-monitor"


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def probe_health(url: str, ca: str | Path, timeout: float) -> dict:
    """GET /health. Gagal jaringan atau TLS -> reachable False, tetap mengembalikan dict valid."""
    t0 = time.monotonic()
    try:
        response = httpx.get(f"{url.rstrip('/')}/health", verify=str(ca), timeout=timeout)
    except (httpx.HTTPError, httpx.InvalidURL, OSError):
        return {"reachable": False, "http_status": None, "state": None,
                "health_latency_ms": round((time.monotonic() - t0) * 1000, 2)}
    latency = round((time.monotonic() - t0) * 1000, 2)
    state = None
    try:
        body = response.json()
        if isinstance(body, dict) and isinstance(body.get("state"), str):
            state = body["state"]
    except ValueError:
        pass
    return {"reachable": True, "http_status": response.status_code, "state": state,
            "health_latency_ms": latency}


def read_database(db: Path | None) -> dict:
    """Ringkasan dari SQLite mode read-only: monitor_events, snapshots, analysis_results, source_status."""
    empty = {"events_total": None, "snapshots_by_quality": None,
             "analysis_by_kind_state": None, "source_status": None}
    if db is None or not Path(db).is_file():
        return empty
    try:
        con = sqlite3.connect(f"{Path(db).resolve().as_uri()}?mode=ro", uri=True, timeout=3)
    except sqlite3.Error:
        return empty
    try:
        events_total = con.execute("SELECT COUNT(*) FROM monitor_events").fetchone()[0]
        snapshots = {quality: n for quality, n in con.execute(
            "SELECT quality, COUNT(*) FROM snapshots GROUP BY quality")}
        analysis: dict = {}
        for kind, state, n in con.execute(
                "SELECT result_kind, state, COUNT(*) FROM analysis_results GROUP BY result_kind, state"):
            analysis.setdefault(kind, {})[state] = n
        status = [{"source_id": source_id, "clock_offset_ms": offset, "received_at": received_at}
                  for source_id, offset, received_at in con.execute(
                      "SELECT source_id, clock_offset_ms, received_at FROM source_status "
                      "ORDER BY received_at DESC LIMIT 5")]
    except sqlite3.Error:
        return empty
    finally:
        con.close()
    return {"events_total": events_total, "snapshots_by_quality": snapshots,
            "analysis_by_kind_state": analysis, "source_status": status}


def build_report(url: str, ca: str | Path, db: Path | None, timeout: float) -> dict:
    report = {"timestamp": utc_timestamp(), "component": COMPONENT}
    report.update(probe_health(url, ca, timeout))
    report.update(read_database(db))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Health check Monitor LogLab (JSON ke stdout)")
    parser.add_argument("--url", default="https://127.0.0.1:8443")
    parser.add_argument("--ca", default="/etc/loglab/ca.crt")
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args(argv)
    report = build_report(args.url, args.ca, args.db, args.timeout)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["reachable"] is True and report["state"] == "ready" else 1


if __name__ == "__main__":
    sys.exit(main())
