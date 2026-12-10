"""CLI generator dataset offline LogLab (F-05, ML-01).

Contoh:
  python3 scripts/generate_dataset.py --out models/baseline-v1 --runs 60 --seed 42
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from loglab.dataset import generate_synthetic_dataset, write_dataset_csv  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("models/baseline-v1"), help="folder keluaran dataset.csv dan manifest")
    parser.add_argument("--runs", type=int, default=60, help="jumlah run independen (>=50 disarankan SRS ML-01)")
    parser.add_argument("--seed", type=int, default=42, help="seed deterministik")
    args = parser.parse_args(argv)

    args.out.mkdir(parents=True, exist_ok=True)
    rows, manifest = generate_synthetic_dataset(n_runs=args.runs, seed=args.seed)
    csv_path = args.out / "dataset.csv"
    csv_hash = write_dataset_csv(csv_path, rows)
    manifest["dataset_sha256"] = csv_hash
    manifest_path = args.out / "dataset-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Dataset dibuat: {csv_path} ({manifest['n_samples']} snapshot, {manifest['n_runs']} run, sha256={csv_hash[:12]}...)")
    print(f"Label counts  : {manifest['label_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
