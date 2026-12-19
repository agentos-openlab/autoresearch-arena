#!/usr/bin/env python3
"""Render the combined VeriLoop process profile in the README card style."""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "website/data/veriloop-process-profile.json"
OUT = ROOT / "assets/veriloop-process-profile.svg"
CODES = ("PQ", "PEA", "ER", "OU", "ECC", "SC")
INK = "#22384A"
GRID = "#D5DEE6"
BLUE = "#0072B2"
BLUE_EDGE = "#0067A0"
BLUE_DOT = "#006CA9"
FONT = "Arial, Helvetica, sans-serif"
WIDTH, HEIGHT = 1000, 620
CX, CY, RADIUS = 500.0, 300.0, 170.0
LABEL_RADIUS = 212.0
ANGLES = [90.0, 30.0, -30.0, -90.0, -150.0, 150.0]


def polar(angle: float, radius: float) -> tuple[float, float]:
    radians = math.radians(angle)
    return CX + radius * math.cos(radians), CY + radius * math.sin(radians)


def text(x: float, y: float, value: str, *, size: float = 16, color: str = INK,
         weight: str = "400", anchor: str = "middle") -> str:
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-family="{FONT}" '
        f'font-size="{size:.3f}" font-weight="{weight}" text-anchor="{anchor}" '
        f'dominant-baseline="middle">{html.escape(value)}</text>'
    )


def circle(x: float, y: float, radius: float, *, fill: str,
           stroke: str = "none", stroke_width: float = 0.0) -> str:
    stroke_attr = f' stroke="{stroke}" stroke-width="{stroke_width:.3f}"' if stroke != "none" else ""
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{fill}"{stroke_attr}/>'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the figure is stale")
    args = parser.parse_args()
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    meta = payload["meta"]
    combined = next(item for item in payload["series"] if item["id"] == "all")
    gpt = next((item for item in payload["series"] if item["id"] == "gpt"), None)
    ds = next((item for item in payload["series"] if item["id"] == "ds"), None)
    values = combined["values"]
    if len(values) != len(ANGLES):
        raise SystemExit("expected six combined values")

    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="vl-title vl-desc">',
        '<title id="vl-title">VeriLoop process profile</title>',
        '<desc id="vl-desc">Combined six-dimensional process profile for the post-snapshot VeriLoop row: nine conditions, measured only on the two backbones available for that row (five runs from one, four from the other), shared 0 to 1 scale.</desc>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
        text(24, 46, "VeriLoop process profile", size=32, weight="700", anchor="start"),
        text(WIDTH - 24, 46, "Nine post-snapshot conditions · two backbones", size=22, anchor="end"),
    ]

    for ring in (RADIUS / 2, RADIUS):
        pieces.append(circle(CX, CY, ring, fill="none", stroke=GRID, stroke_width=1.6))
    for angle in ANGLES:
        end_x, end_y = polar(angle, RADIUS)
        pieces.append(f'<line x1="{CX:.2f}" y1="{CY:.2f}" x2="{end_x:.2f}" y2="{end_y:.2f}" stroke="{GRID}" stroke-width="1.3"/>')
    for code, angle in zip(CODES, ANGLES, strict=True):
        label_x, label_y = polar(angle, LABEL_RADIUS)
        pieces.append(text(label_x, label_y, code, size=20))

    vertices = [polar(angle, RADIUS * value) for value, angle in zip(values, ANGLES, strict=True)]
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in vertices)
    pieces.append(f'<polygon points="{points}" fill="{BLUE}" fill-opacity="0.20" stroke="{BLUE_EDGE}" stroke-width="1.8"/>')
    for x, y in vertices:
        pieces.append(circle(x, y, 5.0, fill=BLUE_DOT))

    pieces.extend([
        text(24, 552, "Scale 0–1; rings at 0.5 and 1.0 · shared axes", size=16, color="#61788a", anchor="start"),
        text(24, 578, f"Measured only on the two backbones available for its leaderboard row: {gpt['label']} and {ds['label']}.", size=16, color="#61788a", anchor="start"),
        text(24, 602, f"Judge {meta['judgeVersion']} · descriptive means, not an overall ranking; not comparable to the seven-framework ten-condition historical cohort.", size=16, color="#61788a", anchor="start"),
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
