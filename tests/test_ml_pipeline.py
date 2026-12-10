"""Tes pipeline ML offline (F-05, ML-01..ML-05) dan paket baseline models/baseline-v1."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from loglab.contract import ROOT
from loglab.dataset import (SCENARIO_FAMILIES, check_no_overlap,
                            generate_synthetic_dataset, load_dataset_csv,
                            split_dataset, write_dataset_csv)
from loglab.features import FEATURE_NAMES
from loglab.model import load_model, predict
from loglab.testing import fixture
from loglab.training import evaluate_predictions, train_and_package


class DatasetAndSplitTests(unittest.TestCase):
    def test_synthetic_dataset_meets_ml01_volume_and_six_families(self):
        rows, manifest = generate_synthetic_dataset(n_runs=55, seed=42)
        self.assertGreaterEqual(len(rows), 300)
        self.assertEqual(manifest["n_runs"], 55)
        self.assertEqual(set(manifest["scenario_counts"]), set(SCENARIO_FAMILIES))
        self.assertTrue(all(c >= 50 for c in manifest["scenario_counts"].values()))
        # Audit mencakup >=20% sampel berlabel dan semua unknown
        self.assertEqual(len(manifest["audit_sample_ids"]["unknown"]), manifest["label_counts"]["unknown"])

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "dataset.csv"
            write_dataset_csv(csv_path, rows)
            raw = csv_path.read_bytes()
            self.assertNotIn(b"\r\n", raw)  # LF eksplisit (ML-05)
            reloaded = load_dataset_csv(csv_path)
            self.assertEqual(len(reloaded), len(rows))

    def test_group_split_has_zero_overlap_and_both_classes_per_split(self):
        rows, _ = generate_synthetic_dataset(n_runs=50, seed=42)
        split = split_dataset(rows, seed=42)
        check_no_overlap(split.train, split.validation, split.test)
        for part in (split.train, split.validation, split.test):
            self.assertEqual({r["label"] for r in part}, {"0", "1"})
        # Simulasikan kebocoran harus ditolak
        leaked = list(split.test) + [split.train[0]]
        with self.assertRaises(ValueError):
            check_no_overlap(split.train, split.validation, leaked)


class TrainingAndMetricsTests(unittest.TestCase):
    def test_training_is_deterministic_and_matches_runtime_within_1e8(self):
        rows, _ = generate_synthetic_dataset(n_runs=50, seed=42)
        with tempfile.TemporaryDirectory() as tmp:
            dir_a = Path(tmp) / "run_a"
            dir_b = Path(tmp) / "run_b"
            res_a = train_and_package(rows=rows, out_dir=dir_a, backend="pure", seed=42)
            res_b = train_and_package(rows=rows, out_dir=dir_b, backend="pure", seed=42)

            self.assertLessEqual(res_a["max_parity_diff"], 1e-8)
            pkg_a = load_model(dir_a / "model.json")
            pkg_b = load_model(dir_b / "model.json")
            self.assertEqual(pkg_a.threshold, pkg_b.threshold)
            for ca, cb in zip(pkg_a.coefficients, pkg_b.coefficients):
                self.assertAlmostEqual(ca, cb, delta=1e-8)
            sample = {k: rows[0][k] for k in FEATURE_NAMES}
            self.assertAlmostEqual(predict(pkg_a, sample)["score"], predict(pkg_b, sample)["score"], delta=1e-8)

    def test_abstain_metrics_and_zero_denominator_reasons(self):
        records = [
            {"run_id": "r1", "y_true": 1, "y_pred": 1, "score": 0.9, "eligible": True},
            {"run_id": "r1", "y_true": 1, "y_pred": None, "score": None, "eligible": True},  # UP
            {"run_id": "r2", "y_true": 0, "y_pred": None, "score": None, "eligible": True},  # UN
            {"run_id": "r2", "y_true": None, "y_pred": 0, "score": 0.1, "eligible": True},  # unknown
            {"run_id": "r2", "y_true": 0, "y_pred": 0, "score": 0.2, "eligible": False},    # ineligible
        ]
        ev = evaluate_predictions(records, seed=42)
        self.assertEqual(ev["counts"], {"tp": 1, "fp": 0, "tn": 0, "fn": 0, "up": 1, "un": 1, "unknown": 1, "ineligible": 1})
        self.assertAlmostEqual(ev["metrics"]["effective_recall"], 0.5)
        self.assertAlmostEqual(ev["metrics"]["coverage"], 1 / 3, places=5)
        self.assertIn("fpr", ev["undefined_reasons"])
        self.assertEqual(ev["bootstrap_95_ci"]["resamples"], 1000)


class FrozenBaselineModelTests(unittest.TestCase):
    def test_baseline_model_package_loads_and_matches_prediction_fixture(self):
        model_dir = ROOT / "models" / "baseline-v1"
        pkg = load_model(model_dir / "model.json", model_dir / "model.json.sha256")
        expected = fixture("model-predictions")
        self.assertEqual(pkg.model_hash, expected["model_sha256"])
        self.assertEqual(pkg.model_version, expected["model_version"])
        for case in expected["cases"]:
            actual = predict(pkg, case["features"])
            self.assertEqual(actual["label"], case["expected_label"])
            self.assertAlmostEqual(actual["score"], case["expected_score"], delta=1e-8)


if __name__ == "__main__":
    unittest.main()
