"""Training offline StandardScaler -> LogisticRegression, evaluasi ML/Rules/Dummy, dan ekspor paket (ML-03..ML-05).

Mendukung backend `pure` (solver Newton-Raphson eksak pada objektif konveks L2-regularized tanpa
dependency eksternal di luar stdlib) dan `sklearn` bila scikit-learn terpasang via `requirements-ml.in`.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
import random
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from .analysis import evaluate_rules
from .dataset import DatasetSplit, split_dataset
from .events import canonical_json
from .features import FEATURE_NAMES, FEATURE_VERSION
from .model import load_model, predict

SEED = 42
THRESHOLDS = tuple(round(0.05 * i, 2) for i in range(1, 20))


def _solve_linear(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Gaussian elimination dengan partial pivoting untuk sistem NxN kecil (N=8)."""
    n = len(rhs)
    a = [list(row) + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        a[col], a[pivot] = a[pivot], a[col]
        diag = a[col][col]
        if abs(diag) < 1e-15:
            raise ValueError("Hessian singular saat training Logistic Regression")
        for j in range(col, n + 1):
            a[col][j] /= diag
        for r in range(n):
            if r != col and a[r][col] != 0.0:
                factor = a[r][col]
                for j in range(col, n + 1):
                    a[r][j] -= factor * a[col][j]
    return [a[i][n] for i in range(n)]


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def fit_standard_scaler(x_rows: Sequence[Sequence[float]]) -> tuple[list[float], list[float]]:
    if not x_rows:
        raise ValueError("x_rows kosong")
    n = len(x_rows)
    d = len(x_rows[0])
    means = [sum(row[j] for row in x_rows) / n for j in range(d)]
    scales: list[float] = []
    for j in range(d):
        var = sum((row[j] - means[j]) ** 2 for row in x_rows) / n
        scales.append(math.sqrt(var) if var > 0.0 else 1.0)
    return means, scales


def _transform(x_rows: Sequence[Sequence[float]], means: Sequence[float], scales: Sequence[float]) -> list[list[float]]:
    return [[(row[j] - means[j]) / scales[j] for j in range(len(means))] for row in x_rows]


def _balanced_weights(y: Sequence[int]) -> list[float]:
    n = len(y)
    c1 = sum(1 for v in y if v == 1)
    c0 = n - c1
    if c0 == 0 or c1 == 0:
        raise ValueError("Data train harus memuat kedua kelas 0 dan 1")
    w0 = n / (2.0 * c0)
    w1 = n / (2.0 * c1)
    return [w1 if v == 1 else w0 for v in y]


def fit_logistic_pure(
    x_scaled: Sequence[Sequence[float]],
    y: Sequence[int],
    *,
    c_reg: float = 1.0,
    max_iter: int = 1000,
    tol: float = 1e-12,
) -> tuple[list[float], float]:
    """Optimasi persis L2-regularized balanced log-loss dengan Newton-Raphson + Armijo line search."""
    d = len(x_scaled[0])
    weights = _balanced_weights(y)
    inv_c = 1.0 / c_reg
    params = [0.0] * (d + 1)  # params[:d] = coef, params[d] = intercept

    def objective(p: Sequence[float]) -> float:
        reg = 0.5 * inv_c * sum(p[j] * p[j] for j in range(d))
        loss = 0.0
        for row, yi, wi in zip(x_scaled, y, weights):
            z = p[d] + sum(p[j] * row[j] for j in range(d))
            # log(1 + exp(z)) stabil secara numerik
            if z > 0:
                softplus = z + math.log1p(math.exp(-z))
            else:
                softplus = math.log1p(math.exp(z))
            loss += wi * (softplus - yi * z)
        return reg + loss

    cur_loss = objective(params)
    for _ in range(min(max_iter, 100)):
        grad = [inv_c * params[j] for j in range(d)] + [0.0]
        hess = [[inv_c if i == j else 0.0 for j in range(d + 1)] for i in range(d + 1)]
        hess[d][d] = 1e-12  # stabilisasi kecil pada baris intercept

        for row, yi, wi in zip(x_scaled, y, weights):
            z = params[d] + sum(params[j] * row[j] for j in range(d))
            prob = _sigmoid(z)
            diff = wi * (prob - yi)
            w_curv = wi * prob * (1.0 - prob)
            for j in range(d):
                grad[j] += diff * row[j]
            grad[d] += diff
            aug = list(row) + [1.0]
            for i in range(d + 1):
                ai = w_curv * aug[i]
                for j in range(i, d + 1):
                    hess[i][j] += ai * aug[j]
        for i in range(d + 1):
            for j in range(i):
                hess[i][j] = hess[j][i]

        if max(abs(g) for g in grad) < tol:
            break
        step = _solve_linear(hess, [-g for g in grad])
        slope = sum(g * s for g, s in zip(grad, step))
        alpha = 1.0
        while alpha > 1e-12:
            cand = [params[i] + alpha * step[i] for i in range(d + 1)]
            cand_loss = objective(cand)
            if cand_loss <= cur_loss + 1e-4 * alpha * slope:
                params = cand
                cur_loss = cand_loss
                break
            alpha *= 0.5
        if max(abs(alpha * s) for s in step) < tol:
            break
    return params[:d], params[d]


def fit_logistic_sklearn(
    x_rows: Sequence[Sequence[float]],
    y: Sequence[int],
    *,
    c_reg: float = 1.0,
    max_iter: int = 1000,
    seed: int = SEED,
) -> tuple[list[float], list[float], list[float], float]:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(x_rows)
    clf = LogisticRegression(C=c_reg, class_weight="balanced", solver="lbfgs", max_iter=max_iter, random_state=seed)
    clf.fit(x_scaled, y)
    return (
        [float(v) for v in scaler.mean_],
        [float(v) if float(v) > 0 else 1.0 for v in scaler.scale_],
        [float(v) for v in clf.coef_[0]],
        float(clf.intercept_[0]),
    )


def _row_vector(row: Mapping[str, Any]) -> list[float]:
    return [float(row[name]) for name in FEATURE_NAMES]


def _predict_prob(
    mean: Sequence[float],
    scale: Sequence[float],
    coef: Sequence[float],
    intercept: float,
    row: Mapping[str, Any],
) -> float:
    vec = _row_vector(row)
    z = intercept + sum(c * ((x - m) / s) for c, x, m, s in zip(coef, vec, mean, scale))
    return _sigmoid(z)


def select_threshold(
    val_rows: Sequence[Mapping[str, Any]],
    mean: Sequence[float],
    scale: Sequence[float],
    coef: Sequence[float],
    intercept: float,
) -> tuple[float, list[dict[str, float]]]:
    """Pilih threshold 0.05..0.95 step 0.05 pada validation berdasarkan F1 suspicious (seri -> lebih tinggi)."""
    y_true = [int(r["label"]) for r in val_rows]
    probs = [_predict_prob(mean, scale, coef, intercept, r) for r in val_rows]
    best_thresh = 0.5
    best_f1 = -1.0
    sweep: list[dict[str, float]] = []
    for thresh in THRESHOLDS:
        preds = [1 if p >= thresh else 0 for p in probs]
        tp = sum(1 for yt, yp in zip(y_true, preds) if yt == 1 and yp == 1)
        fp = sum(1 for yt, yp in zip(y_true, preds) if yt == 0 and yp == 1)
        fn = sum(1 for yt, yp in zip(y_true, preds) if yt == 1 and yp == 0)
        denom = 2 * tp + fp + fn
        f1 = (2.0 * tp / denom) if denom > 0 else 0.0
        sweep.append({"threshold": thresh, "f1_suspicious": round(f1, 6)})
        if f1 > best_f1 + 1e-12 or (abs(f1 - best_f1) <= 1e-12 and thresh > best_thresh):
            best_f1 = f1
            best_thresh = thresh
    return best_thresh, sweep


def _div(num: float, den: float, reason: str, undefined: dict[str, str], metric: str) -> float | None:
    if den == 0:
        undefined[metric] = reason
        return None
    return round(num / den, 6)


def _average_precision(y_true: Sequence[int], scores: Sequence[float]) -> tuple[float | None, str | None]:
    paired = [(yt, sc) for yt, sc in zip(y_true, scores) if sc is not None]
    if not paired:
        return None, "no_valid_scores"
    pos = sum(1 for yt, _ in paired if yt == 1)
    neg = sum(1 for yt, _ in paired if yt == 0)
    if pos == 0 or neg == 0:
        return None, "requires_both_classes_in_valid_scores"
    ordered = sorted(paired, key=lambda item: item[1], reverse=True)
    tp = fp = 0
    ap = 0.0
    prev_recall = 0.0
    for yt, _ in ordered:
        if yt == 1:
            tp += 1
        else:
            fp += 1
        precision = tp / (tp + fp)
        recall = tp / pos
        ap += (recall - prev_recall) * precision
        prev_recall = recall
    return round(ap, 6), None


def evaluate_predictions(records: Sequence[Mapping[str, Any]], *, seed: int = SEED) -> dict[str, Any]:
    """Hitung metrik ML-04 lengkap (termasuk abstain UP/UN, coverage, AP, per-run, bootstrap 95% CI)."""
    tp = fp = tn = fn = up = un = unknown = ineligible = 0
    per_run: dict[str, dict[str, int]] = {}
    valid_y: list[int] = []
    valid_scores: list[float] = []

    for rec in records:
        rid = str(rec["run_id"])
        bucket = per_run.setdefault(rid, {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "up": 0, "un": 0})
        if rec.get("eligible", True) is False:
            ineligible += 1
            continue
        yt = rec.get("y_true")
        if yt not in (0, 1):
            unknown += 1
            continue
        yp = rec.get("y_pred")
        if yp not in (0, 1):
            if yt == 1:
                up += 1
                bucket["up"] += 1
            else:
                un += 1
                bucket["un"] += 1
            continue
        if rec.get("score") is not None:
            valid_y.append(yt)
            valid_scores.append(float(rec["score"]))
        if yt == 1 and yp == 1:
            tp += 1; bucket["tp"] += 1
        elif yt == 0 and yp == 1:
            fp += 1; bucket["fp"] += 1
        elif yt == 0 and yp == 0:
            tn += 1; bucket["tn"] += 1
        else:
            fn += 1; bucket["fn"] += 1

    eligible_total = tp + fp + tn + fn + up + un
    answered = tp + fp + tn + fn
    undefined: dict[str, str] = {}

    precision = _div(tp, tp + fp, "no_positive_predictions", undefined, "precision")
    effective_recall = _div(tp, tp + fn + up, "no_positive_ground_truth", undefined, "effective_recall")
    conditional_recall = _div(tp, tp + fn, "no_answered_positive_ground_truth", undefined, "conditional_recall")
    coverage = _div(answered, eligible_total, "no_eligible_samples", undefined, "coverage")
    f1_suspicious = _div(2 * tp, 2 * tp + fp + fn, "no_tp_fp_or_fn", undefined, "f1_suspicious")
    f1_normal = _div(2 * tn, 2 * tn + fn + fp, "no_tn_fn_or_fp", undefined, "f1_normal")
    macro_f1 = round((f1_suspicious + f1_normal) / 2.0, 6) if (f1_suspicious is not None and f1_normal is not None) else None
    if macro_f1 is None and "macro_f1" not in undefined:
        undefined["macro_f1"] = "component_f1_undefined"
    accuracy = _div(tp + tn, answered, "no_answered_samples", undefined, "accuracy")
    fpr = _div(fp, fp + tn, "no_answered_negative_ground_truth", undefined, "fpr")
    ap, ap_reason = _average_precision(valid_y, valid_scores)
    if ap is None and ap_reason:
        undefined["average_precision"] = ap_reason

    # 1.000-resample group bootstrap 95% CI berdasarkan run_id (ML-04)
    run_keys = sorted(per_run)
    boot_f1: list[float] = []
    boot_rec: list[float] = []
    boot_undef_f1 = 0
    boot_undef_rec = 0
    if run_keys:
        rng = random.Random(seed)
        n_runs = len(run_keys)
        for _ in range(1000):
            btp = bfp = bfn = bup = 0
            for rk in rng.choices(run_keys, k=n_runs):
                c = per_run[rk]
                btp += c["tp"]; bfp += c["fp"]; bfn += c["fn"]; bup += c["up"]
            d_f1 = 2 * btp + bfp + bfn
            if d_f1 > 0:
                boot_f1.append(2.0 * btp / d_f1)
            else:
                boot_undef_f1 += 1
            d_rec = btp + bfn + bup
            if d_rec > 0:
                boot_rec.append(btp / d_rec)
            else:
                boot_undef_rec += 1

    def _ci(vals: list[float], undef_n: int) -> dict[str, Any]:
        if not vals:
            return {"low": None, "high": None, "undefined_resamples": undef_n}
        s = sorted(vals)
        return {
            "low": round(s[int(0.025 * len(s))], 6),
            "high": round(s[min(len(s) - 1, int(0.975 * len(s)))], 6),
            "undefined_resamples": undef_n,
        }

    return {
        "counts": {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "up": up, "un": un, "unknown": unknown, "ineligible": ineligible},
        "metrics": {
            "precision": precision,
            "effective_recall": effective_recall,
            "conditional_recall": conditional_recall,
            "coverage": coverage,
            "f1_suspicious": f1_suspicious,
            "macro_f1": macro_f1,
            "accuracy": accuracy,
            "fpr": fpr,
            "average_precision": ap,
        },
        "undefined_reasons": undefined,
        "bootstrap_95_ci": {
            "resamples": 1000,
            "seed": seed,
            "f1_suspicious": _ci(boot_f1, boot_undef_f1),
            "effective_recall": _ci(boot_rec, boot_undef_rec),
        },
        "per_run": per_run,
    }


def _git_info(repo_root: Path) -> dict[str, Any]:
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=repo_root, capture_output=True, text=True, check=True).stdout.strip())
        return {"commit": commit, "dirty": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def train_and_package(
    *,
    rows: Sequence[Mapping[str, Any]],
    out_dir: Path,
    dataset_sha256: str = "",
    split: DatasetSplit | None = None,
    model_version: str = "lr-baseline-1.0.0",
    backend: str = "auto",
    seed: int = SEED,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Latih model dari split train/val, uji pada test bersama rules & dummy, cek paritas <1e-8, dan ekspor paket."""
    out_dir.mkdir(parents=True, exist_ok=True)
    split = split or split_dataset(rows, seed=seed, dataset_sha256=dataset_sha256)
    x_train = [_row_vector(r) for r in split.train]
    y_train = [int(r["label"]) for r in split.train]

    chosen_backend = backend
    if chosen_backend == "auto":
        try:
            import sklearn  # noqa: F401
            chosen_backend = "sklearn"
        except ImportError:
            chosen_backend = "pure"

    if chosen_backend == "sklearn":
        mean, scale, coef, intercept = fit_logistic_sklearn(x_train, y_train, c_reg=1.0, max_iter=1000, seed=seed)
    elif chosen_backend == "pure":
        mean, scale = fit_standard_scaler(x_train)
        x_scaled = _transform(x_train, mean, scale)
        coef, intercept = fit_logistic_pure(x_scaled, y_train, c_reg=1.0, max_iter=1000)
    else:
        raise ValueError(f"Backend training tidak dikenal: {backend}")

    threshold, threshold_sweep = select_threshold(split.validation, mean, scale, coef, intercept)
    split_sha256 = hashlib.sha256(canonical_json(split.manifest)).hexdigest()

    payload = {
        "model_version": model_version,
        "schema_version": FEATURE_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "scaler": {"mean": mean, "scale": scale},
        "coefficients": coef,
        "intercept": intercept,
        "threshold": threshold,
        "dataset_sha256": dataset_sha256,
        "split_sha256": split_sha256,
    }
    model_path = out_dir / "model.json"
    checksum_path = out_dir / "model.json.sha256"
    model_bytes = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    model_path.write_bytes(model_bytes)
    model_hash = hashlib.sha256(model_bytes).hexdigest()
    checksum_path.write_text(f"{model_hash}  model.json\n", encoding="ascii", newline="\n")

    # Verifikasi paritas train vs runtime loader + predict() hingga toleransi 1e-8 (ML-03, ML-05)
    pkg = load_model(model_path, checksum_path)
    majority_label = 1 if sum(y_train) * 2 >= len(y_train) else 0

    ml_records: list[dict[str, Any]] = []
    rules_records: list[dict[str, Any]] = []
    dummy_records: list[dict[str, Any]] = []
    fixture_cases: list[dict[str, Any]] = []
    max_parity_diff = 0.0

    for row in [*split.test, *split.unknown]:
        features = {fname: row[fname] for fname in FEATURE_NAMES}
        yt = int(row["label"]) if row["label"] in ("0", "1") else None
        train_prob = _predict_prob(mean, scale, coef, intercept, row)
        rt = predict(pkg, features)
        diff = abs(train_prob - rt["score"])
        max_parity_diff = max(max_parity_diff, diff)
        if diff > 1e-8:
            raise AssertionError(f"Train/runtime parity drift {diff} melebihi 1e-8")

        ml_pred = 1 if rt["label"] == "suspicious" else 0
        triggered = evaluate_rules(features)
        rules_pred = 1 if triggered else 0

        ml_records.append({"run_id": row["run_id"], "y_true": yt, "y_pred": ml_pred, "score": rt["score"], "eligible": True})
        rules_records.append({"run_id": row["run_id"], "y_true": yt, "y_pred": rules_pred, "score": float(rules_pred), "eligible": True})
        dummy_records.append({"run_id": row["run_id"], "y_true": yt, "y_pred": majority_label, "score": float(majority_label), "eligible": True})

        if yt is not None and len(fixture_cases) < 6:
            fixture_cases.append({
                "sample_id": row["sample_id"],
                "features": features,
                "expected_score": rt["score"],
                "expected_label": rt["label"],
                "rules_label": "suspicious" if rules_pred == 1 else "normal",
                "ground_truth_label": "suspicious" if yt == 1 else "normal",
            })

    evaluation = {
        "ml": evaluate_predictions(ml_records, seed=seed),
        "rules": evaluate_predictions(rules_records, seed=seed),
        "dummy": evaluate_predictions(dummy_records, seed=seed),
        "majority_class_train": majority_label,
        "max_train_runtime_parity_diff": max_parity_diff,
        "threshold_sweep_validation": threshold_sweep,
    }
    eval_path = out_dir / "eval-report.json"
    eval_path.write_text(json.dumps(evaluation, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    root = repo_root or Path(__file__).resolve().parents[2]
    src_hashes = {
        rel: _file_sha256(root / rel)
        for rel in ("src/loglab/features.py", "src/loglab/model.py", "src/loglab/dataset.py", "src/loglab/training.py")
        if (root / rel).is_file()
    }
    manifest = {
        "model_version": model_version,
        "schema_version": FEATURE_VERSION,
        "model_sha256": model_hash,
        "dataset_sha256": dataset_sha256,
        "split_sha256": split_sha256,
        "backend": chosen_backend,
        "hyperparameters": {"C": 1.0, "class_weight": "balanced", "solver": "lbfgs", "max_iter": 1000, "seed": seed},
        "threshold": threshold,
        "max_train_runtime_parity_diff": max_parity_diff,
        "evaluation_summary": {name: evaluation[name]["metrics"] for name in ("ml", "rules", "dummy")},
        "python_version": platform.python_version(),
        "git": _git_info(root),
        "source_hashes": src_hashes,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }
    (out_dir / "model-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    (out_dir / "split-manifest.json").write_text(
        json.dumps(split.manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    (out_dir / "model-predictions.json").write_text(
        json.dumps(
            {"model_version": model_version, "model_sha256": model_hash, "cases": fixture_cases},
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return {
        "model_path": str(model_path),
        "checksum_path": str(checksum_path),
        "model_sha256": model_hash,
        "threshold": threshold,
        "backend": chosen_backend,
        "max_parity_diff": max_parity_diff,
        "evaluation": evaluation,
    }
