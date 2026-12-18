# Community leaderboard (post-snapshot)

Date: 2026-12-18. Framework: VeriLoop; adapter pinned at `179033dec036`.

These runs were collected after the frozen paper snapshot. They are **not part of the paper matrix** and are compared only within the same task and protocol. Raw run directories stay outside the repository; each row carries its run id and score source.

| Task | Model | Metric | Score | Status |
|---|---|---|---:|---|
| ARC-WBE-2026 | DeepSeek-V4 | Adjusted final-layer score | 0.0658 | verified |
| ARC-WBE-2026 | GPT-6-Luna | Adjusted final-layer score | 0.0657 | verified |
| BabyLM-10M | DeepSeek-V4 | Validation perplexity | 40.3326 | self-reported |
| BabyLM-10M | GPT-6-Luna | Validation perplexity | 125.0713 | self-reported |
| MountainCar-Continuous | DeepSeek-V4 | Mean reward | 93.19 | verified |
| MountainCar-Continuous | GPT-6-Luna | Mean reward | -11.30 | verified |
| PsyDefDetect | GPT-6-Luna | Macro-F1 (labels 1–8) | 0.1616 | verified |
| TDC-ADMET-Tox | DeepSeek-V4 | Mean AUROC (AMES, hERG, DILI) | 0.7996 | verified |
| TDC-ADMET-Tox | GPT-6-Luna | Mean AUROC (AMES, hERG, DILI) | 0.8644 | verified |

BabyLM perplexity is framework self-reported and is not ranked. Shared-reference and framework-specific protocols are not compared across protocols.

Full fields and evidence fingerprints are in [`community-leaderboard.csv`](community-leaderboard.csv).
