#!/usr/bin/env python3
"""Workflow runner tests: validation, dry-run, execution and summaries."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_workflow as workflow  # noqa: E402
import validate_schemas  # noqa: E402


def base_payload(**overrides) -> dict:
    payload = {
        "schema_version": "arena-workflow/v1",
        "name": "test-workflow",
        "steps": [{"id": "psydef", "topic": "psydefdetect", "framework": "autoresearchclaw"}],
    }
    payload.update(overrides)
    return payload


def write_config(directory: Path, payload: dict, name: str = "workflow.json") -> Path:
    path = directory / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def fake_batch(rows: list[dict], *, returncode: int = 0, summary: bool = True):
    def invoke(command: list[str]) -> subprocess.CompletedProcess:
        run_dir = Path(command[command.index("--run-dir") + 1])
        batch = run_dir / "arena-fake"
        batch.mkdir(parents=True, exist_ok=True)
        stdout = ""
        if summary:
            summary_path = batch / "summary.json"
            summary_path.write_text(json.dumps(rows), encoding="utf-8")
            stdout = f"Batch summary: {summary_path}\n"
        return subprocess.CompletedProcess(command, returncode, stdout=stdout, stderr="fake stderr\n")
    return invoke


class ValidationTests(unittest.TestCase):
    def test_example_workflow_is_valid(self):
        payload = workflow.load_workflow(ROOT / "workflows" / "example.json")
        self.assertEqual(payload["schema_version"], workflow.SCHEMA_VERSION)
        expanded = workflow.expand_workflow(payload, ROOT / "workflows" / "example.json")
        self.assertEqual([step["id"] for step in expanded], ["psydef", "arc"])
        self.assertTrue(all(step["runnable"] for step in expanded))

    def test_custom_adapter_example_resolves(self):
        payload = workflow.load_workflow(ROOT / "workflows" / "custom-adapter.example.json")
        expanded = workflow.expand_workflow(payload, ROOT / "workflows" / "custom-adapter.example.json")
        self.assertTrue(expanded[0]["custom_adapter"])
        self.assertEqual(expanded[0]["framework"], "my-framework")
        self.assertTrue(expanded[0]["adapter_path"].endswith("templates/example-adapter"))

    def test_invalid_configs_are_rejected(self):
        cases = {
            "missing schema": base_payload(schema_version=None),
            "wrong schema": base_payload(schema_version="arena-workflow/v2"),
            "empty steps": base_payload(steps=[]),
            "both adapters": base_payload(steps=[{
                "topic": "psydefdetect", "framework": "aris", "adapter": "templates/example-adapter",
            }]),
            "no adapter": base_payload(steps=[{"topic": "psydefdetect"}]),
            "unknown topic": base_payload(steps=[{"topic": "not-a-task", "framework": "aris"}]),
            "unknown field": base_payload(steps=[{
                "topic": "psydefdetect", "framework": "aris", "shell": "rm -rf /",
            }]),
            "bad timeout": base_payload(settings={"timeout": 0}),
            "duplicate id": base_payload(steps=[
                {"id": "same", "topic": "psydefdetect", "framework": "aris"},
                {"id": "same", "topic": "arc_wbe_2026", "framework": "aris"},
            ]),
            "bad name": base_payload(name="has spaces"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for label, payload in cases.items():
                with self.subTest(label=label):
                    path = write_config(Path(tmp), payload, f"{label.replace(' ', '-')}.json")
                    with self.assertRaises(workflow.WorkflowError):
                        workflow.load_workflow(path)

    def test_missing_adapter_directory_is_rejected(self):
        payload = base_payload(steps=[{"topic": "psydefdetect", "adapter": "./does-not-exist"}])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_config(Path(tmp), payload)
            with self.assertRaises(workflow.WorkflowError):
                workflow.expand_workflow(payload, path)

    def test_unknown_framework_is_rejected(self):
        payload = base_payload(steps=[{"topic": "psydefdetect", "framework": "no-such-framework"}])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_config(Path(tmp), payload)
            with self.assertRaises(workflow.WorkflowError):
                workflow.expand_workflow(payload, path)

    def test_relative_settings_resolve_against_config_directory(self):
        payload = base_payload(
            settings={"env_file": "creds.env", "data_dir": "dataset-root", "timeout": 99},
            steps=[{"id": "step", "topic": "psydefdetect", "framework": "aris", "judge": True}],
        )
        with tempfile.TemporaryDirectory() as tmp:
            config_path = write_config(Path(tmp), payload)
            expanded = workflow.expand_workflow(payload, config_path)
        self.assertEqual(expanded[0]["settings"]["env_file"], str(Path(tmp) / "creds.env"))
        self.assertEqual(expanded[0]["settings"]["data_dir"], str(Path(tmp) / "dataset-root"))
        self.assertEqual(expanded[0]["settings"]["timeout"], 99)
        self.assertTrue(expanded[0]["settings"]["judge"])

    def test_schema_validates_example_workflow(self):
        ok, errors = validate_schemas.validate(
            ROOT / "schemas" / "workflow.schema.json", None, ROOT / "workflows" / "example.json"
        )
        self.assertTrue(ok, errors)


class DryRunTests(unittest.TestCase):
    def test_dry_run_prints_plan_without_creating_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dry"
            stdout, stderr = StringIO(), StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = workflow.main([str(ROOT / "workflows" / "example.json"), "--dry-run", "--out", str(out)])
            self.assertEqual(code, 0)
            plan = json.loads(stdout.getvalue())
            self.assertTrue(plan["dry_run"])
            self.assertEqual(len(plan["steps"]), 2)
            self.assertIn("arena.py", " ".join(plan["steps"][0]["command"]))
            self.assertFalse(out.exists())


class ExecutionTests(unittest.TestCase):
    def test_completed_step_writes_summary_and_score(self):
        rows = [{
            "topic": "psydefdetect", "framework": "autoresearchclaw", "status": "completed",
            "scoring_state": "independent_score", "score": 0.1197, "rank_eligible": True,
            "directory": "/tmp/run", "reason": None,
        }]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            stdout, stderr = StringIO(), StringIO()
            with mock.patch.object(workflow, "invoke_arena", fake_batch(rows)):
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = workflow.main([
                        str(ROOT / "workflows" / "example.json"), "--out", str(out),
                    ])
            self.assertEqual(code, 0)
            summary = json.loads((out / "workflow_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["summary"], {"total": 2, "completed": 2, "partial": 0, "failed": 0})
            self.assertEqual(summary["steps"][0]["results"][0]["score"], 0.1197)
            self.assertTrue((out / "psydef" / "console.log").is_file())
            self.assertIn("Workflow summary:", stdout.getvalue())

    def test_failure_does_not_stop_later_steps(self):
        completed = [{
            "topic": "psydefdetect", "framework": "autoresearchclaw", "status": "completed",
            "scoring_state": "independent_score", "score": 0.1, "rank_eligible": True,
            "directory": "/tmp/ok", "reason": None,
        }]
        failed = [{
            "topic": "arc_wbe_2026", "framework": "aris", "status": "failed",
            "scoring_state": None, "score": None, "rank_eligible": False,
            "directory": "/tmp/bad", "reason": "container failed",
        }]

        def invoke(command: list[str]) -> subprocess.CompletedProcess:
            if "autoresearchclaw" in command:
                return fake_batch(completed)(command)
            process = fake_batch(failed, returncode=1)(command)
            return process

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with mock.patch.object(workflow, "invoke_arena", invoke):
                with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    code = workflow.main([str(ROOT / "workflows" / "example.json"), "--out", str(out)])
            self.assertEqual(code, 1)
            summary = json.loads((out / "workflow_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["summary"], {"total": 2, "completed": 1, "partial": 0, "failed": 1})
            self.assertEqual(summary["steps"][1]["status"], "failed")
            self.assertIn("container failed", summary["steps"][1]["reason"])
            self.assertTrue((out / "arc" / "console.log").is_file())

    def test_partial_step_is_counted(self):
        rows = [
            {"topic": "psydefdetect", "framework": "autoresearchclaw", "status": "completed",
             "scoring_state": "independent_score", "score": 0.1, "rank_eligible": True,
             "directory": "/tmp/a", "reason": None},
            {"topic": "psydefdetect", "framework": "autoresearchclaw", "status": "failed",
             "scoring_state": None, "score": None, "rank_eligible": False,
             "directory": "/tmp/b", "reason": "boom"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with mock.patch.object(workflow, "invoke_arena", fake_batch(rows, returncode=1)):
                with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    code = workflow.main([str(ROOT / "workflows" / "example.json"), "--out", str(out)])
            self.assertEqual(code, 1)
            summary = json.loads((out / "workflow_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["steps"][0]["status"], "partial")
            self.assertEqual(summary["summary"]["partial"], 2)

    def test_existing_output_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.mkdir()
            with redirect_stderr(StringIO()):
                code = workflow.main([str(ROOT / "workflows" / "example.json"), "--out", str(out)])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
