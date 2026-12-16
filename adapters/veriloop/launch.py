"""Start the VeriLoop OpenAI-compatible research agent through its native CLI."""

from __future__ import annotations

import os
from urllib.parse import urlsplit

endpoint = urlsplit(os.environ["OPENAI_BASE_URL"])
if (
    endpoint.scheme not in ("http", "https")
    or not endpoint.hostname
    or endpoint.username
    or endpoint.password
):
    raise SystemExit("OPENAI_BASE_URL must be an HTTP(S) API base URL without credentials")

# Ensure required provider variables are present before exec.
_ = os.environ["OPENAI_API_KEY"]
_ = os.environ["OPENAI_MODEL"]

# Host scorers stage framework-written artifacts, so keep them readable even if
# the image ships a restrictive default umask.
os.umask(0o022)

# Per-topic turn budgets. VeriLoop defaults to 48 turns, but measured native
# completions on these topics need 98-256 turns (ARC 243, MountainCar 256,
# BabyLM 255, TDC 98). An explicit VERILOOP_MAX_TURNS still wins.
_TURN_BUDGET = {
    "arc_wbe_2026": "256",
    "mountaincar_continuous": "256",
    "babylm": "256",
    "tdc_admet_tox": "128",
    "psydefdetect": "128",
}
_budget = _TURN_BUDGET.get(os.environ.get("ARENA_TOPIC", ""))
if _budget is not None:
    os.environ.setdefault("VERILOOP_MAX_TURNS", _budget)

# The Arena runner caps containers at 512 PIDs. XLA sizes its CPU thread pool
# from the host's visible CPUs (384 here), so JAX initialization fails with
# pthread_create errors. MountainCar-Continuous is the JAX topic: restrict the
# CPU affinity and force CPU-only, modestly threaded BLAS for that topic only.
if os.environ.get("ARENA_TOPIC") == "mountaincar_continuous":
    try:
        visible = sorted(os.sched_getaffinity(0))[:32]
        os.sched_setaffinity(0, set(visible))
    except (AttributeError, OSError):
        pass
    os.environ.setdefault("JAX_PLATFORMS", "cpu")
    os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=false")
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
    os.environ.setdefault("MKL_NUM_THREADS", "4")

agent_script = os.environ.get("VERILOOP_ARENA_AGENT", "/opt/framework/tools/arena_agent.py")
os.execvp("python3", ["python3", agent_script])
