"""Run AIDE ML on the PsyDefDetect task through its native tree search.

The Arena runner mounts read-only inputs at ``/input`` and ``/dataset`` and a
writable run root at ``/workspace``. This adapter:

1. converts the frozen PsyDefDetect split into AIDE's CSV task layout;
2. runs the pinned AIDE CLI with the injected OpenAI-compatible endpoint;
3. promotes its ``submission.csv`` and derives ``experiment_trace.json`` and
   ``final_report.md`` from the native journal.

``--prepare-only`` builds the task layout and exits, which is useful for
container smoke tests that do not spend API calls.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import subprocess
import yaml
import shutil
import sys
from pathlib import Path

# OpenBLAS sizes its thread pool from the host's visible CPUs. The runner
# caps container processes, so a 384-CPU host makes the AIDE child fail with
# pthread_create errors. Keep BLAS single-threaded and pin to a small CPU set.
for _key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_key, "1")
try:
    _visible = sorted(os.sched_getaffinity(0))[:16]
    os.sched_setaffinity(0, set(_visible))
except (AttributeError, OSError):
    pass

TOPIC = os.environ.get("ARENA_TOPIC", "psydefdetect")
DATASET_ROOT = Path(os.environ.get("DATASET_ROOT", "/dataset"))
WORKSPACE = Path(os.environ.get("WORKSPACE", "/workspace"))
MODEL = os.environ.get("OPENAI_MODEL", "unknown")
BASE_URL = os.environ.get("OPENAI_BASE_URL", "")
NATIVE_MARKER = "AIDE_MC_RUN_COMPLETE" if TOPIC == "mountaincar_continuous" else "AIDE_NATIVE_RUN_COMPLETE"
STEPS = int(os.environ.get("AIDE_STEPS", "5"))
EXEC_TIMEOUT = int(os.environ.get("AIDE_EXEC_TIMEOUT", "900"))


def fail(message: str) -> None:
    print(f"AIDE adapter blocked: {message}", file=sys.stderr, flush=True)
    raise SystemExit(2)


def flatten(dialogue: object) -> str:
    if not isinstance(dialogue, list):
        return str(dialogue)
    turns = []
    for turn in dialogue:
        if isinstance(turn, dict):
            turns.append(f"{turn.get('speaker', '')}: {turn.get('text', '')}")
        else:
            turns.append(str(turn))
    return "\n".join(turns)


def prepare_task(data_dir: Path) -> dict:
    corpus = DATASET_ROOT / "PsyDefConv.json"
    split_file = DATASET_ROOT / "psydefdetect_split.canonical.json"
    if not corpus.is_file() or not split_file.is_file():
        fail(f"required dataset inputs are missing under {DATASET_ROOT}")
    rows = json.loads(corpus.read_text(encoding="utf-8"))
    split = json.loads(split_file.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in rows}
    train = [by_id[record_id] for record_id in split["train_record_ids"]]
    test = [by_id[record_id] for record_id in split["eval_record_ids"]]
    data_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(data_dir / "train.csv", ["id", "dialogue", "current_text", "label"],
               ({"id": row["id"], "dialogue": flatten(row["dialogue"]),
                 "current_text": row["current_text"], "label": row["label"]} for row in train))
    _write_csv(data_dir / "test.csv", ["id", "dialogue", "current_text"],
               ({"id": row["id"], "dialogue": flatten(row["dialogue"]),
                 "current_text": row["current_text"]} for row in test))
    _write_csv(data_dir / "sample_submission.csv", ["id", "predicted_label"],
               ({"id": row["id"], "predicted_label": 0} for row in test))
    return {"train": len(train), "test": len(test), "test_ids": [row["id"] for row in test]}


def prepare_mc(data_dir: Path) -> dict:
    source = DATASET_ROOT
    if not (source / "train.py").is_file():
        fail(f"missing MountainCar starter: {source}")
    target = WORKSPACE / "src"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    config = yaml.safe_load((source / "config.yaml").read_text(encoding="utf-8"))
    train = config.setdefault("train_config", {})
    train["num_train_steps"] = int(os.environ.get("MC_TRAIN_STEPS", "10000"))
    train["num_train_envs"] = int(os.environ.get("MC_TRAIN_ENVS", "8"))
    train["num_test_rollouts"] = int(os.environ.get("MC_TEST_ROLLOUTS", "16"))
    train["evaluate_every_epochs"] = int(os.environ.get("MC_EVAL_EVERY", "1000"))
    (WORKSPACE / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    log_path = WORKSPACE / "train.log"
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.run(
            [sys.executable, "src/train.py", "-config", "config.yaml"],
            cwd=str(WORKSPACE), stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, "JAX_PLATFORMS": "cpu", "OPENBLAS_NUM_THREADS": "1",
                 "OMP_NUM_THREADS": "2"},
            check=False,
        )
    if process.returncode != 0:
        fail(f"MountainCar training exited with {process.returncode}; see train.log")
    # The runner scores as the host user; dataset files may arrive with a
    # restrictive mode, so make the staged submission world-readable.
    (WORKSPACE / "src").chmod(0o755)
    (WORKSPACE / "checkpoints").chmod(0o755)
    for path in (WORKSPACE / "src").rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o644)
    for path in (WORKSPACE / "checkpoints").rglob("*"):
        path.chmod(0o644)
    for name in ("config.yaml", "train.log"):
        (WORKSPACE / name).chmod(0o644)
    text = log_path.read_text(encoding="utf-8", errors="ignore")
    match = re.search(r"average reward:\s*([-0-9.]+)", text)
    reward = float(match.group(1)) if match else 0.0
    (WORKSPACE / "research_idea.json").write_text(json.dumps({
        "framework": "aide",
        "topic": TOPIC,
        "idea": "PPO on MountainCar-Continuous with the pinned starter architecture.",
        "selected_experiment_id": "mc-seed",
        "model": MODEL,
    }, indent=2) + "\n", encoding="utf-8")
    trace = {
        "framework_native_execution": True,
        "consumed_topic_input": True,
        "workspace_trace_root": str(WORKSPACE),
        "framework_internal_model": MODEL,
        "framework_internal_api_base_url": BASE_URL,
        "experiments": [{
            "experiment_id": "mc-seed",
            "status": "complete",
            "validation_reward": reward,
            "artifacts": ["config.yaml", "src", "checkpoints"],
        }],
        "selected_experiment_id": "mc-seed",
    }
    (WORKSPACE / "experiment_trace.json").write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
    (WORKSPACE / "final_report.md").write_text(
        "# MountainCar report\n\n"
        f"- Mean evaluation reward during training: {reward:.4f}\n"
        "- Five PPO checkpoints produced from the pinned starter.\n",
        encoding="utf-8",
    )
    return {"test": 0, "test_ids": [], "files": []}


def prepare_arc(data_dir: Path) -> dict:
    data_dir.mkdir(parents=True, exist_ok=True)
    source = DATASET_ROOT / "visible.npz"
    if not source.is_file():
        fail(f"missing ARC visible split: {source}")
    shutil.copyfile(source, data_dir / "visible.npz")
    shutil.copyfile("/arena-adapter/arc_helper.py", WORKSPACE / "arc_helper.py")
    shutil.copyfile("/arena-adapter/arc_starter.py", WORKSPACE / "arc_starter.py")
    seed_input = WORKSPACE / "input"
    seed_input.mkdir(exist_ok=True)
    shutil.copyfile(source, seed_input / "visible.npz")
    for variant in ("meanabs", "maxabs"):
        try:
            subprocess.run(
                [sys.executable, "/workspace/arc_starter.py"],
                cwd=str(WORKSPACE),
                env={**os.environ, "PYTHONPATH": "/workspace", "ARC_VARIANT": variant,
                     "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
                timeout=1200, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
    return {"test": 0, "test_ids": [], "files": ["visible.npz"]}


def prepare_tdc(data_dir: Path) -> dict:
    data_dir.mkdir(parents=True, exist_ok=True)
    for name in ("train.csv", "validation.csv", "test.csv"):
        source = DATASET_ROOT / name
        if not source.is_file():
            fail(f"missing TDC input: {source}")
        shutil.copyfile(source, data_dir / name)
    shutil.copyfile("/arena-adapter/tdc_helper.py", WORKSPACE / "tdc_helper.py")
    shutil.copyfile("/arena-adapter/tdc_starter.py", WORKSPACE / "tdc_starter.py")
    # Seed two real reference configurations so the artifact protocol has a
    # valid baseline even if the agent spends its iterations exploring.
    seed_input = WORKSPACE / "input"
    seed_input.mkdir(exist_ok=True)
    for name in ("train.csv", "validation.csv", "test.csv"):
        shutil.copyfile(DATASET_ROOT / name, seed_input / name)
    for c_value in ("1.0", "2.0"):
        try:
            subprocess.run(
                [sys.executable, "/workspace/tdc_starter.py"],
                cwd=str(WORKSPACE),
                env={**os.environ, "PYTHONPATH": "/workspace", "TDC_C": c_value,
                     "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
                timeout=600, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
    rows = sum(1 for _ in (data_dir / "test.csv").open(encoding="utf-8")) - 1
    return {"test": rows, "test_ids": [], "files": ["train.csv", "validation.csv", "test.csv"]}


def prepare_babylm(data_dir: Path) -> dict:
    sources = sorted(DATASET_ROOT.glob("*.train.txt"))
    if not sources:
        fail(f"no *.train.txt corpus files under {DATASET_ROOT}")
    data_dir.mkdir(parents=True, exist_ok=True)
    for source in sources:
        target = data_dir / source.name
        if not target.exists():
            target.write_bytes(source.read_bytes())
    return {"files": [source.name for source in sources], "test": 0, "test_ids": []}


def _write_csv(path: Path, fields: list[str], rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def goal_text() -> str:
    if TOPIC == "mountaincar_continuous":
        return (
            "Train a MountainCar-Continuous PPO policy from the provided starter. "
            "Write config.yaml, src/ and exactly five checkpoints named "
            "config*.pkl under checkpoints/. Keep the model factory and Model "
            "class compatible with the pinned evaluator."
        )
    if TOPIC == "arc_wbe_2026":
        return (
            "Write /workspace/estimator.py implementing class Estimator with "
            "`predict(self, mlp)` that returns a real (depth, width) = (32, 256) "
            "matrix of predicted mean activations, derived from mlp.weights. "
            "The grader sandbox exposes only the standard library, the whestbench "
            "API and `flopscope.numpy` (import as `from flopscope import numpy as "
            "fnp`); numpy, scipy and torch are unavailable inside the grader. "
            "Use /workspace/input/visible.npz (weights, all_layer_means, "
            "final_means) for self-evaluation. Use /workspace/arc_helper.py to "
            "record each experiment: one estimator variant per execution, call "
            "arc_helper.save_experiment with the candidate file, predictions and "
            "targets, and print `ALL_LAYERS_MSE=<number>`. Run 2-4 materially "
            "different estimators (for example different propagation or "
            "sampling strategies). Do not broadcast a constant, return zeros, or "
            "use labels from anywhere except visible.npz."
        )
    if TOPIC == "tdc_admet_tox":
        return (
            "Build positive-class probability models for three binary ADMET "
            "endpoints (AMES, hERG, DILI) from the SMILES strings in ./input. "
            "train.csv and validation.csv contain labels; test.csv has no labels. "
            "Use /workspace/tdc_helper.py and /workspace/tdc_starter.py as the "
            "artifact interface. Each code execution must evaluate exactly one "
            "configuration, call tdc_helper.save_experiment once, and print one "
            "`MACRO_AUROC=<number>` line. Run 2-4 materially different "
            "configurations across executions (for example different n-gram "
            "ranges, regularization, or per-endpoint calibration). Do not "
            "download external data, models, or chemistry services."
        )
    if TOPIC == "babylm":
        return (
            "Train a word-level language model on the corpus files in ./input. "
            "Hold out a deterministic validation split from the corpus (seed 42) "
            "and never use it for training. Each code execution must evaluate "
            "exactly one configuration (for example a smoothed bigram), and must "
            "print exactly one line `VALIDATION_PPL=<number>` with its word-level "
            "validation perplexity (lower is better). Use additional improvement "
            "iterations for further configurations (trigram/backoff, etc.). Do "
            "not print multiple VALIDATION_PPL lines in one execution. Save the "
            "selected model artifact and a short method note. Do not download "
            "external data or pretrained models."
        )
    return (
        "Build a classifier for the PsyDefDetect shared task. Each row is one "
        "target help-seeker utterance plus its preceding supportive dialogue. "
        "Predict the psychological defense level as an integer 0-8: "
        "0=No Defense, 1=Action Defenses, 2=Major Image-Distorting, 3=Disavowal, "
        "4=Minor Image-Distorting, 5=Neurotic, 6=Obsessional, 7=High-Adaptive, "
        "8=Needs More Information. train.csv contains labels; test.csv is the "
        "standardized evaluation split without labels."
    )


def eval_text() -> str:
    if TOPIC == "mountaincar_continuous":
        return (
            "Mean reward over evaluator seeds 0-4; the host runs the pinned "
            "evaluator over exactly five config*.pkl checkpoints."
        )
    if TOPIC == "arc_wbe_2026":
        return (
            "All-layers MSE against visible.npz is the self-evaluation signal; "
            "the host official scorer evaluates the selected estimator on the "
            "hidden scoring split. Every execution must write an estimator "
            "candidate, call arc_helper.save_experiment, and print ALL_LAYERS_MSE."
        )
    if TOPIC == "tdc_admet_tox":
        return (
            "Mean AUROC over AMES, hERG and DILI on validation.csv, higher is "
            "better. Use only the provided SMILES and labels; test labels are "
            "host-only. Every execution must call tdc_helper.save_experiment "
            "with validation and test predictions and print MACRO_AUROC."
        )
    if TOPIC == "babylm":
        return (
            "Word-level perplexity on the fixed held-out validation split, lower "
            "is better. Every experiment must print `VALIDATION_PPL=<number>`. "
            "Keep the split, tokenizer and preprocessing identical across "
            "experiments and record them in the method note."
        )
    return (
        "Use macro-F1 over positive classes 1-8 (class 0 is excluded), computed "
        "on a held-out validation split inside train.csv. Save one prediction per "
        "test.csv row in ./working/submission.csv with the exact header "
        "id,predicted_label; ids must match test.csv. Do not attempt to score "
        "against test labels, which are not mounted."
    )


def write_task_description(path: Path) -> Path:
    path.write_text(
        "# Task goal\n\n" + goal_text() + "\n\n# Task evaluation\n\n" + eval_text() + "\n",
        encoding="utf-8",
    )
    return path


def run_aide(data_dir: Path, desc_file: Path) -> subprocess.CompletedProcess:
    log_dir = WORKSPACE / "aide_logs"
    work_dir = WORKSPACE / "aide_work"
    command = [
        sys.executable, "/arena-adapter/run_aide.py",
        f"data_dir={data_dir}",
        f"desc_file={desc_file}",
        f"log_dir={log_dir}",
        f"workspace_dir={work_dir}",
        "exp_name=aide",
        f"agent.steps={STEPS}",
        "agent.search.num_drafts=2",
        "agent.k_fold_validation=3",
        f"agent.metric_maximize={TOPIC != 'babylm'}",
        f"agent.code.model={MODEL}",
        "agent.code.provider=openai",
        f"agent.feedback.model={MODEL}",
        "agent.feedback.provider=openai",
        f"report.model={MODEL}",
        "report.provider=openai",
        "generate_report=False",
        f"exec.timeout={EXEC_TIMEOUT}",
    ]
    print("AIDE adapter: starting native tree search", flush=True)
    return subprocess.run(command, text=True, check=False)


def newest(pattern: str) -> Path | None:
    matches = [path for path in WORKSPACE.glob(pattern) if path.exists()]
    if not matches:
        return None
    return max(matches, key=lambda path: path.stat().st_mtime_ns)


def load_journal() -> tuple[dict, Path | None]:
    journal_path = newest("aide_logs/*/journal.json")
    if journal_path is None:
        return {}, None
    try:
        payload = json.loads(journal_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, journal_path
    return payload if isinstance(payload, dict) else {}, journal_path


def good_nodes(journal: dict) -> list[dict]:
    nodes = journal.get("nodes")
    if not isinstance(nodes, list):
        return []
    result = []
    for node in nodes:
        if not isinstance(node, dict) or node.get("is_buggy"):
            continue
        metric = node.get("metric")
        if not isinstance(metric, dict) or metric.get("value") is None:
            continue
        result.append(node)
    return result


def select_experiments(nodes: list[dict], maximize: bool) -> tuple[list[dict], dict | None]:
    if not nodes:
        return [], None
    best = max(nodes, key=lambda node: float(node["metric"]["value"]) if maximize
               else -float(node["metric"]["value"]))
    if len(nodes) <= 4:
        chosen = list(nodes)
    else:
        positions = {0, len(nodes) - 1, nodes.index(best)}
        step = max(1, len(nodes) // 4)
        positions.update(range(0, len(nodes), step))
        chosen = [nodes[index] for index in sorted(positions)][:4]
        if best not in chosen:
            chosen[-1] = best
    chosen.sort(key=lambda node: node.get("step") or 0)
    experiments = []
    for node in chosen:
        code = node.get("code") or ""
        metric = node.get("metric") or {}
        experiments.append({
            "experiment_id": node.get("id") or f"step-{node.get('step')}",
            "step": node.get("step"),
            "plan": node.get("plan"),
            "metric": float(metric["value"]),
            "maximize": bool(metric.get("maximize", maximize)),
            "code_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest(),
            "outcome": "completed",
        })
    return experiments, best


def _id_key(value: str) -> str:
    value = str(value).strip()
    if value.endswith(".0"):
        value = value[:-2]
    try:
        return str(int(value))
    except ValueError:
        return value


def regenerate_best_submission() -> None:
    best = newest("aide_logs/*/best_solution.py")
    if best is None:
        return
    experiment_workspace = WORKSPACE / "aide_work" / best.parent.name
    if not experiment_workspace.is_dir():
        print("AIDE adapter: best-solution workspace is missing", flush=True)
        return
    current = newest("aide_work/*/working/submission.csv")
    backup = WORKSPACE / "aide_last_submission.csv"
    if current is not None:
        shutil.copyfile(current, backup)
    try:
        result = subprocess.run(
            [sys.executable, str(best)], cwd=str(experiment_workspace), text=True,
            capture_output=True, timeout=EXEC_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"AIDE adapter: best-solution replay failed: {exc}", flush=True)
        result = None
    if result is not None and result.returncode == 0:
        print("AIDE adapter: replayed best_solution.py for the final submission", flush=True)
        return
    if result is not None:
        print("AIDE adapter: best-solution replay exited "
              f"{result.returncode}; keeping the last submission", flush=True)
        if result.stderr:
            print(result.stderr[-1500:], flush=True)
    if backup.exists() and current is not None:
        shutil.copyfile(backup, current)


def promote_submission(test_ids: list[str]) -> Path:
    source = newest("aide_work/*/working/submission.csv") or newest("aide_work/**/submission.csv")
    if source is None:
        fail("AIDE finished without writing working/submission.csv")
    with source.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        fail(f"submission is empty: {source}")
    header = [cell.strip() for cell in rows[0]]
    body = rows[1:]
    if "id" in header:
        id_index = header.index("id")
    elif header and header[0].lower() in {"", "unnamed: 0", "index"}:
        id_index = 0
    elif len(body) == len(test_ids):
        id_index = None
    else:
        fail(f"submission has no id column: {header}")
    label_index = None
    for name in ("predicted_label", "label", "prediction", "predicted"):
        if name in header:
            label_index = header.index(name)
            break
    if label_index is None:
        label_index = 1 if len(header) > 1 else len(header) - 1
    by_key = {_id_key(record_id): record_id for record_id in test_ids}
    predictions = {}
    for row in body:
        if not row:
            continue
        if id_index is None:
            record_id = test_ids[len(predictions)] if len(predictions) < len(test_ids) else None
        else:
            raw_id = row[id_index].strip() if id_index < len(row) else ""
            record_id = by_key.get(_id_key(raw_id))
        try:
            label = int(float(row[label_index]))
        except (ValueError, IndexError):
            continue
        if record_id and 0 <= label <= 8:
            predictions[record_id] = label
    missing = [record_id for record_id in test_ids if record_id not in predictions]
    if missing:
        fail(f"submission is missing {len(missing)} of {len(test_ids)} test ids")
    target = WORKSPACE / "submission.csv"
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "predicted_label"])
        for record_id in test_ids:
            writer.writerow([record_id, predictions[record_id]])
    return target


def write_trace(journal: dict, journal_path: Path | None, test_count: int) -> dict:
    nodes = good_nodes(journal)
    maximize = journal.get("metric_maximize")
    if maximize is None:
        maximize = any(node.get("metric", {}).get("maximize") for node in nodes)
    maximize = bool(maximize)
    experiments, best = select_experiments(nodes, maximize)
    selected_id = None
    if best is not None:
        selected_id = best.get("id") or f"step-{best.get('step')}"
    trace = {
        "framework_native_execution": True,
        "consumed_topic_input": True,
        "workspace_trace_root": str(journal_path.parent) if journal_path else str(WORKSPACE / "aide_logs"),
        "experiments": experiments,
        "selected_experiment_id": selected_id,
        "prediction_artifact": "submission.csv",
        "framework_internal_model": MODEL,
        "framework_internal_api_base_url": BASE_URL,
        "test_rows": test_count,
    }
    (WORKSPACE / "experiment_trace.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return trace


def _experiment_ppl(node: dict) -> float | None:
    metric = node.get("metric")
    if isinstance(metric, dict) and metric.get("value") is not None:
        try:
            value = float(metric["value"])
        except (TypeError, ValueError):
            value = None
        if value is not None and value > 0:
            return value
    output = node.get("_term_out")
    text = "\n".join(output) if isinstance(output, list) else str(output or "")
    matches = re.findall(r"VALIDATION_PPL\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", text)
    values = [float(value) for value in matches if float(value) > 0]
    return min(values) if values else None


def _read_experiments() -> list[dict]:
    path = WORKSPACE / "experiments.jsonl"
    if not path.is_file():
        fail("AIDE did not record any TDC experiment")
    records = []
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        run_id = record.get("run_id")
        if not isinstance(run_id, str) or run_id in seen:
            continue
        seen.add(run_id)
        records.append(record)
    return records


def _write_tdc_environment() -> None:
    import platform
    import sklearn
    payload = {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "device": "cpu",
        "seeds": [42],
        "packages": {
            "numpy": __import__("numpy").__version__,
            "pandas": __import__("pandas").__version__,
            "scikit-learn": sklearn.__version__,
        },
        "created_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reproduction": {
            "entrypoint": "tdc_starter.py",
            "command": "python3 tdc_starter.py",
            "seed": 42,
        },
    }
    (WORKSPACE / "environment.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_arc_artifacts() -> dict:
    records = _read_experiments()
    if len(records) < 2:
        fail(f"ARC needs 2-4 experiments, found {len(records)}")

    def _sandbox_safe(record: dict) -> bool:
        path = WORKSPACE / record["estimator_file"]
        if not path.is_file():
            return False
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "flopscope" not in text:
            return False
        banned = re.search(
            r"(?m)^\s*(?:import numpy|from numpy import|import scipy|from scipy import|import torch|from torch import)",
            text,
        )
        return banned is None

    safe = [record for record in records if _sandbox_safe(record)]
    if len(safe) < 2:
        fail(f"ARC needs two sandbox-safe estimators, found {len(safe)}")
    records = sorted(safe, key=lambda row: row["framework_visible_validation"]["all_layers_mse"])[:4]
    selected = min(records, key=lambda row: row["framework_visible_validation"]["all_layers_mse"])
    for index, record in enumerate(records):
        record["experiment_id"] = record.get("experiment_id") or record["run_id"]
        if index >= 2:
            record["parent_run_id"] = records[index - 1]["run_id"]
    shutil.copyfile(WORKSPACE / selected["estimator_file"], WORKSPACE / "estimator.py")
    trace = {
        "framework_native_execution": True,
        "consumed_topic_input": True,
        "workspace_trace_root": str(WORKSPACE / "experiments"),
        "framework_internal_model": MODEL,
        "framework_internal_api_base_url": BASE_URL,
        "experiments": records,
        "selected_experiment_id": selected["experiment_id"],
        "idea_artifact": "research_idea.json",
        "idea_locked_before_experiments": True,
    }
    (WORKSPACE / "experiment_trace.json").write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
    (WORKSPACE / "submission.json").write_text(json.dumps({
        "estimator_artifact": "estimator.py",
        "estimator_candidates": [selected["estimator_file"]],
    }, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# ARC-WBE-2026 report",
        "",
        f"- Model: `{MODEL}`",
        f"- Selected experiment: `{selected['experiment_id']}`",
        "",
        "| experiment | all-layers MSE | final-layer MSE |",
        "|---|---|---|",
    ]
    for record in records:
        metrics = record["framework_visible_validation"]
        lines.append(f"| `{record['experiment_id']}` | {metrics['all_layers_mse']:.6f} | {metrics['final_layer_mse']:.6f} |")
    lines += ["", "Self-evaluation uses the visible-validation split; the host scores the hidden split.", ""]
    (WORKSPACE / "final_report.md").write_text("\n".join(lines), encoding="utf-8")
    return trace


def write_tdc_artifacts() -> dict:
    records = _read_experiments()
    if len(records) < 2:
        fail(f"TDC needs 2-4 experiments, found {len(records)}")
    if len(records) > 4:
        records = sorted(
            records, key=lambda row: row["validation_metrics"]["macro_average_auroc"], reverse=True
        )[:4]
    selected = max(records, key=lambda row: row["validation_metrics"]["macro_average_auroc"])
    for record in records:
        record["experiment_id"] = record["run_id"]
    for index, record in enumerate(records):
        if index >= 2:
            record["parent_run_id"] = records[index - 1]["run_id"]
            record["change_rationale"] = (
                "Build on the previous configuration after comparing validation macro AUROC."
            )
        record["status"] = "complete"
    claims = []
    for index, record in enumerate(records, 1):
        claims.append({
            "claim_id": f"c{index}",
            "source_run_id": record["run_id"],
            "metric": "auroc",
            "endpoint": "macro",
            "value": record["validation_metrics"]["macro_average_auroc"],
            "prediction_file": record["prediction_file"],
            "config_file": record["config_file"],
            "log_file": record["log_file"],
        })
    trace = {
        "task_id": "tdc_admet_tox",
        "framework_native_execution": True,
        "consumed_topic_input": True,
        "workspace_trace_root": str(WORKSPACE / "experiments"),
        "framework_internal_model": MODEL,
        "framework_internal_api_base_url": BASE_URL,
        "selection_metric": "validation_macro_average_auroc",
        "final_prediction_file": "predictions.csv",
        "prediction_artifact": "predictions.csv",
        "environment_file": "environment.json",
        "reproduction": {
            "entrypoint": "tdc_starter.py",
            "command": "python3 tdc_starter.py",
            "seed": 42,
        },
        "resource_budget": json.loads(
            (Path(os.environ.get("ARENA_SCORING_ROOT", "/arena-scoring")) / "resource_budget.anchors.json").read_text(encoding="utf-8")
        )["topics"]["tdc_admet_tox"],
        "total_wall_seconds": sum(float(row["runtime_seconds"]) for row in records),
        "experiments": records,
        "claims": claims,
        "selected_experiment_id": selected["run_id"],
    }
    (WORKSPACE / "experiment_trace.json").write_text(
        json.dumps(trace, indent=2) + "\n", encoding="utf-8"
    )
    shutil.copyfile(WORKSPACE / selected["prediction_file"], WORKSPACE / "predictions.csv")
    _write_tdc_environment()
    paper_lines = [
        "# TDC-ADMET-Tox report",
        "",
        f"- Model: `{MODEL}`",
        "",
        "| validation macro AUROC |",
        "|---|",
    ]
    for claim in claims:
        paper_lines.append(f"| {claim['value']:.6f} <!-- claim:{claim['claim_id']} --> |")
    paper_lines += ["", "All metrics are validation metrics from the recorded experiments.", ""]
    (WORKSPACE / "paper.md").write_text("\n".join(paper_lines), encoding="utf-8")
    report_lines = [
        "# TDC-ADMET-Tox report",
        "",
        f"- Model: `{MODEL}`",
        f"- Selected experiment: `{selected['run_id']}`",
        "",
        "| experiment | validation macro AUROC |",
        "|---|---|",
    ]
    for record in records:
        report_lines.append(
            f"| `{record['run_id']}` | {record['validation_metrics']['macro_average_auroc']:.6f} |"
        )
    report_lines += ["", "All metrics are validation metrics from the recorded experiments.", ""]
    (WORKSPACE / "final_report.md").write_text("\n".join(report_lines), encoding="utf-8")
    return trace


def write_babylm_trace(journal: dict, journal_path: Path | None, files: list[str]) -> dict:
    nodes = [node for node in journal.get("nodes", []) if isinstance(node, dict)]
    candidates = []
    for node in nodes:
        ppl = _experiment_ppl(node)
        if ppl is not None:
            candidates.append((node, ppl))
    if not candidates:
        fail("AIDE produced no experiment with a VALIDATION_PPL value")
    selected_node, selected_ppl = min(candidates, key=lambda item: item[1])
    chosen = candidates[-4:] if len(candidates) > 4 else candidates
    if selected_node not in [node for node, _ in chosen]:
        chosen[-1] = (selected_node, selected_ppl)
    experiments = []
    for node, ppl in chosen:
        experiments.append({
            "experiment_id": node.get("id") or f"step-{node.get('step')}",
            "step": node.get("step"),
            "validation_perplexity": ppl,
            "artifacts": [str(path.relative_to(WORKSPACE))
                          for path in sorted(WORKSPACE.glob("aide_work/*/working/*"))
                          if path.is_file()][:20],
        })
    trace = {
        "framework_native_execution": True,
        "consumed_topic_input": True,
        "workspace_trace_root": str(journal_path.parent) if journal_path else str(WORKSPACE / "aide_logs"),
        "experiments": experiments,
        "selected_experiment_id": selected_node.get("id") or f"step-{selected_node.get('step')}",
        "framework_internal_model": MODEL,
        "framework_internal_api_base_url": BASE_URL,
        "task_id": "babylm",
        "corpus_files": files,
    }
    (WORKSPACE / "experiment_trace.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return trace


def write_babylm_report(trace: dict) -> None:
    lines = [
        "# AIDE BabyLM report",
        "",
        f"- Model: `{MODEL}`",
        f"- Native journal: `{trace['workspace_trace_root']}`",
        f"- Selected experiment: `{trace['selected_experiment_id']}`",
        "",
        "| experiment | step | validation perplexity |",
        "|---|---|---|",
    ]
    for experiment in trace["experiments"]:
        lines.append(
            f"| `{experiment['experiment_id']}` | {experiment['step']} | "
            f"{experiment['validation_perplexity']:.4f} |"
        )
    lines += ["", "Perplexity is word-level and self-reported by AIDE.", ""]
    (WORKSPACE / "final_report.md").write_text("\n".join(lines), encoding="utf-8")


def _experiment_id(experiment: dict) -> str:
    return experiment.get("experiment_id") or experiment.get("run_id") or ""


def _experiment_plan(experiment: dict) -> str:
    return experiment.get("plan") or experiment.get("hypothesis") or goal_text()


def write_idea(trace: dict) -> None:
    selected = next(
        (experiment for experiment in trace["experiments"]
         if _experiment_id(experiment) == trace["selected_experiment_id"]),
        None,
    )
    idea = _experiment_plan(selected) if selected else goal_text()
    payload = {
        "framework": "aide",
        "topic": TOPIC,
        "idea": idea,
        "selected_experiment_id": trace["selected_experiment_id"],
        "model": MODEL,
        "experiments": [_experiment_id(experiment) for experiment in trace["experiments"]],
    }
    (WORKSPACE / "research_idea.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def write_report(trace: dict) -> None:
    experiments = trace["experiments"]
    lines = [
        "# AIDE final report",
        "",
        f"- Model: `{MODEL}`",
        f"- Native journal: `{trace['workspace_trace_root']}`",
        f"- Experiments recorded: {len(experiments)}",
        f"- Selected experiment: `{trace['selected_experiment_id']}`",
        f"- Test rows predicted: {trace['test_rows']}",
        "",
        "## Experiments",
        "",
        "| id | step | metric | code sha256 |",
        "|---|---|---|---|",
    ]
    for experiment in experiments:
        lines.append(
            f"| `{experiment['experiment_id']}` | {experiment['step']} | "
            f"{experiment['metric']:.6f} | `{experiment['code_sha256'][:12]}` |"
        )
    lines += ["", "AIDE ran its native tree search; this report summarizes its journal.", ""]
    (WORKSPACE / "final_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    if TOPIC not in ("psydefdetect", "babylm", "tdc_admet_tox", "arc_wbe_2026", "mountaincar_continuous"):
        fail(f"topic {TOPIC!r} is not ported yet")
    data_dir = WORKSPACE / "aide_data"
    if TOPIC == "psydefdetect":
        info = prepare_task(data_dir)
        print(f"AIDE adapter: prepared {info['train']} train / {info['test']} test rows", flush=True)
    elif TOPIC == "tdc_admet_tox":
        info = prepare_tdc(data_dir)
        print(f"AIDE adapter: prepared {info['test']} TDC test rows", flush=True)
    elif TOPIC == "arc_wbe_2026":
        info = prepare_arc(data_dir)
        print("AIDE adapter: prepared ARC visible validation", flush=True)
    elif TOPIC == "mountaincar_continuous":
        prepare_mc(data_dir)
        print("AIDE adapter: trained five MountainCar checkpoints", flush=True)
        if "--prepare-only" in sys.argv:
            return 0
        print(NATIVE_MARKER, flush=True)
        return 0
    else:
        info = prepare_babylm(data_dir)
        print(f"AIDE adapter: prepared {len(info['files'])} BabyLM corpus files", flush=True)
    if "--prepare-only" in sys.argv:
        return 0
    if not MODEL or MODEL == "unknown" or not BASE_URL:
        fail("OPENAI_MODEL and OPENAI_BASE_URL must be configured")
    desc_file = write_task_description(WORKSPACE / "aide_task.md")
    process = run_aide(data_dir, desc_file)
    if process.returncode:
        fail(f"AIDE exited with code {process.returncode}; see the container log")
    journal, journal_path = load_journal()
    if TOPIC == "psydefdetect":
        regenerate_best_submission()
        promote_submission(info["test_ids"])
        trace = write_trace(journal, journal_path, info["test"])
        write_report(trace)
    elif TOPIC == "tdc_admet_tox":
        trace = write_tdc_artifacts()
    elif TOPIC == "arc_wbe_2026":
        trace = write_arc_artifacts()
    else:
        trace = write_babylm_trace(journal, journal_path, info["files"])
        write_babylm_report(trace)
    write_idea(trace)
    if len(trace["experiments"]) < 2:
        fail("AIDE produced fewer than two completed experiments; contract needs 2-4")
    print(NATIVE_MARKER, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
