# AIDE ML PsyDefDetect evidence (2026-12-27)

First completed real run for the AIDE ML adapter. This is a new live run under
the current model service, not a historical paper value and not part of the
140-cell paper snapshot or the 160-condition scheduler matrix.

## Run identity

| field | value |
|---|---|
| framework | AIDE ML (`aide`) |
| upstream | WecoAI/aideml `b39bb0e145e7785bcbc29e1b5d123f01d8f04c2c` |
| adapter image | `rceval-arena/aide:757b174d159960df` |
| topic | PsyDefDetect (`psydefdetect`) |
| requested / actual model | configured service model (exact ID in `run_manifest.json`) |
| attempt id | `1d99d311ebd0455b8dea2b8fb4247d62` |
| condition id | recorded in `run_manifest.json` |
| run directory | `runs/arena-jbtsaw1a/psydefdetect--aide/` |
| batch summary | `runs/arena-jbtsaw1a/summary.json` |

Command:

```bash
cd /path/to/autoresearch-arena
python3 scripts/arena.py run --topic psydefdetect --framework aide \
  --env-file .env --timeout 7200
```

## Result

| field | value |
|---|---|
| execution state | `completed` |
| scoring state | `independent_score` |
| host score (macro-F1, labels 1-8) | **0.13521836184032632** |
| score source / split | `host_scorer` / `eval` |
| rank eligible | **true** |
| process review | `not_requested` |

AIDE ran six native iterations: four completed nodes and two buggy nodes. The
adapter then replayed AIDE's own `best_solution.py` to produce the final
submission. The best completed node reported 3-fold CV macro-F1 `0.2371`; the
host score on the held-out eval split is `0.1352`.

## Artifacts

- `workspace/submission.csv` — 461 rows, `id,predicted_label`
- `workspace/experiment_trace.json` — 4 experiments, selected `6371920b60dd47d0a5d2847bcf910ac5`
- `workspace/research_idea.json` — selected plan from the best journal node
- `workspace/final_report.md`
- `workspace/aide_logs/0-aide/journal.json` — native AIDE journal
- `workspace/aide_logs/0-aide/best_solution.py` — replayed solution
- `run_manifest.json` and `logs/e2e.log`

## Boundaries

- One task, one model, one run. This does not establish a framework-level
  leaderboard row; AIDE is not in the 160-condition historical matrix.
- The route remains `experimental`; this run is evidence that the adapter
  completes end to end, not a broad verification across tasks or models.
- AIDE evaluates candidates by running generated Python inside the adapter
  container. The host is still the sole score owner; no labels were mounted into
  the container.
- The adapter pins BLAS to one thread and restricts CPU affinity because
  OpenBLAS otherwise sizes a 64-thread pool from the 384-CPU host and the
  container rejects those threads.
- Submission ids are normalized because pandas drops leading zeros from the
  `0007`-style record ids.

## Reproduction notes

AIDE needs an OpenAI-compatible endpoint that supports Chat Completions function
calling. Use a non-`gpt-*` model name (for example the configured service model) so AIDE
takes its chat-completions path instead of the OpenAI Responses path.

## Second configured model

A second service model completed the same five-iteration PsyDefDetect run:
execution `completed`, host macro-F1 **0.09767316017316018**, `rank_eligible:
true`, batch `runs/arena-uc72zusx/`. The trace selected 4 experiments and the
adapter replayed `best_solution.py` for the final submission. AIDE's Responses
client previously used the hardcoded public OpenAI base URL; `run_aide.py` now
patches it to the injected `OPENAI_BASE_URL` so `gpt-*` model names stay on the
benchmark proxy.
