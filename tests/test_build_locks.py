#!/usr/bin/env python3
"""Concurrency regression tests for image and source-cache locks."""
from __future__ import annotations

import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import arena  # noqa: E402


class BuildLockTests(unittest.TestCase):
    def _adapter(self, root: Path, name: str) -> dict:
        directory = root / name
        directory.mkdir()
        (directory / "Dockerfile").write_text(f"FROM scratch\n# {name}\n", encoding="utf-8")
        return {"id": name, "directory": directory, "upstream_commit": "a" * 40,
                "upstream_url": "https://example.test/repo"}

    def _run_threads(self, targets):
        results = []
        threads = [threading.Thread(target=lambda fn=fn: results.append(fn())) for fn in targets]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return results

    def test_prepare_image_serializes_same_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adapter = self._adapter(root, "one")
            route = {"dockerfile": "Dockerfile"}
            active = []
            peak = []
            lock = threading.Lock()

            def fake_run(*args, **kwargs):
                with lock:
                    active.append(1)
                    peak.append(len(active))
                time.sleep(0.15)
                with lock:
                    active.pop()
                return arena.subprocess.CompletedProcess(args[0], 0)

            with patch.object(arena.subprocess, "run", side_effect=fake_run):
                self._run_threads([
                    lambda: arena.prepare_image(adapter, route, root / "cache"),
                    lambda: arena.prepare_image(adapter, route, root / "cache"),
                ])
            self.assertEqual(max(peak), 1)

    def test_prepare_image_allows_independent_adapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            one = self._adapter(root, "one")
            two = self._adapter(root, "two")
            barrier = threading.Barrier(2, timeout=2)
            reached = []

            def fake_run(*args, **kwargs):
                try:
                    barrier.wait()
                    reached.append(True)
                except threading.BrokenBarrierError:
                    reached.append(False)
                return arena.subprocess.CompletedProcess(args[0], 0)

            with patch.object(arena.subprocess, "run", side_effect=fake_run):
                self._run_threads([
                    lambda: arena.prepare_image(one, {"dockerfile": "Dockerfile"}, root / "cache"),
                    lambda: arena.prepare_image(two, {"dockerfile": "Dockerfile"}, root / "cache"),
                ])
            self.assertEqual(reached, [True, True])

    def test_cold_source_cache_is_cloned_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adapter = self._adapter(root, "one")
            revision = adapter["upstream_commit"]
            clones = []

            def fake_check_call(command, label, *, timeout=None, quiet=False):
                if "init" in command:
                    target = Path(command[-1])
                    target.mkdir(parents=True, exist_ok=True)
                    (target / ".git").mkdir()
                    clones.append(label)
                    time.sleep(0.15)
                elif "fetch" in command or "checkout" in command:
                    time.sleep(0.01)

            def fake_check_output(command, **kwargs):
                return revision + "\n" if "rev-parse" in command else ""

            with patch.object(arena, "check_call", side_effect=fake_check_call), \
                 patch.object(arena.subprocess, "check_output", side_effect=fake_check_output):
                self._run_threads([
                    lambda: arena.checkout_framework(adapter, root / "cache"),
                    lambda: arena.checkout_framework(adapter, root / "cache"),
                ])
            self.assertEqual(len(clones), 1)
            self.assertTrue((root / "cache" / "sources" / f"one-{revision}" / ".git").is_dir())


if __name__ == "__main__":
    unittest.main()
