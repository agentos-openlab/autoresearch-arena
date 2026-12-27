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
import subprocess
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
NATIVE_MARKER = "AIDE_NATIVE_RUN_COMPLETE"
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


def _write_csv(path: Path, fields: list[str], rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def goal_text() -> str:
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
        "agent.metric_maximize=True",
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


def write_idea(trace: dict) -> None:
    selected = next(
        (experiment for experiment in trace["experiments"]
         if experiment["experiment_id"] == trace["selected_experiment_id"]),
        None,
    )
    idea = (selected or {}).get("plan") or goal_text()
    payload = {
        "framework": "aide",
        "topic": TOPIC,
        "idea": idea,
        "selected_experiment_id": trace["selected_experiment_id"],
        "model": MODEL,
        "experiments": [experiment["experiment_id"] for experiment in trace["experiments"]],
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
    if TOPIC != "psydefdetect":
        fail(f"topic {TOPIC!r} is not ported; only psydefdetect is available")
    data_dir = WORKSPACE / "aide_data"
    info = prepare_task(data_dir)
    print(f"AIDE adapter: prepared {info['train']} train / {info['test']} test rows", flush=True)
    if "--prepare-only" in sys.argv:
        return 0
    if not MODEL or MODEL == "unknown" or not BASE_URL:
        fail("OPENAI_MODEL and OPENAI_BASE_URL must be configured")
    desc_file = write_task_description(WORKSPACE / "aide_task.md")
    process = run_aide(data_dir, desc_file)
    if process.returncode:
        fail(f"AIDE exited with code {process.returncode}; see the container log")
    regenerate_best_submission()
    promote_submission(info["test_ids"])
    journal, journal_path = load_journal()
    trace = write_trace(journal, journal_path, info["test"])
    write_idea(trace)
    write_report(trace)
    if len(trace["experiments"]) < 2:
        fail("AIDE produced fewer than two completed experiments; contract needs 2-4")
    print(NATIVE_MARKER, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
