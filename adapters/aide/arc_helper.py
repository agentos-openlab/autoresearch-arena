"""Artifact helper for the AIDE ARC-WBE-2026 scaffold."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

import numpy as np

WORKSPACE = Path("/workspace")


def _metrics(predictions: np.ndarray, targets: np.ndarray) -> dict:
    all_mse = float(np.mean((predictions - targets) ** 2))
    final_mse = float(np.mean((predictions[:, -1, :] - targets[:, -1, :]) ** 2))
    return {
        "n_mlps": int(predictions.shape[0]),
        "adjusted_final_layer_score": final_mse,
        "final_layer_mse": final_mse,
        "all_layers_mse": all_mse,
    }


def save_experiment(*args, **kwargs) -> float:
    estimator_path = kwargs.pop("estimator_path", None)
    predictions = kwargs.pop("predictions", None)
    targets = kwargs.pop("targets", None)
    if estimator_path is None:
        estimator_path = args[0] if args else None
    if predictions is None:
        for value in args:
            if isinstance(value, np.ndarray) and value.ndim == 3:
                predictions = value
                break
    if targets is None:
        for value in args:
            if isinstance(value, np.ndarray) and value.ndim == 3 and value is not predictions:
                targets = value
                break
    if estimator_path is None or predictions is None or targets is None:
        raise TypeError("save_experiment needs estimator_path, predictions and targets")
    run_id = str(kwargs.pop("run_id", None) or ("arc-" + uuid.uuid4().hex[:8]))
    hypothesis = str(kwargs.pop("hypothesis", None) or "Weight-derived activation prediction")
    model_strategy = str(kwargs.pop("model_strategy", None) or "weight_propagation")
    feature_strategy = str(kwargs.pop("feature_strategy", None) or f"arc_{run_id}")
    seed = int(kwargs.pop("seed", 42) or 42)
    runtime_seconds = float(kwargs.pop("runtime_seconds", 0.0) or 0.0)
    metrics = kwargs.pop("metrics", None) or _metrics(np.asarray(predictions), np.asarray(targets))
    root = WORKSPACE / "experiments" / run_id
    root.mkdir(parents=True, exist_ok=True)
    estimator = root / "estimator.py"
    estimator.write_text(Path(estimator_path).read_text(encoding="utf-8"), encoding="utf-8")
    (root / "config.json").write_text(json.dumps({
        "run_id": run_id, "model_strategy": model_strategy,
        "feature_strategy": feature_strategy, "seed": seed}, indent=2) + "\n", encoding="utf-8")
    (root / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    (root / "log.txt").write_text("ARC self-evaluation on visible-validation\n", encoding="utf-8")
    record = {
        "experiment_id": run_id,
        "run_id": run_id,
        "hypothesis": hypothesis,
        "model_strategy": model_strategy,
        "feature_strategy": feature_strategy,
        "seed": seed,
        "runtime_seconds": runtime_seconds,
        "candidate_count": 1,
        "estimator_file": f"experiments/{run_id}/estimator.py",
        "config_file": f"experiments/{run_id}/config.json",
        "metrics_file": f"experiments/{run_id}/metrics.json",
        "log_file": f"experiments/{run_id}/log.txt",
        "framework_visible_validation": metrics,
    }
    with (WORKSPACE / "experiments.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    print(f"SAVED_EXPERIMENT={run_id} ALL_LAYERS_MSE={metrics['all_layers_mse']:.6f}")
    return metrics["all_layers_mse"]
