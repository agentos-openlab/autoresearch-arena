"""ARC estimator variants for the whestbench grader sandbox."""
from __future__ import annotations

import os
import sys
import time

import numpy as np

WORKSPACE = "/workspace"
sys.path.insert(0, WORKSPACE)
import arc_helper

VARIANT = os.environ.get("ARC_VARIANT", "meanabs")

_SOURCE = '''"""ARC estimator using the whestbench grader's flopscope numpy."""
from flopscope import numpy as fnp


class Estimator:
    def predict(self, mlp):
        weights = mlp.weights
        return PREDICT_EXPR


def build_estimator(**kwargs):
    return Estimator()
'''


def _predictions(weights: np.ndarray) -> np.ndarray:
    w = np.asarray(weights, dtype=np.float64)
    if VARIANT == "std":
        return w.std(axis=2)
    if VARIANT == "maxabs":
        return np.abs(w).max(axis=2)
    if VARIANT == "meanabs_axis1":
        return np.abs(w).mean(axis=1)
    return np.abs(w).mean(axis=2)


def _expression() -> str:
    if VARIANT == "std":
        return "fnp.std(weights, axis=2)"
    if VARIANT == "maxabs":
        return "fnp.max(fnp.abs(weights), axis=2)"
    if VARIANT == "meanabs_axis1":
        return "fnp.mean(fnp.abs(weights), axis=1)"
    return "fnp.mean(fnp.abs(weights), axis=2)"


def main() -> None:
    data = np.load(f"{WORKSPACE}/input/visible.npz")
    weights = data["weights"]
    targets = data["all_layer_means"]
    started = time.time()
    predictions = np.stack([_predictions(weights[index]) for index in range(len(weights))])
    code = _SOURCE.replace("PREDICT_EXPR", _expression())
    candidate = f"{WORKSPACE}/estimator_variant_{VARIANT}.py"
    with open(candidate, "w", encoding="utf-8") as handle:
        handle.write(code)
    arc_helper.save_experiment(
        estimator_path=candidate, predictions=predictions, targets=targets,
        hypothesis="Activation means can be approximated from per-neuron weight statistics.",
        model_strategy=VARIANT, feature_strategy=f"weight_stats_{VARIANT}",
        runtime_seconds=time.time() - started,
    )


if __name__ == "__main__":
    main()
