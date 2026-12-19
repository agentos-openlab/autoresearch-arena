#!/usr/bin/env python3
"""Render the post-snapshot VeriLoop six-dimensional process profile figure."""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "website/data/veriloop-process-profile.json"
OUT = ROOT / "assets/veriloop-process-profile.svg"
DIMENSIONS = ("PQ", "PEA", "ER", "OU", "ECC", "SC")
COLORS = {"all": "#1a4b7c", "gpt": "#a76931", "ds": "#457d71"}
DASHES = {"all": "", "gpt": ' stroke-dasharray="7 4"', "ds": ' stroke-dasharray="2 4"'}
WIDTH, HEIGHT = 1000, 560
CX, CY, RADIUS = 360.0, 320.0, 200.0


def text(x: float, y: float, value: str, *, size: int = 13, color: str = "#24384a",
         weight: str = "400", anchor: str = "start") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-family="Arial,sans-serif" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(value)}</text>'
    )


def points(values: list[float]) -> str:
    return " ".join(
        f"{CX + RADIUS * value * math.cos(angle):.1f},{CY + RADIUS * value * math.sin(angle):.1f}"
        for value, angle in zip(values, angles(), strict=True)
    )


def angles() -> list[float]:
    return [-math.pi / 2 + index * math.tau / len(DIMENSIONS) for index in range(len(DIMENSIONS))]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the figure is stale")
    args = parser.parse_args()
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    meta, series = payload["meta"], payload["series"]
    assert [s["id"] for s in series] == ["all", "gpt", "ds"]

    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="vl-title vl-desc">',
        '<title id="vl-title">VeriLoop six-dimensional process profile</title>',
        '<desc id="vl-desc">Post-snapshot VeriLoop process profile measured on nine conditions from the two backbones available for its leaderboard row: five runs from one backbone and four from the other.</desc>',
        '<rect width="100%" height="100%" fill="#f4f7fa"/>',
        text(48, 44, "AUTORESEARCH ARENA · POST-SNAPSHOT COMMUNITY ROW", size=12, color="#397e78", weight="700"),
        text(48, 82, "VeriLoop · process profile", size=30, color="#183149", weight="700"),
        text(48, 110, "Nine conditions · measured only on the two backbones available for the VeriLoop leaderboard row", size=14, color="#61788a"),
        '<rect x="48" y="140" width="904" height="376" rx="14" fill="#ffffff" stroke="#dce5ec"/>',
    ]

    for step in range(5, 0, -1):
        scale = step / 5
        ring = " ".join(
            f"{CX + RADIUS * scale * math.cos(angle):.1f},{CY + RADIUS * scale * math.sin(angle):.1f}"
            for angle in angles()
        )
        pieces.append(f'<polygon points="{ring}" fill="{"#f4f8fb" if step % 2 else "#ffffff"}" stroke="#dce5ec"/>')

    for index, angle in enumerate(angles()):
        x_end = CX + RADIUS * math.cos(angle)
        y_end = CY + RADIUS * math.sin(angle)
        pieces.append(f'<line x1="{CX}" y1="{CY}" x2="{x_end:.1f}" y2="{y_end:.1f}" stroke="#dce5ec"/>')
        label_x = CX + (RADIUS + 30) * math.cos(angle)
        label_y = CY + (RADIUS + 30) * math.sin(angle) + 4
        pieces.append(text(label_x, label_y, DIMENSIONS[index], size=14, color="#4f6576", weight="700", anchor="middle"))

    for item in series:
        pieces.append(
            f'<polygon points="{points(item["values"])}" fill="{COLORS[item["id"]]}" fill-opacity="0.06" '
            f'stroke="{COLORS[item["id"]]}" stroke-width="2" {DASHES[item["id"]]}/>'
        )
        for value, angle in zip(item["values"], angles(), strict=True):
            pieces.append(
                f'<circle cx="{CX + RADIUS * value * math.cos(angle):.1f}" '
                f'cy="{CY + RADIUS * value * math.sin(angle):.1f}" r="2.6" fill="{COLORS[item["id"]]}"/>'
            )

    # Legend and values table on the right.
    legend_x = 640
    pieces.append(text(legend_x, 190, "SERIES", size=11, color="#667d8d", weight="700"))
    for index, item in enumerate(series):
        y = 216 + index * 26
        pieces.append(f'<line x1="{legend_x}" y1="{y - 4}" x2="{legend_x + 26}" y2="{y - 4}" stroke="{COLORS[item["id"]]}" stroke-width="3" {DASHES[item["id"]]}/>')
        pieces.append(text(legend_x + 34, y, item["label"], size=13, color="#24384a"))

    pieces.append(text(legend_x, 330, "DIMENSION MEANS", size=11, color="#667d8d", weight="700"))
    pieces.append(text(legend_x + 96, 330, "ALL", size=10, color="#667d8d", weight="700", anchor="end"))
    pieces.append(text(legend_x + 176, 330, "GPT", size=10, color="#667d8d", weight="700", anchor="end"))
    pieces.append(text(legend_x + 256, 330, "DS", size=10, color="#667d8d", weight="700", anchor="end"))
    for index, dimension in enumerate(DIMENSIONS):
        y = 356 + index * 24
        pieces.append(text(legend_x, y, dimension, size=12, color="#24384a", weight="700"))
        for offset, item in ((96, series[0]), (176, series[1]), (256, series[2])):
            pieces.append(text(legend_x + offset, y, f"{item['values'][index]:.3f}", size=12, color="#40576a", anchor="end"))

    pieces.extend([
        text(48, 502, f"Judge: {meta['judgeVersion']} · nine runs from the two available backbones · descriptive means, not an overall ranking.", size=12, color="#667d8d"),
        text(48, 524, "The judge model shares a family with one backbone; the profile is not comparable to the seven-framework ten-condition historical cohort.", size=12, color="#667d8d"),
        "</svg>",
    ])
    content = "\n".join(pieces) + "\n"
    if args.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != content:
            parser.exit(1, f"stale process-profile figure: {OUT.relative_to(ROOT)}\n")
        return 0
    OUT.write_text(content, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
