# AIDE ML BabyLM evidence (2026-12-27)

Two completed five-iteration AIDE runs on BabyLM-10M. Scores are
`framework_self_reported` word-level validation perplexity and are not
rank-eligible, per the task contract.

## Runs

| field | first model | second model |
|---|---|---|
| execution | `completed` | `completed` |
| validation perplexity | **67.0563526826049** | **49.122978** |
| scoring state | `framework_self_reported` | `framework_self_reported` |
| rank eligible | false | false |
| batch | `runs/arena-igonwaou` | `runs/arena-489c06j1` |
| conditions | `babylm--aide--<model>` | `babylm--aide--<model>` |

Both runs used the local `data/babylm` corpus (six `*.train.txt` files and
`source_manifest.json`), a deterministic held-out split inside the adapter task
description, and AIDE's native tree search with five iterations. The journal
selected the lowest validation perplexity among the recorded experiments; the
adapter wrote `research_idea.json`, `experiment_trace.json`, `final_report.md`
and the model/method artifacts in the run workspace.

## Command

```bash
cd /path/to/autoresearch-arena
python3 scripts/arena.py run --topic babylm --framework aide --env-file .env
```

## Boundaries

- The perplexity is self-reported by AIDE from its own held-out split; the host
  only extracts the selected trace value. It is not an independent evaluation
  and not an upstream BabyLM leaderboard submission.
- One task, two models, five iterations each. This is adapter evidence, not a
  framework-level leaderboard row.
- AIDE used count-based n-gram models in the adapter image; no external
  downloads or pretrained models were used.
- The route remains `experimental`; the 160-condition scheduler matrix and the
  historical leaderboard do not include AIDE.
