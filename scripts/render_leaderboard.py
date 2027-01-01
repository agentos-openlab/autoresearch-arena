#!/usr/bin/env python3
"""Render the public leaderboard from the paper snapshot."""

from __future__ import annotations

import argparse
import csv
import html
import io
import itertools
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
TOPICS = {
    "arc_wbe_2026": ("ARC-WBE-2026", "Adjusted final-layer score", True),
    "babylm": ("BabyLM-10M", "Validation perplexity", True),
    "mountaincar_continuous": ("MountainCar-Continuous", "Mean reward", False),
    "psydefdetect": ("PsyDefDetect", "Macro-F1 over classes 1–8", False),
    "tdc_admet_tox": ("TDC-ADMET-Tox", "Macro-AUROC", False),
}
TOPICS_ZH = {
    "arc_wbe_2026": ("ARC-WBE-2026", "调整后的末层得分", True),
    "babylm": ("BabyLM-10M", "验证集困惑度", True),
    "mountaincar_continuous": ("MountainCar-Continuous", "平均奖励", False),
    "psydefdetect": ("PsyDefDetect", "类别 1–8 的 Macro-F1", False),
    "tdc_admet_tox": ("TDC-ADMET-Tox", "Macro-AUROC", False),
}
STATUSES = {"verified", "self_reported", "unverified", "missing"}
PUBLISHED_STATUSES = {"verified", "self_reported"}
MODEL_ORDER = ("DeepSeek-V4", "GPT-5.6-Luna", "GPT-6-Luna", "Kimi-K2.6")
FRAMEWORK_ORDER = (
    "AI-Researcher", "AI-Scientist-v2", "ARIS", "AutoResearchClaw",
    "DeepScientist", "Dr. Claw", "EvoScientist", "VeriLoop",
)
TOPIC_ORDER = ("arc_wbe_2026", "babylm", "mountaincar_continuous", "psydefdetect", "tdc_admet_tox")
TASK_ID_TO_TOPIC = {
    "arc": "arc_wbe_2026",
    "babylm": "babylm",
    "mc": "mountaincar_continuous",
    "psydef": "psydefdetect",
    "tdc": "tdc_admet_tox",
}
FIELDS = (
    "topic", "model", "protocol", "framework", "rank", "value", "status", "reviewed_runs", "source_sha256"
)
SHA256 = re.compile(r"[0-9a-f]{64}")


def group_key(row: dict) -> tuple:
    return row["topic"], row["model"], row["protocol"]


# Ranking and validation helpers for the stricter reviewed-evidence subset.
def validate(row: dict) -> None:
    for key in ("model", "framework", "protocol"):
        value = row.get(key)
        if not isinstance(value, str) or not value.strip() or any(char in value for char in "\r\n|"):
            raise ValueError(f"invalid {key}")
    topic, status = row.get("topic"), row.get("status")
    if topic not in TOPICS or status not in STATUSES:
        raise ValueError(f"unknown topic or result status: {topic}, {status}")
    if (status == "verified" and topic == "babylm") or (status == "self_reported" and topic != "babylm"):
        raise ValueError("BabyLM historical scores are self-reported and unranked")
    value, digest, count = row.get("value"), row.get("source_sha256"), row.get("reviewed_runs")
    if type(count) is not int or count < 0:
        raise ValueError("reviewed_runs must be a nonnegative integer")
    if status in {"verified", "self_reported"}:
        if type(value) not in (float, int) or not math.isfinite(value):
            raise ValueError("published scores require a finite number")
        if not isinstance(digest, str) or not SHA256.fullmatch(digest) or count < 1:
            raise ValueError("published scores require a source SHA-256 and a reviewed observation")
    elif value is not None or digest is not None or count != 0:
        raise ValueError("missing and unverified rows must have no score or score source")


def rank(entries: list[dict]) -> list[dict]:
    seen = set()
    for row in entries:
        validate(row)
        key = (*group_key(row), row["framework"])
        if key in seen:
            raise ValueError(f"duplicate historical evidence row: {key}")
        seen.add(key)
    output = []
    for (topic, _, _), group in itertools.groupby(sorted(entries, key=group_key), group_key):
        rows = list(group)
        direction = 1 if TOPICS[topic][2] else -1
        verified = sorted(
            (row for row in rows if row["status"] == "verified"),
            key=lambda row: (direction * row["value"], row["framework"]),
        )
        previous_score = None
        current_rank = None
        for position, row in enumerate(verified, start=1):
            if row["value"] != previous_score:
                current_rank = position
                previous_score = row["value"]
            output.append({**row, "rank": current_rank})
        output.extend(
            {**row, "rank": None}
            for row in sorted(rows, key=lambda row: row["framework"])
            if row["status"] != "verified"
        )
    return output


def csv_text(rows: list[dict]) -> str:
    rows = [row for row in rows if row["status"] in PUBLISHED_STATUSES]
    sink = io.StringIO(newline="")
    writer = csv.DictWriter(sink, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows({field: row[field] for field in FIELDS} for row in rows)
    return sink.getvalue()


def markdown_text(rows: list[dict], snapshot: dict) -> str:
    rows = [row for row in rows if row["status"] in PUBLISHED_STATUSES]
    lines = [
        "# Historical benchmark leaderboard", "",
        f"Paper snapshot: {snapshot['paper_version']}. "
        f"Reviewed score cells: {sum(r['status'] == 'verified' for r in rows)} ranked and "
        f"{sum(r['status'] == 'self_reported' for r in rows)} self-reported.", "",
        "Rankings compare frameworks within a task, model and evaluation protocol. Ties share a rank. "
        "The review covers selected paper observations, so the reviewed run count is a lower bound. "
        "The [review method](README.md) describes the acceptance criteria.", "",
        "[ARC-WBE-2026](#arc-wbe-2026) · [BabyLM-10M](#babylm-10m) · "
        "[MountainCar-Continuous](#mountaincar-continuous) · [PsyDefDetect](#psydefdetect) · "
        "[TDC-ADMET-Tox](#tdc-admet-tox)", "",
        "[Download CSV](leaderboard.csv) · [Paper snapshot data](../website/data/runs.json)", "",
    ]
    for topic, topic_rows in itertools.groupby(rows, key=lambda row: row["topic"]):
        name, metric, lower = TOPICS[topic]
        lines.extend([f"## {name}", "", f"{metric} ({'lower' if lower else 'higher'} is better).", ""])
        if topic == "babylm":
            lines.extend(["Framework-reported perplexity is shown for reference. "
                          "The shared-reference and framework-specific protocols are listed separately.", ""])
        for (_, model, protocol), group in itertools.groupby(topic_rows, group_key):
            lines.extend([f"### {model} · {protocol}", "", "| Rank | Framework | Score | Status |",
                          "|---:|---|---:|---|"])
            for row in group:
                score = "—" if row["value"] is None else str(row["value"])
                lines.append(f"| {row['rank'] or '—'} | {row['framework']} | {score} | "
                             f"{row['status'].replace('_', ' ')} |")
            lines.append("")
    return "\n".join(lines)


def markdown_text_zh(rows: list[dict], snapshot: dict) -> str:
    rows = [row for row in rows if row["status"] in PUBLISHED_STATUSES]
    lines = [
        "# 历史评测榜单", "",
        f"论文数据快照：{snapshot['paper_version']}。经复核的评分记录："
        f"{sum(r['status'] == 'verified' for r in rows)} 条有名次，"
        f"{sum(r['status'] == 'self_reported' for r in rows)} 条框架自报。", "",
        "榜单按任务、模型和评测协议分别比较框架。同分并列。复核范围为论文快照中选取的记录，"
        "因此复核运行数是下限。复核标准见[结果说明](README.md)。", "",
        "[ARC-WBE-2026](#arc-wbe-2026) · [BabyLM-10M](#babylm-10m) · "
        "[MountainCar-Continuous](#mountaincar-continuous) · [PsyDefDetect](#psydefdetect) · "
        "[TDC-ADMET-Tox](#tdc-admet-tox)", "",
        "[下载完整 CSV](leaderboard.csv) · [论文快照数据](../website/data/runs.json)", "",
    ]
    status_names = {
        "verified": "已核验",
        "self_reported": "框架自报",
        "unverified": "未核验",
        "missing": "缺失",
    }
    for topic, topic_rows in itertools.groupby(rows, key=lambda row: row["topic"]):
        name, metric, lower = TOPICS_ZH[topic]
        lines.extend([f"## {name}", "", f"{metric}（{'越低' if lower else '越高'}越好）。", ""])
        if topic == "babylm":
            lines.extend(["框架报告的困惑度仅供参考。共享参考协议与框架自有协议分别列出，均不参与排名。", ""])
        for (_, model, protocol), group in itertools.groupby(topic_rows, group_key):
            lines.extend([f"### {model} · {protocol}", "", "| 名次 | 框架 | 得分 | 状态 |", "|---:|---|---:|---|"])
            for row in group:
                score = "—" if row["value"] is None else str(row["value"])
                lines.append(f"| {row['rank'] or '—'} | {row['framework']} | {score} | {status_names[row['status']]} |")
            lines.append("")
    return "\n".join(lines)


def paper_runs() -> tuple[list[dict], dict]:
    """Load the paper snapshot's fixed framework × task × model design."""
    data = json.loads((ROOT / "website/data/leaderboard.json").read_text(encoding="utf-8"))
    frameworks = {
        entry["id"]: ("Dr. Claw" if entry["name"] == "DrClaw" else entry["name"])
        for entry in json.loads((ROOT / "website/data/frameworks.json").read_text(encoding="utf-8"))["items"]
    }
    tasks = {
        entry["id"]: entry["name"]
        for entry in json.loads((ROOT / "website/data/tasks.json").read_text(encoding="utf-8"))["items"]
    }
    topic_by_name = {name: topic for topic, (name, _, _) in TOPICS.items()}
    runs = []
    for run in data["items"]["runs"]:
        runs.append({
            "topic": topic_by_name[tasks[run["taskId"]]],
            "model": run["model"],
            "framework": frameworks[run["frameworkId"]],
            "value": run.get("value"),
            "display_value": run.get("displayValue"),
            "protocol": run.get("protocol"),
            "paper_best": bool(run.get("paperBest")),
        })
    expected = len(TOPIC_ORDER) * len(MODEL_ORDER) * len(FRAMEWORK_ORDER)
    keys = {(run["topic"], run["model"], run["framework"]) for run in runs}
    if len(runs) != expected or len(keys) != expected:
        raise ValueError(f"paper snapshot must contain {expected} unique design cells")
    return runs, data.get("meta", {})


def matrix_csv(runs: list[dict]) -> str:
    by_key = {(run["topic"], run["model"], run["framework"]): run for run in runs}
    fields = ("topic", "model", "framework", "value", "display_value", "protocol", "paper_best")
    sink = io.StringIO(newline="")
    writer = csv.DictWriter(sink, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for topic in TOPIC_ORDER:
        for model in MODEL_ORDER:
            for framework in FRAMEWORK_ORDER:
                run = by_key[(topic, model, framework)]
                writer.writerow({
                    "topic": topic,
                    "model": model,
                    "framework": framework,
                    "value": "" if run["value"] is None else run["value"],
                    "display_value": "" if run["display_value"] is None else run["display_value"],
                    "protocol": "" if run["protocol"] is None else run["protocol"],
                    "paper_best": "true" if run["paper_best"] else "false",
                })
    return sink.getvalue()


def matrix_markdown(runs: list[dict], meta: dict, *, zh: bool = False) -> str:
    by_key = {(run["topic"], run["model"], run["framework"]): run for run in runs}
    total = len(runs)
    scored = sum(1 for run in runs if run["value"] is not None)
    missing = total - scored
    snapshot = meta.get("paperDataVersion") or meta.get("snapshot") or "unknown"
    if zh:
        lines = [
            "# 历史评测榜单", "",
            f"论文数据快照：{snapshot}。共 {total} 个设计单元：{scored} 项有记录的成绩，{missing} 项缺失。", "",
            "成绩按论文公布精度显示，缺失单元记为 —。不同任务之间不合并分数。", "",
            "[ARC-WBE-2026](#arc-wbe-2026) · [BabyLM-10M](#babylm-10m) · "
            "[MountainCar-Continuous](#mountaincar-continuous) · [PsyDefDetect](#psydefdetect) · "
            "[TDC-ADMET-Tox](#tdc-admet-tox)", "",
            "[下载完整 CSV](leaderboard.csv) · [论文快照数据](../website/data/runs.json) · "
            "[复核证据](historical-evidence.json) · "
            "[交互式网站](https://agentos-openlab.github.io/autoresearch-arena/zh/)", "",
        ]
        for topic in TOPIC_ORDER:
            name, metric, lower = TOPICS_ZH[topic]
            lines.extend([f"## {name}", "", f"{metric}（{'越低' if lower else '越高'}越好）。", ""])
            if topic == "babylm":
                lines.extend([
                    "AI-Scientist-v2 使用共享参考评价器，其他框架使用各自的验证协议。"
                    "不同协议的困惑度不跨框架比较。", "",
                ])
            lines.append("| 科研框架 | " + " | ".join(MODEL_ORDER) + " |")
            lines.append("| --- | " + " | ".join(["---:"] * len(MODEL_ORDER)) + " |")
            for framework in FRAMEWORK_ORDER:
                cells = [
                    by_key[(topic, model, framework)]["display_value"] or "—"
                    for model in MODEL_ORDER
                ]
                lines.append(f"| {framework} | " + " | ".join(cells) + " |")
            lines.append("")
        return "\n".join(lines)
    lines = [
        "# Historical benchmark leaderboard", "",
        f"Paper snapshot: {snapshot}. {total} design cells: {scored} recorded scores and {missing} missing.", "",
        "Scores are shown at the paper's published precision. Missing cells are marked —. "
        "Scores are not combined across tasks. VeriLoop (08) is a post-snapshot addition, "
        "not part of the 2026-10-15 paper snapshot.", "",
        "[ARC-WBE-2026](#arc-wbe-2026) · [BabyLM-10M](#babylm-10m) · "
        "[MountainCar-Continuous](#mountaincar-continuous) · [PsyDefDetect](#psydefdetect) · "
        "[TDC-ADMET-Tox](#tdc-admet-tox)", "",
        "[Download CSV](leaderboard.csv) · [Paper snapshot data](../website/data/runs.json) · "
        "[Reviewed evidence](historical-evidence.json) · "
        "[Interactive website](https://agentos-openlab.github.io/autoresearch-arena/)", "",
    ]
    for topic in TOPIC_ORDER:
        name, metric, lower = TOPICS[topic]
        lines.extend([f"## {name}", "", f"{metric} ({'lower' if lower else 'higher'} is better).", ""])
        if topic == "babylm":
            lines.extend([
                "AI-Scientist-v2 uses a shared-reference evaluator; other entries use framework-specific "
                "validation. Perplexities are not compared across protocols.", "",
            ])
        lines.append("| Framework | " + " | ".join(MODEL_ORDER) + " |")
        lines.append("| --- | " + " | ".join(["---:"] * len(MODEL_ORDER)) + " |")
        for framework in FRAMEWORK_ORDER:
            cells = [
                by_key[(topic, model, framework)]["display_value"] or "—"
                for model in MODEL_ORDER
            ]
            lines.append(f"| {framework} | " + " | ".join(cells) + " |")
        lines.append("")
    return "\n".join(lines)


def readme_figure_svg(snapshot: dict) -> str:
    """Render the leaderboard's six-dimensional process-profile radar chart."""
    width, height = 1440, 930
    profile_data = json.loads((ROOT / "website/data/leaderboard.json").read_text(encoding="utf-8"))["items"]
    framework_data = json.loads((ROOT / "website/data/frameworks.json").read_text(encoding="utf-8"))["items"]
    framework_names = {entry["id"]: entry["name"] for entry in framework_data}
    profiles = [p for p in profile_data["profiles"] if p["frameworkId"] != "08"]
    dimensions = [
        "Plan quality",
        "Plan–execution alignment",
        "Execution robustness",
        "Observation use",
        "Evidence–conclusion closure",
        "State consistency",
    ]
    colors = ["#1a4b7c", "#a76931", "#457d71", "#854b68", "#687caa", "#9a763b", "#667682"]

    def text(
        x: float,
        y: float,
        value: str,
        *,
        size: int = 13,
        color: str = "#24384a",
        weight: str = "400",
        anchor: str = "start",
    ) -> str:
        return (
            f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-family="Arial,sans-serif" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(value)}</text>'
        )

    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">AutoResearch Arena six-dimensional process profiles</title>',
        '<desc id="desc">A radar chart showing six historical Judge-coded process-profile dimensions for seven frameworks. The dimensions are descriptive and do not form an overall ranking.</desc>',
        '<rect width="100%" height="100%" fill="#f4f7fa"/>',
        text(60, 48, "AUTORESEARCH ARENA · HISTORICAL RESULTS", size=12, color="#397e78", weight="700"),
        text(60, 96, "Research process profiles", size=36, color="#183149", weight="700"),
        text(60, 128, f"Paper snapshot {snapshot['paper_version']} · seven frameworks · scale 0–1", size=15, color="#61788a"),
        '<rect x="60" y="158" width="1320" height="744" rx="14" fill="#ffffff" stroke="#dce5ec"/>',
        text(90, 202, "Six Judge-coded dimensions · common cohort of 10 conditions", size=14, color="#61788a"),
    ]

    center_x, center_y, radius = 720.0, 505.0, 232.0
    angles = [-math.pi / 2 + index * math.tau / len(dimensions) for index in range(len(dimensions))]
    for step in range(5, 0, -1):
        scale = step / 5
        ring_points = " ".join(
            f"{center_x + radius * scale * math.cos(angle):.1f},{center_y + radius * scale * math.sin(angle):.1f}"
            for angle in angles
        )
        fill = "#f4f8fb" if step % 2 else "#ffffff"
        pieces.append(f'<polygon points="{ring_points}" fill="{fill}" stroke="#dce5ec" stroke-width="1"/>')

    for index, angle in enumerate(angles):
        x_end = center_x + radius * math.cos(angle)
        y_end = center_y + radius * math.sin(angle)
        pieces.append(
            f'<line x1="{center_x:.1f}" y1="{center_y:.1f}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="#dce5ec"/>'
        )
        label_radius = radius + 34
        label_x = center_x + label_radius * math.cos(angle)
        label_y = center_y + label_radius * math.sin(angle) + 4
        anchor = "start" if math.cos(angle) > 0.2 else "end" if math.cos(angle) < -0.2 else "middle"
        pieces.append(text(label_x, label_y, dimensions[index], size=14, color="#4f6576", weight="700", anchor=anchor))

    for index, profile in enumerate(profiles):
        framework = framework_names[profile["frameworkId"]]
        if framework == "DrClaw":
            framework = "Dr. Claw"
        color = colors[index % len(colors)]
        values = profile["values"]
        polygon_points = " ".join(
            f"{center_x + radius * value * math.cos(angle):.1f},{center_y + radius * value * math.sin(angle):.1f}"
            for value, angle in zip(values, angles, strict=True)
        )
        pieces.append(
            f'<polygon points="{polygon_points}" fill="{color}" fill-opacity="0.07" '
            f'stroke="{color}" stroke-width="2" stroke-opacity="0.82"/>'
        )
        for value, angle in zip(values, angles, strict=True):
            point_x = center_x + radius * value * math.cos(angle)
            point_y = center_y + radius * value * math.sin(angle)
            pieces.append(f'<circle cx="{point_x:.1f}" cy="{point_y:.1f}" r="2.8" fill="{color}"/>')
        legend_x = (210 + index * 300) if index < 4 else (360 + (index - 4) * 300)
        legend_y = 832 if index < 4 else 862
        pieces.append(f'<circle cx="{legend_x}" cy="{legend_y - 4}" r="4" fill="{color}"/>')
        pieces.append(text(legend_x + 10, legend_y, framework, size=12, color="#40576a"))

    pieces.extend([
        text(90, 890, "Ordinal process means; descriptive profiles, not an overall ranking.", size=11, color="#667d8d"),
        '</svg>',
    ])
    return "\n".join(pieces) + "\n"


def framework_radar_cards_svg(snapshot: dict) -> str:
    """Render the paper's six-dimensional process-profile cards."""
    width, height = 1992, 1008
    profile_data = json.loads((ROOT / "website/data/leaderboard.json").read_text(encoding="utf-8"))["items"]
    framework_data = json.loads((ROOT / "website/data/frameworks.json").read_text(encoding="utf-8"))["items"]
    framework_names = {entry["id"]: entry["name"] for entry in framework_data}
    profiles = sorted(profile_data["profiles"], key=lambda entry: entry["frameworkId"])
    if len(profiles) != 8 or any(
        (profile.get("conditions") != 9 if profile["frameworkId"] == "08" else profile.get("conditions") != 10)
        for profile in profiles
    ):
        raise ValueError("expected eight profiles: seven on ten conditions and VeriLoop on nine")

    blue = "#0072B2"
    blue_edge = "#0067A0"
    blue_dot = "#006CA9"
    grid = "#D5DEE6"
    ink = "#22384A"
    font = "Arial, Helvetica, sans-serif"
    pt = 25.4 / 72  # millimetres per typographic point
    scale = width / 166.0  # pixels per TikZ millimetre

    def polar(cx: float, cy: float, angle: float, radius: float) -> tuple[float, float]:
        radians = math.radians(angle)
        return cx + radius * math.cos(radians), cy + radius * math.sin(radians)

    def text(
        x: float,
        y: float,
        value: str,
        *,
        size: float = 6.4,
        color: str = ink,
        weight: str = "400",
        anchor: str = "middle",
    ) -> str:
        # Coordinates follow the paper TikZ: millimetres, origin at bottom left.
        # Use an explicit baseline offset instead of dominant-baseline: some
        # Markdown/SVG renderers ignore that attribute and shift the text.
        baseline_mm = y - 0.35 * size
        return (
            f'<text x="{x * scale:.2f}" y="{(84 - baseline_mm) * scale:.2f}" fill="{color}" '
            f'font-family="{font}" font-size="{size * pt * scale:.3f}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{html.escape(value)}</text>'
        )

    def circle(
        x: float,
        y: float,
        radius: float,
        *,
        fill: str,
        stroke: str = "none",
        stroke_width: float = 0.0,
    ) -> str:
        stroke_attr = (
            f' stroke="{stroke}" stroke-width="{stroke_width * scale:.3f}"'
            if stroke != "none"
            else ""
        )
        return f'<circle cx="{x * scale:.2f}" cy="{(84 - y) * scale:.2f}" r="{radius * scale:.2f}" fill="{fill}"{stroke_attr}/>'

    centers = [
        (15.00, 61.00),
        (45.00, 61.00),
        (75.00, 61.00),
        (105.00, 61.00),
        (15.00, 23.00),
        (45.00, 23.00),
        (75.00, 23.00),
        (105.00, 23.00),
    ]
    angles = [90.0, 30.0, -30.0, -90.0, -150.0, 150.0]
    dimensions = ["PQ", "PEA", "ER", "OU", "ECC", "SC"]
    radius = 9.20
    label_radius = 12.30

    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {166 * scale:.0f} {84 * scale:.0f}" role="img" '
        'aria-labelledby="profiles-title profiles-desc">',
        '<title id="profiles-title">Six-dimensional process profiles</title>',
        '<desc id="profiles-desc">Eight radar charts: the historical seven frameworks on the same ten task–model conditions, and VeriLoop on nine post-snapshot conditions measured only on the two available backbones. Shared 0 to 1 scale; descriptive, not an overall ranking.</desc>',
        f'<rect width="{166 * scale:.0f}" height="{84 * scale:.0f}" fill="#ffffff"/>',
        text(1, 82, "Six-dimensional process profiles", size=8.2, weight="700", anchor="start"),
        text(165, 82, "Ten conditions each · VeriLoop uses nine", size=6.7, anchor="end"),
    ]

    for profile, (cx, cy) in zip(profiles, centers, strict=True):
        name = framework_names[profile["frameworkId"]]
        if profile.get("conditions") == 9:
            name += " · 9 conditions"
        pieces.append(text(cx, cy + 15.70, name, size=8.1, weight="700"))

        for ring in (4.60, 9.20):
            pieces.append(circle(cx, cy, ring, fill="none", stroke=grid, stroke_width=0.35 * pt))
        for angle in angles:
            end_x, end_y = polar(cx, cy, angle, radius)
            pieces.append(
                f'<line x1="{cx * scale:.2f}" y1="{(84 - cy) * scale:.2f}" x2="{end_x * scale:.2f}" y2="{(84 - end_y) * scale:.2f}" '
                f'stroke="{grid}" stroke-width="{0.3 * pt * scale:.3f}"/>'
            )
        for code, angle in zip(dimensions, angles, strict=True):
            label_x, label_y = polar(cx, cy, angle, label_radius)
            pieces.append(text(label_x, label_y, code, size=6.8))

        values = profile["values"]
        if len(values) != len(angles):
            raise ValueError(f"expected {len(angles)} process values, found {len(values)}")
        vertices = [
            polar(cx, cy, angle, radius * value)
            for value, angle in zip(values, angles, strict=True)
        ]
        points = " ".join(f"{x * scale:.2f},{(84 - y) * scale:.2f}" for x, y in vertices)
        pieces.append(
            f'<polygon points="{points}" fill="{blue}" fill-opacity="0.20" '
            f'stroke="{blue_edge}" stroke-width="{0.75 * pt * scale:.3f}"/>'
        )
        for x, y in vertices:
            pieces.append(circle(x, y, 0.48, fill=blue_dot))

    pieces.append(
        f'<rect x="{125.20 * scale:.2f}" y="{(84 - 41.00) * scale:.2f}" width="{40.00 * scale:.2f}" height="{37.00 * scale:.2f}" rx="{0.80 * scale:.2f}" fill="none" '
        f'stroke="{grid}" stroke-width="{0.4 * pt * scale:.3f}"/>'
    )
    pieces.append(text(127.20, 37.60, "Scale: 0–1; rings at 0.5 and 1.0", size=6.8, weight="700", anchor="start"))
    for y, label in zip(
        (33.20, 28.80, 24.40, 20.00, 15.60, 11.20),
        (
            "PQ: Plan Quality",
            "PEA: Plan–Execution Alignment",
            "ER: Execution Robustness",
            "OU: Observation Use",
            "ECC: Evidence–Conclusion Closure",
            "SC: State Consistency",
        ),
        strict=True,
    ):
        pieces.append(text(127.20, y, label, size=6.4, anchor="start"))

    pieces.append("</svg>")
    return "\n".join(pieces) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if committed outputs are stale")
    args = parser.parse_args()
    runs, meta = paper_runs()
    snapshot = {"paper_version": meta.get("paperDataVersion") or meta.get("snapshot") or "unknown"}
    artifacts = {
        "leaderboard.csv": matrix_csv(runs),
        "leaderboard.md": matrix_markdown(runs, meta),
        "leaderboard.zh-CN.md": matrix_markdown(runs, meta, zh=True),
    }
    for name, content in artifacts.items():
        path = RESULTS / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                parser.exit(1, f"stale leaderboard output: {name}\n")
        else:
            path.write_text(content, encoding="utf-8")
    figure_path = ROOT / "assets" / "leaderboard-snapshot.svg"
    figure_content = readme_figure_svg(snapshot)
    if args.check:
        if not figure_path.is_file() or figure_path.read_text(encoding="utf-8") != figure_content:
            parser.exit(1, f"stale leaderboard output: {figure_path.relative_to(ROOT)}\n")
    else:
        figure_path.parent.mkdir(parents=True, exist_ok=True)
        figure_path.write_text(figure_content, encoding="utf-8")
    cards_path = ROOT / "assets" / "process-profiles.svg"
    cards_content = framework_radar_cards_svg(snapshot)
    if args.check:
        if not cards_path.is_file() or cards_path.read_text(encoding="utf-8") != cards_content:
            parser.exit(1, f"stale leaderboard output: {cards_path.relative_to(ROOT)}\n")
    else:
        cards_path.parent.mkdir(parents=True, exist_ok=True)
        cards_path.write_text(cards_content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
