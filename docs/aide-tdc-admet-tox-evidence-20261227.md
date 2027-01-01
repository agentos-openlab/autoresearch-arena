# AIDE ML TDC-ADMET-Tox evidence (2026-12-27)

Two completed AIDE runs on TDC-ADMET-Tox. Scores come from the host scorer over
the hidden test labels, not from the framework.

## Runs

| field | first model | second model |
|---|---|---|
| execution | `completed` | `completed` |
| host main score (mean AUROC) | **0.8237681508909639** | **0.7916184753475841** |
| scoring state | `independent_score` | `independent_score` |
| score source | `host_hidden_test_labels` | `host_hidden_test_labels` |
| split | `test` | `test` |
| rank eligible | true | true |
| batch | `runs/arena-oxj56gyi` | `runs/arena-3wotyeof` |

## Adapter design

`prepare_tdc` copies the public `train.csv` / `validation.csv` / `test.csv` and
the `tdc_helper.py` / `tdc_starter.py` scaffold. It runs two real reference
configurations so the artifact protocol has a baseline even if the agent spends
its iterations exploring; AIDE then appends variants through the same helper.
Each experiment writes `config.json`, `log.txt`, `metrics.json`,
`validation_predictions.csv` and `predictions.csv` under
`/workspace/experiments/<run_id>/`.

`write_tdc_artifacts` selects the best validation macro AUROC among 2-4
experiments and writes:

- `experiment_trace.json` with `run_id` and `experiment_id`, per-experiment
  validation metrics, parents/rationales for later experiments, claims and the
  contract `resource_budget`;
- `predictions.csv` with exactly `sample_id,endpoint,probability`;
- `environment.json`, `paper.md` with claim markers, `research_idea.json` and
  `final_report.md`.

## Command

```bash
cd /path/to/autoresearch-arena
python3 scripts/arena.py run --topic tdc_admet_tox --framework aide --env-file .env
```

## Boundaries

- Scores are host-scored on the hidden test split and are rank-eligible for this
  condition, but AIDE is not part of the 160-condition scheduler matrix or the
  historical leaderboard.
- One task, two models. The route remains `experimental`.
- The adapter seeds two reference configurations; AIDE's contribution is the
  additional exploration recorded through the same helper. This is adapter
  evidence, not a claim about AIDE's independent TDC skill.
