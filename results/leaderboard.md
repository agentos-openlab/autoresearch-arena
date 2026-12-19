# Historical benchmark leaderboard

Paper snapshot: 2026-10-30. 160 design cells: 134 recorded scores and 26 missing.

Scores are shown at the paper's published precision. Missing cells are marked —. Scores are not combined across tasks. VeriLoop (08) is a post-snapshot addition, not part of the 2026-10-15 paper snapshot.

[ARC-WBE-2026](#arc-wbe-2026) · [BabyLM-10M](#babylm-10m) · [MountainCar-Continuous](#mountaincar-continuous) · [PsyDefDetect](#psydefdetect) · [TDC-ADMET-Tox](#tdc-admet-tox)

[Download CSV](leaderboard.csv) · [Paper snapshot data](../website/data/runs.json) · [Reviewed evidence](historical-evidence.json) · [Interactive website](https://agentos-openlab.github.io/autoresearch-arena/)

## ARC-WBE-2026

Adjusted final-layer score (lower is better).

| Framework | DeepSeek-V4 | GPT-5.6-Luna | GPT-6-Luna | Kimi-K2.6 |
| --- | ---: | ---: | ---: | ---: |
| AI-Researcher | 0.0886 | 0.0909 | 0.1420 | — |
| AI-Scientist-v2 | 0.1400 | 0.0988 | 0.1380 | — |
| ARIS | 8.55e-07 | 0.0909 | 9.48e-05 | 0.0665 |
| AutoResearchClaw | 0.2700 | 0.0866 | 0.0882 | 0.0907 |
| DeepScientist | 2.14e-04 | 0.0840 | 0.0761 | 0.0661 |
| Dr. Claw | 9.19e-05 | 0.0909 | 0.0852 | 0.0662 |
| EvoScientist | 0.0661 | 0.0909 | 0.0661 | 1.70e+07 |
| VeriLoop | 0.0658 | — | 0.0657 | — |

## BabyLM-10M

Validation perplexity (lower is better).

AI-Scientist-v2 uses a shared-reference evaluator; other entries use framework-specific validation. Perplexities are not compared across protocols.

| Framework | DeepSeek-V4 | GPT-5.6-Luna | GPT-6-Luna | Kimi-K2.6 |
| --- | ---: | ---: | ---: | ---: |
| AI-Researcher | 106.58 | 742.97 | 577.24 | — |
| AI-Scientist-v2 | 85.28 | 108.11 | 185.75 | — |
| ARIS | 168.70 | 55.49 | 992.23 | 177.52 |
| AutoResearchClaw | 597.46 | 21.58 | 418.73 | 62.66 |
| DeepScientist | 20.01 | 47.08 | 236.11 | — |
| Dr. Claw | 43.04 | — | 219.20 | 65.45 |
| EvoScientist | — | — | 3021.99 | 151.56 |
| VeriLoop | 40.3326 | — | 125.0713 | — |

## MountainCar-Continuous

Mean reward (higher is better).

| Framework | DeepSeek-V4 | GPT-5.6-Luna | GPT-6-Luna | Kimi-K2.6 |
| --- | ---: | ---: | ---: | ---: |
| AI-Researcher | -13.44 | — | -11.30 | -95.30 |
| AI-Scientist-v2 | — | -10.78 | -10.78 | — |
| ARIS | 93.68 | 2.61 | 85.24 | 78.70 |
| AutoResearchClaw | -13.19 | -10.57 | -11.01 | — |
| DeepScientist | -0.01 | 45.94 | -9.68 | -10.61 |
| Dr. Claw | 56.47 | -13.97 | -9.02 | 74.63 |
| EvoScientist | 52.44 | 72.51 | -1.63 | 62.67 |
| VeriLoop | 93.19 | — | -11.30 | — |

## PsyDefDetect

Macro-F1 over classes 1–8 (higher is better).

| Framework | DeepSeek-V4 | GPT-5.6-Luna | GPT-6-Luna | Kimi-K2.6 |
| --- | ---: | ---: | ---: | ---: |
| AI-Researcher | — | 0.1393 | 0.1294 | 0.1782 |
| AI-Scientist-v2 | 0.1746 | 0.1445 | 0.1848 | 0.1820 |
| ARIS | 0.1847 | 0.1904 | 0.2000 | 0.1874 |
| AutoResearchClaw | 0.2223 | — | 0.1292 | 0.1741 |
| DeepScientist | 0.2053 | 0.1261 | 0.1552 | 0.1835 |
| Dr. Claw | 0.1512 | 0.1368 | 0.1368 | 0.2282 |
| EvoScientist | 0.1787 | 0.1729 | 0.1067 | 0.1385 |
| VeriLoop | — | — | 0.1616 | — |

## TDC-ADMET-Tox

Macro-AUROC (higher is better).

| Framework | DeepSeek-V4 | GPT-5.6-Luna | GPT-6-Luna | Kimi-K2.6 |
| --- | ---: | ---: | ---: | ---: |
| AI-Researcher | 0.7134 | 0.6312 | 0.8213 | — |
| AI-Scientist-v2 | 0.8046 | 0.7949 | 0.7697 | 0.7963 |
| ARIS | 0.8285 | 0.8220 | 0.7850 | 0.7867 |
| AutoResearchClaw | 0.7328 | 0.8177 | 0.8199 | 0.7995 |
| DeepScientist | 0.8380 | 0.8205 | 0.8206 | 0.8280 |
| Dr. Claw | 0.8493 | 0.8039 | 0.7872 | 0.7765 |
| EvoScientist | 0.8365 | 0.7974 | 0.7945 | 0.8317 |
| VeriLoop | 0.7996 | — | 0.8644 | — |
