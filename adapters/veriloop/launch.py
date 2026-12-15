"""Start the VeriLoop research orchestrator through its native CLI."""

from __future__ import annotations

import os
from pathlib import Path

workspace = os.environ.get("WORKSPACE", "/workspace")
provider = os.environ.get("VERILOOP_PROVIDER", "offline")
veriloop_bin = os.environ.get("VERILOOP_BIN", "/opt/framework/veriloop")
objective = Path("/input/prompt.txt").read_text(encoding="utf-8")

cmd = [
    "python3",
    veriloop_bin,
    "research",
    "-w",
    workspace,
    "--level",
    "1",
    "--idea",
    objective,
    "--sandbox",
    "local",
    "--provider",
    provider,
    "--json",
]
os.execvp("python3", cmd)
