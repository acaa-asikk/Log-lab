#!/usr/bin/env bash
# M13 F-M1 (drill): model korup -> failed -> pulih, di direktori temp terisolasi.
# Tidak pernah menyentuh /var/lib/loglab/monitor.sqlite3; semua berkas ada di $WORK.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"
export PYTHONPATH="$ROOT/src"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
fail() { echo "GAGAL: $*" >&2; exit 1; }
cat > "$WORK/drill.py" <<'PY'
import sys
from datetime import datetime, timedelta, timezone
from loglab.analysis import iso_z, seal_due_snapshots
from loglab.db import connect, initialize_monitor
from loglab.events import build_event
from loglab.model import ModelError, infer_pending, load_model
T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
SOURCE, CLIENT, ACCOUNT = "login-lab-a", "b" * 64, "a" * 64
STREAM = "11111111-1111-4111-8111-111111111111"
COLS = ("source_id,stream_id,event_id,sequence,occurred_at,event_type,account_token,client_token,"
        "reason_code,event_digest,received_at,payload_json")


def seed(db_path):
    initialize_monitor(db_path)
    for n in range(1, 5):
        stamp = iso_z(T0 + timedelta(seconds=n * 5))
        ev = build_event(source_id=SOURCE, stream_id=STREAM, sequence=n, occurred_at=stamp,
                         event_type="login.failure", account_token=ACCOUNT, client_token=CLIENT,
                         reason_code="INVALID_CREDENTIALS", event_id="00000000-0000-4000-8000-%012d" % n)
        with connect(db_path) as db:
            db.execute("INSERT INTO monitor_events(%s) VALUES(%s)" % (COLS, ",".join("?" * 12)),
                       (SOURCE, STREAM, ev["event_id"], n, stamp, ev["event_type"], ACCOUNT, CLIENT,
                        ev["reason_code"], ev["event_digest"], stamp, "{}"))
    with connect(db_path) as db:
        db.execute("INSERT INTO source_status VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                   (SOURCE, STREAM, 4, 4, 0, 0, 0, 4, 4, iso_z(T0 + timedelta(seconds=71)),
                    iso_z(T0 + timedelta(seconds=72)), 100))
    seal_due_snapshots(db_path, T0 + timedelta(seconds=80))


def infer(db_path, model_path):
    try:
        package, error = load_model(model_path), None
    except ModelError as exc:
        package, error = None, exc.code
    infer_pending(db_path, package, error, datetime.now(timezone.utc))


def show(db_path):
    with connect(db_path) as db:
        for r in db.execute("SELECT state,label,reason,model_hash FROM analysis_results"
                            " WHERE result_kind='ml' ORDER BY state"):
            print("HASIL state=%s label=%s reason=%s hash=%s" % (r["state"], r["label"], r["reason"], r["model_hash"][:12]))


{"seed": seed, "infer": infer, "show": show}[sys.argv[1]](*sys.argv[2:])
PY
mkdir "$WORK/asli"
cp models/baseline-v1/model.json models/baseline-v1/model.json.sha256 "$WORK/"
cp models/baseline-v1/model.json models/baseline-v1/model.json.sha256 "$WORK/asli/"
D="$WORK/drill.py"; M="$WORK/model.json"
"$PY" "$D" seed "$WORK/dasar.sqlite3"
echo "== Fase 1: model sehat =="
cp "$WORK/dasar.sqlite3" "$WORK/a.sqlite3"
"$PY" "$D" infer "$WORK/a.sqlite3" "$M"
out="$("$PY" "$D" show "$WORK/a.sqlite3")"; echo "$out"
grep -q "state=succeeded" <<<"$out" || fail "fase 1 tidak succeeded"
echo "== Fase 2: 1 byte model.json diubah =="
cp "$WORK/dasar.sqlite3" "$WORK/b.sqlite3"
"$PY" - "$M" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]); b = bytearray(p.read_bytes()); b[-1] ^= 1; p.write_bytes(bytes(b))
print("1 byte terakhir model.json (salinan temp) diubah")
PY
"$PY" "$D" infer "$WORK/b.sqlite3" "$M"
out="$("$PY" "$D" show "$WORK/b.sqlite3")"; echo "$out"
grep -q "state=failed label=None reason=model_unavailable:hash_mismatch" <<<"$out" || fail "fase 2 bukan failed/hash_mismatch"
echo "== Fase 3: model dipulihkan + retry-failed =="
cp "$WORK/asli/model.json" "$WORK/asli/model.json.sha256" "$WORK/"
"$PY" -m loglab.model retry-failed --db "$WORK/b.sqlite3" --model "$M"
out="$("$PY" "$D" show "$WORK/b.sqlite3")"; echo "$out"
grep -q "state=succeeded" <<<"$out" || fail "fase 3 tidak pulih ke succeeded"
echo "DB aktif tidak disentuh: semua berkas ada di $WORK"
echo "HASIL: LULUS"
