"""CLI training offline StandardScaler + LogisticRegression dan ekspor paket model (F-05, ML-02..ML-05).

Contoh:
  python3 scripts/train_model.py --out models/baseline-v1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from loglab.dataset import (generate_synthetic_dataset, load_dataset_csv,  # noqa: E402
                            split_dataset, write_dataset_csv)
from loglab.training import train_and_package  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, help="CSV dataset (jika kosong, dibuat di <out>/dataset.csv)")
    parser.add_argument("--out", type=Path, default=Path("models/baseline-v1"), help="folder paket model keluaran")
    parser.add_argument("--runs", type=int, default=60, help="jumlah run jika membuat dataset baru")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model-version", default="lr-baseline-1.0.0")
    parser.add_argument("--backend", choices=["auto", "pure", "sklearn"], default="auto")
    args = parser.parse_args(argv)

    args.out.mkdir(parents=True, exist_ok=True)
    if args.dataset and args.dataset.is_file():
        csv_path = args.dataset
        dataset_sha256 = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        rows = load_dataset_csv(csv_path)
    else:
        rows, d_manifest = generate_synthetic_dataset(n_runs=args.runs, seed=args.seed)
        csv_path = args.out / "dataset.csv"
        dataset_sha256 = write_dataset_csv(csv_path, rows)
        d_manifest["dataset_sha256"] = dataset_sha256
        (args.out / "dataset-manifest.json").write_text(
            json.dumps(d_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
        )

    split = split_dataset(rows, seed=args.seed, dataset_sha256=dataset_sha256)
    result = train_and_package(
        rows=rows,
        out_dir=args.out,
        dataset_sha256=dataset_sha256,
        split=split,
        model_version=args.model_version,
        backend=args.backend,
        seed=args.seed,
    )
    ml_metrics = result["evaluation"]["ml"]["metrics"]
    rules_metrics = result["evaluation"]["rules"]["metrics"]
    print(f"Model siap   : {result['model_path']} (sha256={result['model_sha256'][:12]}..., backend={result['backend']})")
    print(f"Threshold    : {result['threshold']} | max parity diff: {result['max_parity_diff']:.2e}")
    print(f"Test ML      : F1={ml_metrics['f1_suspicious']} P={ml_metrics['precision']} R={ml_metrics['effective_recall']} AP={ml_metrics['average_precision']}")
    print(f"Test Rules   : F1={rules_metrics['f1_suspicious']} P={rules_metrics['precision']} R={rules_metrics['effective_recall']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
