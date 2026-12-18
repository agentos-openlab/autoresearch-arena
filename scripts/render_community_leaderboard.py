#!/usr/bin/env python3
"""Render the post-snapshot community leaderboard (VeriLoop runs)."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
DATA = ROOT / "website/data/community.json"
TASKS = {
    "arc": ("ARC-WBE-2026", "Adjusted final-layer score", True),
    "babylm": ("BabyLM-10M", "Validation perplexity", True),
    "mc": ("MountainCar-Continuous", "Mean reward", False),
    "psydef": ("PsyDefDetect", "Macro-F1 (labels 1–8)", False),
    "tdc": ("TDC-ADMET-Tox", "Mean AUROC (AMES, hERG, DILI)", False),
}
TASKS_ZH = {
    "arc": ("ARC-WBE-2026", "调整后的末层得分", True),
    "babylm": ("BabyLM-10M", "验证集困惑度", True),
    "mc": ("MountainCar-Continuous", "平均奖励", False),
    "psydef": ("PsyDefDetect", "类别 1–8 的 Macro-F1", False),
    "tdc": ("TDC-ADMET-Tox", "三端点平均 AUROC", False),
}
ORDER = ("arc", "babylm", "mc", "psydef", "tdc")
STATUSES = {"verified", "self_reported"}
FIELDS = ("task", "model", "metric", "direction", "score", "display_score", "status", "protocol", "run_id", "score_source", "split", "evidence")


def load() -> tuple[dict, list[dict]]:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    meta, items = payload.get("meta"), payload.get("items")
    if not isinstance(meta, dict) or not isinstance(items, list):
        raise SystemExit("community.json must contain meta and items")
    seen = set()
    for item in items:
        task, status = item.get("taskId"), item.get("status")
        if task not in TASKS or status not in STATUSES:
            raise SystemExit(f"invalid community row: {item.get('id')}")
        if task == "babylm" and status != "self_reported":
            raise SystemExit("BabyLM community scores must be self-reported")
        if task != "babylm" and status != "verified":
            raise SystemExit("non-BabyLM community scores must be verified")
        value = item.get("value")
        if type(value) not in (int, float) or not math.isfinite(value):
            raise SystemExit(f"community row has no finite score: {item.get('id')}")
        if item.get("id") in seen:
            raise SystemExit(f"duplicate community row: {item.get('id')}")
        seen.add(item.get("id"))
    return meta, items


def csv_text(items: list[dict]) -> str:
    sink = io.StringIO(newline="")
    writer = csv.DictWriter(sink, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for item in sorted(items, key=lambda row: ORDER.index(row["taskId"])):
        writer.writerow({
            "task": item["taskId"],
            "model": item["model"],
            "metric": item["metric"],
            "direction": item["direction"],
            "score": item["value"],
            "display_score": item["displayValue"],
            "status": item["status"],
            "protocol": item.get("protocol") or "",
            "run_id": item["runId"],
            "score_source": item["scoreSource"],
            "split": item["split"],
            "evidence": ";".join(f"{row['kind']}:{row['sha256']}" for row in item["evidence"]),
        })
    return sink.getvalue()


def markdown_text(meta: dict, items: list[dict], *, zh: bool = False) -> str:
    by_task = {(item["taskId"], item["model"]): item for item in items}
    if zh:
        lines = [
            "# 社区排行榜（快照后）", "",
            f"日期：{meta['date']}。框架：{meta['framework']}；"
            f"适配器 pin：`{meta['adapterPinnedCommit'][:12]}`。", "",
            "这些运行在冻结的论文快照之后收集，**不属于论文矩阵**，只在同一任务与协议内比较。"
            "原始运行目录不入库，每行给出 run id 与评分来源。", "",
            "| 任务 | 模型 | 指标 | 得分 | 状态 |",
            "|---|---|---|---:|---|",
        ]
        for task_id in ORDER:
            for model in meta.get("modelOrder") or sorted({item["model"] for item in items}):
                item = by_task.get((task_id, model))
                if item is None:
                    continue
                name, metric, _ = TASKS_ZH[task_id]
                status = "已核验" if item["status"] == "verified" else "框架自报"
                lines.append(f"| {name} | {item['model']} | {metric} | {item['displayValue']} | {status} |")
        lines.extend([
            "", "BabyLM 困惑度为框架自报，不参与排名。共享参考协议与框架自有协议不跨协议比较。", "",
            "完整字段与证据指纹见 [`community-leaderboard.csv`](community-leaderboard.csv)。", "",
        ])
        return "\n".join(lines)
    lines = [
        "# Community leaderboard (post-snapshot)", "",
        f"Date: {meta['date']}. Framework: {meta['framework']}; "
        f"adapter pinned at `{meta['adapterPinnedCommit'][:12]}`.", "",
        "These runs were collected after the frozen paper snapshot. They are **not part of the paper "
        "matrix** and are compared only within the same task and protocol. Raw run directories stay "
        "outside the repository; each row carries its run id and score source.", "",
        "| Task | Model | Metric | Score | Status |",
        "|---|---|---|---:|---|",
    ]
    for task_id in ORDER:
        for model in meta.get("modelOrder") or sorted({item["model"] for item in items}):
            item = by_task.get((task_id, model))
            if item is None:
                continue
            name, metric, _ = TASKS[task_id]
            status = "verified" if item["status"] == "verified" else "self-reported"
            lines.append(f"| {name} | {item['model']} | {metric} | {item['displayValue']} | {status} |")
    lines.extend([
        "", "BabyLM perplexity is framework self-reported and is not ranked. Shared-reference and "
        "framework-specific protocols are not compared across protocols.", "",
        "Full fields and evidence fingerprints are in [`community-leaderboard.csv`](community-leaderboard.csv).", "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if committed outputs are stale")
    args = parser.parse_args()
    meta, items = load()
    artifacts = {
        "community-leaderboard.csv": csv_text(items),
        "community-leaderboard.md": markdown_text(meta, items),
        "community-leaderboard.zh-CN.md": markdown_text(meta, items, zh=True),
    }
    for name, content in artifacts.items():
        path = RESULTS / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                parser.exit(1, f"stale community leaderboard output: {name}\n")
        else:
            path.write_text(content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
