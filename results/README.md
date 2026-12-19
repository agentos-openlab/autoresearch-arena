# Historical benchmark results

The leaderboard shows the paper snapshot's fixed design: 5 tasks × 4 models × 7 frameworks = 140 cells. 125 cells have a recorded score; 15 are missing.

## Browse the results

| Task | Results |
|---|---|
| ARC-WBE-2026 | [Open matrix](leaderboard.md#arc-wbe-2026) |
| BabyLM-10M | [Open matrix](leaderboard.md#babylm-10m) |
| MountainCar-Continuous | [Open matrix](leaderboard.md#mountaincar-continuous) |
| PsyDefDetect | [Open matrix](leaderboard.md#psydefdetect) |
| TDC-ADMET-Tox | [Open matrix](leaderboard.md#tdc-admet-tox) |

Read the matrix in [English](leaderboard.md) or [简体中文](leaderboard.zh-CN.md). The [CSV export](leaderboard.csv) has one row per design cell, including the 15 missing cells.

The matrix includes a post-snapshot VeriLoop row (framework 08); its cells are marked as a post-snapshot addition and are not paper bests. Its process profile aggregates the nine available runs (five and four from the two backbone labels), so it uses nine conditions instead of ten. The matrix is generated from [website/data/leaderboard.json](../website/data/leaderboard.json); the [paper snapshot data](../website/data/runs.json) adds source-role records. The [reviewed evidence](historical-evidence.json) is a stricter audit subset (35 verified and 13 self-reported scores) and is not used for the public matrix.

## What the matrix shows

Scores are the values published in the 2026-10-30 paper snapshot, at the paper's precision. A missing cell is marked — and has no score in the source data. Scores are compared within a task only; different tasks are not combined. BabyLM perplexities use different validation protocols (AI-Scientist-v2 uses the shared-reference evaluator), so they are not compared across frameworks.

## Reproduce the files

```bash
python3 scripts/render_leaderboard.py
python3 scripts/render_leaderboard.py --check
```

The renderer reads `website/data/leaderboard.json`, `frameworks.json`, and `tasks.json`, and writes the tables, CSV, and process-profile charts. Local runs do not update these files.