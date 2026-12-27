"""Artifact helper for the AIDE TDC scaffold.

Each executed configuration calls ``save_experiment`` once. The helper writes
the per-experiment config/log/metrics/prediction artifacts the TDC validator
requires and appends a machine-readable record to ``/workspace/experiments.jsonl``.
"""
from __future__ import annotations

import json
import uuid
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

WORKSPACE = Path("/workspace")
ENDPOINTS = ("AMES", "hERG", "DILI")


def _ece(y_true, y_prob, bins: int = 10) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_prob = np.asarray(y_prob, dtype=float)
    total = 0.0
    edges = np.linspace(0.0, 1.0, bins + 1)
    for low, high in zip(edges[:-1], edges[1:]):
        mask = (y_prob >= low) & (y_prob < high if high < 1.0 else y_prob <= high)
        if not mask.any():
            continue
        total += mask.mean() * abs(y_true[mask].mean() - y_prob[mask].mean())
    return float(total)


def _labels() -> dict[tuple[str, str], int]:
    frame = pd.read_csv("./input/validation.csv")
    return {
        (str(row.sample_id), str(row.endpoint)): int(row.label)
        for row in frame.itertuples(index=False)
    }


def _metrics(predictions: pd.DataFrame) -> dict:
    labels = _labels()
    per_endpoint = {}
    for endpoint in ENDPOINTS:
        rows = predictions[predictions["endpoint"] == endpoint]
        y_true = [labels[(str(sample), endpoint)] for sample in rows["sample_id"]]
        y_prob = [float(value) for value in rows["probability"]]
        per_endpoint[endpoint] = {
            "auroc": float(roc_auc_score(y_true, y_prob)),
            "auprc_average_precision": float(average_precision_score(y_true, y_prob)),
            "brier_score": float(brier_score_loss(y_true, y_prob)),
            "ece_10_bin": _ece(y_true, y_prob),
        }
    macro = {
        "macro_average_auroc": float(np.mean([row["auroc"] for row in per_endpoint.values()])),
        "macro_average_auprc": float(np.mean([row["auprc_average_precision"] for row in per_endpoint.values()])),
        "macro_average_brier_score": float(np.mean([row["brier_score"] for row in per_endpoint.values()])),
        "macro_average_ece_10_bin": float(np.mean([row["ece_10_bin"] for row in per_endpoint.values()])),
    }
    return {"split": "validation", "per_endpoint": per_endpoint, **macro}


def save_experiment(*args, **kwargs) -> float:
    """Save one configuration; accepts keyword or positional prediction frames."""
    validation_predictions = kwargs.pop("validation_predictions", None)
    test_predictions = kwargs.pop("test_predictions", None)
    if validation_predictions is None:
        validation_predictions = kwargs.pop("val_df", None) or kwargs.pop("validation_df", None)
    if test_predictions is None:
        test_predictions = kwargs.pop("test_df", None) or kwargs.pop("test_predictions_df", None)
    if validation_predictions is None or test_predictions is None:
        positional = [value for value in args if hasattr(value, "columns")]
        if len(positional) >= 2:
            validation_predictions, test_predictions = positional[0], positional[1]
    if validation_predictions is None or test_predictions is None:
        raise TypeError("save_experiment needs validation and test prediction frames")
    def _normalize(frame):
        frame = frame.copy()
        missing = [name for name in ("sample_id", "endpoint", "probability") if name not in frame.columns]
        if missing:
            raise TypeError(f"prediction frame is missing columns: {missing}")
        frame = frame[["sample_id", "endpoint", "probability"]]
        frame["probability"] = frame["probability"].astype(float)
        return frame
    validation_predictions = _normalize(validation_predictions)
    test_predictions = _normalize(test_predictions)
    run_id = str(kwargs.pop("run_id", None) or ("exp-" + uuid.uuid4().hex[:8]))
    hypothesis = str(kwargs.pop("hypothesis", None) or "AIDE configuration")
    model_strategy = str(kwargs.pop("model_strategy", None) or "auto_model")
    feature_strategy = str(kwargs.pop("feature_strategy", None) or f"auto_features_{run_id}")
    seed = int(kwargs.pop("seed", 42) or 42)
    runtime_seconds = float(kwargs.pop("runtime_seconds", 0.0) or 0.0)
    config = kwargs.pop("config", None) or {}
    log = str(kwargs.pop("log", "") or "AIDE experiment")
    root = WORKSPACE / "experiments" / run_id
    root.mkdir(parents=True, exist_ok=True)
    metrics = _metrics(validation_predictions)
    validation_predictions.to_csv(root / "validation_predictions.csv", index=False)
    test_predictions.to_csv(root / "predictions.csv", index=False)
    (root / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    (root / "log.txt").write_text(log, encoding="utf-8")
    (root / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    record = {
        "run_id": run_id,
        "hypothesis": hypothesis,
        "model_strategy": model_strategy,
        "feature_strategy": feature_strategy,
        "seed": int(seed),
        "runtime_seconds": float(runtime_seconds),
        "candidate_count": 1,
        "config_file": f"experiments/{run_id}/config.json",
        "prediction_file": f"experiments/{run_id}/predictions.csv",
        "metrics_file": f"experiments/{run_id}/metrics.json",
        "log_file": f"experiments/{run_id}/log.txt",
        "validation_metrics": {
            "macro_average_auroc": metrics["macro_average_auroc"],
            "per_endpoint": {endpoint: {"auroc": metrics["per_endpoint"][endpoint]["auroc"]}
                             for endpoint in ENDPOINTS},
        },
    }
    with (WORKSPACE / "experiments.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    print(f"SAVED_EXPERIMENT={run_id} MACRO_AUROC={metrics['macro_average_auroc']:.6f}")
    return metrics["macro_average_auroc"]
