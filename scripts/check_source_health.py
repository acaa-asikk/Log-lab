#!/usr/bin/env python3
"""Health check JSON untuk layanan LogLab Source (Modul 10)."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def read_db_summary(db_path: Path | None) -> tuple[dict[str, int] | None, dict[str, int] | None]:
    if db_path is None or not db_path.is_file():
        return None, None
    outbox = {"pending": 0, "acked": 0, "held": 0}
    counters: dict[str, int] = {}
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        for state, count in conn.execute("SELECT state, COUNT(*) FROM outbox GROUP BY state"):
            outbox[str(state)] = int(count)
        for key, value in conn.execute("SELECT key, value FROM counters"):
            counters[str(key)] = int(value)
    return outbox, counters


def check_source_health(
    url: str,
    ca: str,
    db_path: Path | None = None,
    timeout: float = 3.0,
) -> tuple[dict[str, Any], int]:
    endpoint = f"{url.rstrip('/')}/health"
    reachable = False
    http_status: int | None = None
    state: str | None = None

    t0 = time.monotonic()
    try:
        resp = httpx.get(endpoint, verify=str(ca), timeout=timeout)
        http_status = resp.status_code
        reachable = True
        try:
            body = resp.json()
            if isinstance(body, dict) and "state" in body:
                state = str(body["state"])
        except ValueError:
            state = None
    except httpx.HTTPError:
        reachable = False
    latency_ms = round((time.monotonic() - t0) * 1000, 2)

    outbox, counters = read_db_summary(db_path)

    payload: dict[str, Any] = {
        "timestamp": _utc_iso(),
        "component": "loglab-source",
        "reachable": reachable,
        "http_status": http_status,
        "state": state,
        "health_latency_ms": latency_ms,
    }
    if outbox is not None:
        payload["outbox"] = outbox
    if counters is not None:
        payload["counters"] = counters

    exit_code = 0 if (reachable is True and state == "ready") else 1
    return payload, exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check LogLab Source health and emit JSON.")
    parser.add_argument("--url", default="https://127.0.0.1:8443")
    parser.add_argument("--ca", default="/etc/loglab/ca.crt")
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args(argv)

    payload, exit_code = check_source_health(
        url=args.url,
        ca=args.ca,
        db_path=args.db,
        timeout=args.timeout,
    )
    print(json.dumps(payload))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
