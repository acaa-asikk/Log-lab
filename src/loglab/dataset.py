"""Dataset offline, generator 6 keluarga skenario (SC-01..SC-06), dan group split (ML-01, ML-02).

Semua fitur dihitung melalui `loglab.features.compute_features` dan event dibentuk lewat
`loglab.events.build_event` sehingga 100% identik dengan pipeline runtime Monitor.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from .analysis import iso_z, snapshot_id
from .events import build_event, canonical_json
from .features import FEATURE_NAMES, FEATURE_VERSION, compute_features

CSV_COLUMNS = ("sample_id", "run_id", "snapshot_id", "revision", "label", *FEATURE_NAMES)
SCENARIO_FAMILIES = (
    "normal_routine",
    "benign_typo",
    "high_volume_normal",
    "repeated_failures",
    "account_sweep",
    "threshold_borderline",
)
SCENARIO_CODES = {
    "normal_routine": "SC-01",
    "benign_typo": "SC-02",
    "high_volume_normal": "SC-03",
    "repeated_failures": "SC-04",
    "account_sweep": "SC-05",
    "threshold_borderline": "SC-06",
}


def _hex_token(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()


def _det_uuid(seed_text: str) -> str:
    raw = hashlib.sha256(seed_text.encode("utf-8")).digest()[:16]
    return str(uuid.UUID(bytes=raw, version=4))


def _make_scenario_events(
    *,
    family: str,
    run_idx: int,
    win_idx: int,
    win_start: datetime,
    rng: random.Random,
    source_id: str = "login-lab-a",
) -> tuple[list[dict[str, Any]], str, str]:
    """Bangun satu window event sintetis sesuai keluarga skenario + label rubrik & alasannya."""
    stream_id = _det_uuid(f"stream:{run_idx}")
    client_token = _hex_token(f"client:{run_idx}:{win_idx}")
    specs: list[tuple[int, str, int]] = []  # (account_index, event_type, offset_second)

    if family == "normal_routine":
        n_events = rng.randint(1, 5)
        n_accts = rng.randint(1, min(3, n_events))
        offsets = sorted(rng.sample(range(1, 58), n_events))
        for idx, off in enumerate(offsets):
            specs.append(((idx % n_accts) + 1, "login.success", off))
        label, reason = "0", "SC-01: login sukses rutin tanpa kegagalan"

    elif family == "benign_typo":
        n_fail = rng.randint(1, 3)
        n_succ = rng.randint(1, 2)
        offsets = sorted(rng.sample(range(1, 58), n_fail + n_succ))
        acct = 1
        for i, off in enumerate(offsets):
            etype = "login.failure" if i < n_fail else "login.success"
            specs.append((acct, etype, off))
        label, reason = "0", "SC-02: salah ketik singkat (1-3 gagal) diikuti sukses"

    elif family == "high_volume_normal":
        n_accts = rng.randint(5, 10)
        n_succ = rng.randint(max(n_accts, 7), 16)
        n_fail = rng.randint(0, 2)
        total = min(50, n_succ + n_fail)
        offsets = sorted(rng.sample(range(1, 59), total))
        fail_positions = set(rng.sample(range(total), n_fail)) if n_fail else set()
        for i, off in enumerate(offsets):
            acct = (i % n_accts) + 1
            etype = "login.failure" if i in fail_positions else "login.success"
            specs.append((acct, etype, off))
        label, reason = "0", "SC-03: trafik sah banyak akun dengan rasio gagal rendah"

    elif family == "repeated_failures":
        n_fail = rng.randint(10, 24)
        n_accts = rng.randint(1, 2)
        has_tail_succ = rng.random() < 0.15
        total = n_fail + (1 if has_tail_succ else 0)
        offsets = sorted(rng.sample(range(1, 59), total))
        for i, off in enumerate(offsets):
            etype = "login.success" if (has_tail_succ and i == total - 1) else "login.failure"
            specs.append(((i % n_accts) + 1, etype, off))
        label, reason = "1", "SC-04: kegagalan berulang pada sedikit akun (pola brute-force)"

    elif family == "account_sweep":
        n_accts = rng.randint(5, 10)
        n_fail = rng.randint(max(10, n_accts * 2), 24)
        n_succ = rng.randint(0, 2)
        total = min(50, n_fail + n_succ)
        offsets = sorted(rng.sample(range(1, 59), total))
        succ_positions = set(rng.sample(range(total), n_succ)) if n_succ else set()
        for i, off in enumerate(offsets):
            acct = (i % n_accts) + 1
            etype = "login.success" if i in succ_positions else "login.failure"
            specs.append((acct, etype, off))
        label, reason = "1", "SC-05: kegagalan tersebar ke >=5 akun dalam satu window (sweep)"

    elif family == "threshold_borderline":
        sub = rng.choice(("suspicious_near_threshold", "normal_near_threshold", "ambiguous"))
        if sub == "suspicious_near_threshold":
            n_fail = rng.randint(7, 9)
            n_succ = rng.randint(0, 1)
            offsets = sorted(rng.sample(range(1, 58), n_fail + n_succ))
            for i, off in enumerate(offsets):
                etype = "login.success" if (n_succ and i == len(offsets) - 1) else "login.failure"
                specs.append((1, etype, off))
            label, reason = "1", "SC-06: streak gagal tinggi (7-9x) di bawah ambang rules statis"
        elif sub == "normal_near_threshold":
            n_fail = rng.randint(3, 5)
            n_succ = rng.randint(5, 8)
            offsets = sorted(rng.sample(range(1, 58), n_fail + n_succ))
            fail_pos = set(rng.sample(range(len(offsets)), n_fail))
            for i, off in enumerate(offsets):
                specs.append(((i % 3) + 1, "login.failure" if i in fail_pos else "login.success", off))
            label, reason = "0", "SC-06: campuran wajar dengan mayoritas sukses"
        else:
            n_fail = rng.randint(5, 6)
            n_succ = rng.randint(3, 4)
            offsets = sorted(rng.sample(range(1, 58), n_fail + n_succ))
            fail_pos = set(rng.sample(range(len(offsets)), n_fail))
            for i, off in enumerate(offsets):
                specs.append(((i % 2) + 1, "login.failure" if i in fail_pos else "login.success", off))
            label, reason = "", "SC-06: kasus ambigu di batas rubrik (unknown, tidak dipaksa 0)"
    else:
        raise ValueError(f"Keluarga skenario tidak dikenal: {family}")

    events: list[dict[str, Any]] = []
    for seq_idx, (acct_idx, etype, offset_s) in enumerate(specs, start=1):
        seq = win_idx * 100 + seq_idx
        occurred = iso_z(win_start + timedelta(seconds=offset_s))
        acct_tok = _hex_token(f"acct:{run_idx}:{acct_idx}")
        evt_id = _det_uuid(f"evt:{run_idx}:{win_idx}:{seq_idx}")
        events.append(
            build_event(
                source_id=source_id,
                stream_id=stream_id,
                sequence=seq,
                occurred_at=occurred,
                event_type=etype,
                account_token=acct_tok,
                client_token=client_token,
                reason_code="SUCCESS" if etype == "login.success" else "INVALID_CREDENTIALS",
                event_id=evt_id,
            )
        )
    return events, label, reason


def generate_synthetic_dataset(
    *,
    n_runs: int = 60,
    seed: int = 42,
    source_id: str = "login-lab-a",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Bangun dataset sintetis terlabel (>=300 snapshot, >=50 run) + manifest dataset card."""
    if n_runs < 15:
        raise ValueError("n_runs minimal 15 agar setiap split mendapat kedua kelas")
    rng = random.Random(seed)
    base_time = datetime(2026, 10, 1, 0, 0, 0, tzinfo=timezone.utc)
    rows: list[dict[str, Any]] = []
    sample_records: list[dict[str, Any]] = []
    scenario_counts: dict[str, int] = {f: 0 for f in SCENARIO_FAMILIES}
    label_counts = {"0": 0, "1": 0, "unknown": 0}
    seen_identities: set[tuple[str, str, int]] = set()

    for run_idx in range(1, n_runs + 1):
        run_id = f"run-{run_idx:03d}"
        # Setiap run berisi 6 window independen yang mencakup semua keluarga skenario (shuffled)
        families = list(SCENARIO_FAMILIES)
        rng.shuffle(families)
        for win_idx, family in enumerate(families, start=1):
            win_start = base_time + timedelta(hours=run_idx, minutes=win_idx * 2)
            events, label, reason = _make_scenario_events(
                family=family,
                run_idx=run_idx,
                win_idx=win_idx,
                win_start=win_start,
                rng=rng,
                source_id=source_id,
            )
            features = compute_features(events)
            sid = snapshot_id(source_id, events[0]["stream_id"], events[0]["client_token"], iso_z(win_start))
            sample_id = f"{run_id}-w{win_idx:02d}"
            identity = (run_id, sid, 1)
            if identity in seen_identities:
                raise AssertionError("duplicate snapshot identity generated")
            seen_identities.add(identity)

            row: dict[str, Any] = {
                "sample_id": sample_id,
                "run_id": run_id,
                "snapshot_id": sid,
                "revision": 1,
                "label": label,
            }
            for fname in FEATURE_NAMES:
                row[fname] = features[fname]
            rows.append(row)

            scenario_counts[family] += 1
            label_counts[label if label in ("0", "1") else "unknown"] += 1
            snapshot_hash = hashlib.sha256(canonical_json({
                "snapshot_id": sid,
                "revision": 1,
                "features": features,
                "event_digests": [e["event_digest"] for e in events],
            })).hexdigest()
            sample_records.append({
                "sample_id": sample_id,
                "run_id": run_id,
                "snapshot_id": sid,
                "revision": 1,
                "scenario_family": family,
                "scenario_code": SCENARIO_CODES[family],
                "label": label if label in ("0", "1") else "unknown",
                "label_reason": reason,
                "reviewer": "integrator-rubric-v1",
                "snapshot_hash": snapshot_hash,
                "event_hashes": [e["event_digest"] for e in events],
            })

    # Audit >= 20% setiap kelas + seluruh kasus unknown/ambigu (ML-01)
    by_label: dict[str, list[str]] = {"0": [], "1": [], "unknown": []}
    for rec in sample_records:
        by_label[rec["label"]].append(rec["sample_id"])
    audit_ids: dict[str, list[str]] = {
        "0": by_label["0"][: max(1, math.ceil(0.20 * len(by_label["0"])))],
        "1": by_label["1"][: max(1, math.ceil(0.20 * len(by_label["1"])))],
        "unknown": list(by_label["unknown"]),
    }

    manifest = {
        "schema_version": FEATURE_VERSION,
        "seed": seed,
        "n_runs": n_runs,
        "n_samples": len(rows),
        "scenario_counts": scenario_counts,
        "label_counts": label_counts,
        "audit_sample_ids": audit_ids,
        "notes": "Dataset sintetis offline untuk demonstrasi LogLab; bukan traffic dunia nyata.",
        "samples": sample_records,
    }
    return rows, manifest


def write_dataset_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> str:
    """Tulis CSV training dengan baris akhir LF eksplisit dan kembalikan SHA-256 hex."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_COLUMNS), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            out_row = {col: row[col] for col in CSV_COLUMNS}
            writer.writerow(out_row)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_dataset_csv(path: Path) -> list[dict[str, Any]]:
    """Baca CSV dataset dan validasi seluruh kolom, tipe, serta rentang fitur."""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != CSV_COLUMNS:
            raise ValueError(f"Kolom CSV tidak sesuai kontrak ML-02: {reader.fieldnames}")
        for idx, raw in enumerate(reader, start=2):
            label = raw["label"].strip()
            if label not in ("", "0", "1"):
                raise ValueError(f"Baris {idx}: label tidak valid ({label!r}); harus 0, 1, atau kosong")
            parsed: dict[str, Any] = {
                "sample_id": raw["sample_id"].strip(),
                "run_id": raw["run_id"].strip(),
                "snapshot_id": raw["snapshot_id"].strip(),
                "revision": int(raw["revision"]),
                "label": label,
            }
            if not parsed["sample_id"] or not parsed["run_id"] or not parsed["snapshot_id"]:
                raise ValueError(f"Baris {idx}: metadata sample/run/snapshot kosong")
            for fname in FEATURE_NAMES:
                val_str = raw[fname].strip()
                if fname in ("failure_ratio", "active_span_seconds"):
                    parsed[fname] = float(val_str)
                else:
                    parsed[fname] = int(val_str)
            # Validasi ulang melalui compute/validate schema runtime agar zero train-runtime drift
            from .features import validate_features
            validate_features({fname: parsed[fname] for fname in FEATURE_NAMES})
            rows.append(parsed)
    return rows


@dataclass(frozen=True)
class DatasetSplit:
    train: list[dict[str, Any]]
    validation: list[dict[str, Any]]
    test: list[dict[str, Any]]
    unknown: list[dict[str, Any]]
    manifest: dict[str, Any]


def split_dataset(
    rows: Sequence[Mapping[str, Any]],
    *,
    seed: int = 42,
    dataset_sha256: str = "",
) -> DatasetSplit:
    """Split grup 60/20/20 berdasar `run_id` tanpa kebocoran dan cek kedua kelas di tiap partisi (ML-02)."""
    labeled = [dict(r) for r in rows if r["label"] in ("0", "1")]
    unknown = [dict(r) for r in rows if r["label"] == ""]
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in labeled:
        groups.setdefault(row["run_id"], []).append(row)

    run_ids = sorted(groups)
    n_groups = len(run_ids)
    if n_groups < 5:
        raise ValueError("Butuh minimal 5 run_id untuk split 60/20/20")
    n_test = math.ceil(0.2 * n_groups)
    n_val = math.ceil(0.2 * n_groups)
    n_train = n_groups - n_test - n_val
    if n_train < 1:
        raise ValueError("Jumlah grup tidak cukup untuk train/validation/test")

    rng = random.Random(seed)
    for attempt in range(32):
        shuffled = list(run_ids)
        rng.shuffle(shuffled)
        test_runs = set(shuffled[:n_test])
        val_runs = set(shuffled[n_test:n_test + n_val])
        train_runs = set(shuffled[n_test + n_val:])

        train = [r for rid in sorted(train_runs) for r in groups[rid]]
        val = [r for rid in sorted(val_runs) for r in groups[rid]]
        test = [r for rid in sorted(test_runs) for r in groups[rid]]
        if all({r["label"] for r in part} == {"0", "1"} for part in (train, val, test)):
            break
    else:
        raise ValueError("Tidak ditemukan split 60/20/20 yang memuat kedua kelas pada semua partisi")

    check_no_overlap(train, val, test)
    manifest = {
        "seed": seed,
        "dataset_sha256": dataset_sha256,
        "group_key": "run_id",
        "counts": {
            "total_labeled": len(labeled),
            "unknown_excluded_from_fit": len(unknown),
            "train": len(train),
            "validation": len(val),
            "test": len(test),
            "groups_total": n_groups,
            "groups_train": len(train_runs),
            "groups_validation": len(val_runs),
            "groups_test": len(test_runs),
        },
        "ratios_actual": {
            "train": round(len(train_runs) / n_groups, 4),
            "validation": round(len(val_runs) / n_groups, 4),
            "test": round(len(test_runs) / n_groups, 4),
        },
        "runs": {
            "train": sorted(train_runs),
            "validation": sorted(val_runs),
            "test": sorted(test_runs),
        },
        "overlap_check_passed": True,
    }
    return DatasetSplit(train=train, validation=val, test=test, unknown=unknown, manifest=manifest)


def check_no_overlap(
    train: Sequence[Mapping[str, Any]],
    validation: Sequence[Mapping[str, Any]],
    test: Sequence[Mapping[str, Any]],
) -> None:
    """Pastikan tidak ada run_id, sample_id, maupun (snapshot_id, revision) yang bocor lintas split."""
    parts = (("train", train), ("validation", validation), ("test", test))
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            name_a, part_a = parts[i]
            name_b, part_b = parts[j]
            runs_overlap = {r["run_id"] for r in part_a} & {r["run_id"] for r in part_b}
            if runs_overlap:
                raise ValueError(f"Kebocoran run_id antara {name_a} dan {name_b}: {sorted(runs_overlap)[:3]}")
            samples_overlap = {r["sample_id"] for r in part_a} & {r["sample_id"] for r in part_b}
            if samples_overlap:
                raise ValueError(f"Kebocoran sample_id antara {name_a} dan {name_b}")
            snaps_overlap = {(r["snapshot_id"], r["revision"]) for r in part_a} & {
                (r["snapshot_id"], r["revision"]) for r in part_b
            }
            if snaps_overlap:
                raise ValueError(f"Kebocoran snapshot/revision antara {name_a} dan {name_b}")
