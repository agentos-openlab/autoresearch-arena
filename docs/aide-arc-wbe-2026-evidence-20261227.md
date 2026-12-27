# AIDE ML ARC-WBE-2026 evidence (2026-12-27)

Two completed AIDE runs on ARC-WBE-2026. Scores come from the official
`whest` adapter over the hidden scoring partition.

## Runs

| field | first model | second model |
|---|---|---|
| execution | `completed` | `completed` |
| adjusted final-layer score (lower is better) | **0.0714** | **0.0714** |
| scoring state | `independent_score` | `independent_score` |
| score source | `official_adapter_whest_run` | `official_adapter_whest_run` |
| split | `scoring` | `scoring` |
| rank eligible | true | true |
| batch | `runs/arena-9hxbmwbg` | `runs/arena-3pmj1rrk` |

## Adapter design

`prepare_arc` converts the visible-validation parquet to
`visible.npz` (weights, all-layer means, final means), copies
`arc_helper.py` / `arc_starter.py`, and seeds two real reference estimators.
Each estimator writes `experiments/<run_id>/estimator.py`, `config.json`,
`metrics.json` and `log.txt`; `experiment_trace.json` carries
`framework_visible_validation` metrics.

The whest grader sandbox exposes only the standard library, `whestbench` and
`flopscope.numpy`; estimators importing numpy/scipy are filtered out before
selection. The best sandbox-safe estimator is promoted to
`/workspace/estimator.py`, with `submission.json` naming it, and the host
official scorer evaluates it.

## Command

```bash
cd /path/to/autoresearch-arena
python3 scripts/arena.py run --topic arc_wbe_2026 --framework aide --env-file .env
```

## Boundaries

- Scores are official-adapter scores on the hidden scoring partition and are
  rank-eligible for this condition, but AIDE is not in the 160-condition
  scheduler matrix or the historical leaderboard.
- One task, two models. The route remains `experimental`.
- The adapter seeds two reference estimators; AIDE's additional candidates are
  kept only when they are sandbox-safe. This is adapter evidence, not a claim
  about AIDE's independent ARC skill.
