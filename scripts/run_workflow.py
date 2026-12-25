#!/usr/bin/env python3
"""Run a multi-step Arena workflow from one command.

A workflow file lists task/framework (or task/custom-adapter) steps plus shared
run settings. The runner validates the file, previews the plan with --dry-run,
executes each step through the existing ``arena.py`` runner, and writes a
``workflow_summary.json`` that points at every batch, console log, artifact
directory and available score.

Usage:
  python3 scripts/run_workflow.py workflows/example.json --dry-run
  python3 scripts/run_workflow.py workflows/example.json
  python3 scripts/run_workflow.py workflows/example.json --out runs/workflows/demo

The runner is serial by design: one step runs at a time, and a failing step does
not stop the remaining steps. Use ``scripts/run_matrix.py`` for the full
task-by-framework-by-model design matrix.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import arena  # noqa: E402

SCHEMA_VERSION = "arena-workflow/v1"
DEFAULT_TIMEOUT = 7200
SETTINGS_KEYS = ("env_file", "data_dir", "timeout", "judge")
STEP_KEYS = {"id", "topic", "framework", "adapter", "description", *SETTINGS_KEYS}
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class WorkflowError(Exception):
    """A workflow file or run could not be processed."""


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _resolve(base: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (base / path)


def load_workflow(config_path: Path) -> dict:
    """Load and validate a workflow file. Paths are resolved by the caller."""
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise WorkflowError(f"cannot read {config_path}: {exc}") from exc
    except ValueError as exc:
        raise WorkflowError(f"{config_path}: invalid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise WorkflowError(f"{config_path}: workflow must be a JSON object")
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise WorkflowError(
            f"{config_path}: schema_version must be {SCHEMA_VERSION!r}"
        )
    unknown = sorted(set(payload) - {"schema_version", "name", "description", "settings", "steps"})
    if unknown:
        raise WorkflowError(f"{config_path}: unknown top-level fields: {', '.join(unknown)}")
    name = payload.get("name")
    if not isinstance(name, str) or len(name) > 64 or not SLUG.fullmatch(name):
        raise WorkflowError(
            f"{config_path}: name must match {SLUG.pattern} and be at most 64 characters"
        )
    if "description" in payload and not isinstance(payload["description"], str):
        raise WorkflowError(f"{config_path}: description must be a string")
    settings = payload.get("settings", {})
    if not isinstance(settings, dict):
        raise WorkflowError(f"{config_path}: settings must be a JSON object")
    unknown = sorted(set(settings) - set(SETTINGS_KEYS))
    if unknown:
        raise WorkflowError(
            f"{config_path}: unknown settings: {', '.join(unknown)}"
        )
    _check_settings(config_path, "settings", settings)
    steps = payload.get("steps")
    if not isinstance(steps, list) or not steps:
        raise WorkflowError(f"{config_path}: steps must be a nonempty JSON array")
    ids: set[str] = set()
    for index, step in enumerate(steps, 1):
        label = f"steps[{index}]"
        if not isinstance(step, dict):
            raise WorkflowError(f"{config_path}: {label} must be a JSON object")
        unknown = sorted(set(step) - STEP_KEYS)
        if unknown:
            raise WorkflowError(f"{config_path}: {label}: unknown fields: {', '.join(unknown)}")
        step_id = step.get("id", f"step-{index:02d}")
        if not isinstance(step_id, str) or not SLUG.fullmatch(step_id):
            raise WorkflowError(f"{config_path}: {label}: id must match {SLUG.pattern}")
        if step_id in ids:
            raise WorkflowError(f"{config_path}: duplicate step id {step_id!r}")
        ids.add(step_id)
        topic = step.get("topic")
        if not isinstance(topic, str) or topic not in arena.TOPICS:
            raise WorkflowError(
                f"{config_path}: {label}: topic must be one of {', '.join(arena.TOPICS)}"
            )
        has_framework = "framework" in step
        has_adapter = "adapter" in step
        if has_framework == has_adapter:
            raise WorkflowError(
                f"{config_path}: {label}: set exactly one of framework or adapter"
            )
        if has_framework and (not isinstance(step["framework"], str) or not step["framework"]):
            raise WorkflowError(f"{config_path}: {label}: framework must be a nonempty string")
        if has_adapter and (not isinstance(step["adapter"], str) or not step["adapter"]):
            raise WorkflowError(f"{config_path}: {label}: adapter must be a path string")
        if "description" in step and not isinstance(step["description"], str):
            raise WorkflowError(f"{config_path}: {label}: description must be a string")
        _check_settings(config_path, label, step, prefix=step_id)
    return payload


def _check_settings(config_path: Path, label: str, values: dict, prefix: str | None = None) -> None:
    prefix = prefix or label
    env_file = values.get("env_file")
    if env_file is not None and (not isinstance(env_file, str) or not env_file):
        raise WorkflowError(f"{config_path}: {prefix}: env_file must be a nonempty path")
    data_dir = values.get("data_dir")
    if data_dir is not None and (not isinstance(data_dir, str) or not data_dir):
        raise WorkflowError(f"{config_path}: {prefix}: data_dir must be a nonempty path")
    timeout = values.get("timeout")
    if timeout is not None and (not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0):
        raise WorkflowError(f"{config_path}: {prefix}: timeout must be a positive integer")
    judge = values.get("judge")
    if judge is not None and not isinstance(judge, bool):
        raise WorkflowError(f"{config_path}: {prefix}: judge must be true or false")


def _settings_for(step: dict, payload: dict, config_dir: Path) -> dict:
    merged = dict(payload.get("settings", {}))
    for key in SETTINGS_KEYS:
        if key in step:
            merged[key] = step[key]
    env_file = merged.get("env_file")
    data_dir = merged.get("data_dir")
    return {
        "timeout": merged.get("timeout", DEFAULT_TIMEOUT),
        "judge": merged.get("judge", False),
        "env_file": str(_resolve(config_dir, env_file)) if env_file else None,
        "data_dir": str(_resolve(config_dir, data_dir)) if data_dir else None,
    }


def expand_workflow(payload: dict, config_path: Path) -> list[dict]:
    """Resolve every step into a concrete topic, adapter and route."""
    config_dir = config_path.resolve().parent
    try:
        builtins = arena.load_builtins()
    except (arena.ArenaError, OSError) as exc:
        raise WorkflowError(str(exc)) from exc
    expanded = []
    for index, step in enumerate(payload["steps"], 1):
        step_id = step.get("id", f"step-{index:02d}")
        topic = arena.TOPICS[step["topic"]]
        adapter_path = None
        if "adapter" in step:
            adapter_path = _resolve(config_dir, step["adapter"]).resolve()
            try:
                adapter = arena.load_adapter(adapter_path, builtin=False)
            except (arena.ArenaError, OSError) as exc:
                raise WorkflowError(f"{step_id}: {exc}") from exc
        else:
            adapter = builtins.get(step["framework"])
            if adapter is None:
                raise WorkflowError(
                    f"{step_id}: unknown framework {step['framework']!r}; run `python3 scripts/arena.py list`"
                )
            adapter_path = adapter["directory"]
        route = arena.get_route(adapter, topic)
        description = arena.describe_pair(topic, adapter, route)
        expanded.append({
            "id": step_id,
            "topic": topic.id,
            "framework": adapter["id"],
            "adapter_path": str(adapter_path),
            "custom_adapter": "adapter" in step,
            "route": description,
            "runnable": "reason" not in route,
            "settings": _settings_for(step, payload, config_dir),
        })
    return expanded


def build_command(step: dict, step_dir: Path) -> list[str]:
    settings = step["settings"]
    command = [
        sys.executable, str(ROOT / "scripts" / "arena.py"), "run",
        "--topic", step["topic"],
        "--run-dir", str(step_dir / "runs"),
        "--timeout", str(settings["timeout"]),
    ]
    if step["custom_adapter"]:
        command += ["--adapter", step["adapter_path"]]
    else:
        command += ["--framework", step["framework"]]
    if settings["data_dir"]:
        command += ["--data-dir", settings["data_dir"]]
    if settings["env_file"]:
        command += ["--env-file", settings["env_file"]]
    if settings["judge"]:
        command += ["--judge"]
    return command


def _default_out_dir(name: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return ROOT / "runs" / "workflows" / f"{stamp}-{name}"


def _dry_run_payload(payload: dict, expanded: list[dict], out_dir: Path) -> dict:
    steps = []
    for step in expanded:
        step_dir = out_dir / step["id"]
        steps.append({
            "id": step["id"],
            "topic": step["topic"],
            "framework": step["framework"],
            "custom_adapter": step["custom_adapter"],
            "adapter_path": step["adapter_path"],
            "route": step["route"],
            "runnable": step["runnable"],
            "settings": step["settings"],
            "command": build_command(step, step_dir),
        })
    return {
        "schema_version": SCHEMA_VERSION,
        "name": payload["name"],
        "dry_run": True,
        "out_dir": str(out_dir),
        "steps": steps,
    }


def invoke_arena(command: list[str]) -> subprocess.CompletedProcess:
    """Run one arena.py step and capture its console output."""
    return subprocess.run(command, cwd=str(ROOT), text=True, capture_output=True, check=False)


def _batch_summary(step_dir: Path, stdout: str) -> Path | None:
    for line in reversed(stdout.splitlines()):
        if line.startswith("Batch summary: "):
            candidate = Path(line.split(": ", 1)[1].strip())
            if candidate.is_file():
                return candidate
    candidates = sorted(
        (step_dir / "runs").glob("arena-*/summary.json"),
        key=lambda path: path.stat().st_mtime,
    )
    return candidates[-1] if candidates else None


def _step_result(step: dict, step_dir: Path, process: subprocess.CompletedProcess) -> dict:
    console = (process.stdout or "") + (process.stderr or "")
    log_path = step_dir / "console.log"
    log_path.write_text(console, encoding="utf-8")
    summary_path = _batch_summary(step_dir, process.stdout or "")
    results: list[dict] = []
    if summary_path is not None:
        try:
            rows = json.loads(summary_path.read_text(encoding="utf-8"))
            if isinstance(rows, list):
                results = [
                    {
                        "topic": row.get("topic"),
                        "framework": row.get("framework"),
                        "status": row.get("status"),
                        "scoring_state": row.get("scoring_state"),
                        "score": row.get("score"),
                        "rank_eligible": row.get("rank_eligible"),
                        "reason": row.get("reason"),
                        "directory": row.get("directory"),
                    }
                    for row in rows
                    if isinstance(row, dict)
                ]
        except (OSError, ValueError):
            results = []
    statuses = [row.get("status") for row in results]
    if statuses and all(value == "completed" for value in statuses):
        status = "completed"
    elif any(value == "completed" for value in statuses):
        status = "partial"
    else:
        status = "failed"
    reason = None
    if status != "completed":
        reasons = [
            row.get("reason") or f"{row.get('status')} on {row.get('topic')}/{row.get('framework')}"
            for row in results
        ]
        reason = "; ".join(reasons) if reasons else f"runner exited {process.returncode} without a batch summary"
    return {
        "id": step["id"],
        "topic": step["topic"],
        "framework": step["framework"],
        "custom_adapter": step["custom_adapter"],
        "adapter_path": step["adapter_path"],
        "status": status,
        "reason": reason,
        "exit_code": process.returncode,
        "batch_summary": str(summary_path) if summary_path else None,
        "console_log": str(log_path),
        "results": results,
        "command": build_command(step, step_dir),
    }


def execute_workflow(payload: dict, config_path: Path, expanded: list[dict], out_dir: Path) -> dict:
    if out_dir.exists():
        raise WorkflowError(f"output directory already exists: {out_dir}")
    out_dir.mkdir(parents=True)
    summary = {
        "schema_version": SCHEMA_VERSION,
        "name": payload["name"],
        "description": payload.get("description"),
        "config": str(config_path.resolve()),
        "out_dir": str(out_dir),
        "started_at": now_iso(),
        "finished_at": None,
        "steps": [],
        "summary": {"total": len(expanded), "completed": 0, "partial": 0, "failed": 0},
    }
    summary_path = out_dir / "workflow_summary.json"
    write_json(summary_path, summary)
    try:
        for index, step in enumerate(expanded, 1):
            step_dir = out_dir / step["id"]
            step_dir.mkdir()
            print(
                f"[{index}/{len(expanded)}] {step['id']}: {step['topic']} / {step['framework']}",
                file=sys.stderr, flush=True,
            )
            process: subprocess.CompletedProcess | None = None
            try:
                process = invoke_arena(build_command(step, step_dir))
            except OSError as exc:
                process = subprocess.CompletedProcess([], 1, stdout="", stderr=str(exc))
            result = _step_result(step, step_dir, process)
            summary["steps"].append(result)
            summary["summary"] = _counts(summary["steps"], len(expanded))
            write_json(summary_path, summary)
            print(f"    {result['status']}" + (f": {result['reason']}" if result["reason"] else ""),
                  file=sys.stderr, flush=True)
    finally:
        summary["finished_at"] = now_iso()
        summary["summary"] = _counts(summary["steps"], len(expanded))
        write_json(summary_path, summary)
    return summary


def _counts(steps: list[dict], total: int) -> dict:
    return {
        "total": total,
        "completed": sum(1 for step in steps if step["status"] == "completed"),
        "partial": sum(1 for step in steps if step["status"] == "partial"),
        "failed": sum(1 for step in steps if step["status"] == "failed"),
    }


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__.split("Usage:")[0].strip())
    result.add_argument("config", type=Path, help="Workflow JSON file")
    result.add_argument("--dry-run", action="store_true",
                        help="Print the resolved steps and commands without running them")
    result.add_argument("--out", type=Path,
                        help="Output directory (default: runs/workflows/<timestamp>-<name>)")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        payload = load_workflow(args.config)
        expanded = expand_workflow(payload, args.config)
        out_dir = args.out.resolve() if args.out else _default_out_dir(payload["name"])
        if args.dry_run:
            print(json.dumps(_dry_run_payload(payload, expanded, out_dir), ensure_ascii=False, indent=2))
            return 0
        summary = execute_workflow(payload, args.config, expanded, out_dir)
        print(f"Workflow summary: {Path(summary['out_dir']) / 'workflow_summary.json'}")
        counts = summary["summary"]
        print(
            f"{counts['completed']} completed, {counts['partial']} partial, "
            f"{counts['failed']} failed, {counts['total']} total",
            file=sys.stderr,
        )
        return 0 if counts["completed"] == counts["total"] else 1
    except WorkflowError as exc:
        print(f"Workflow: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Workflow: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
