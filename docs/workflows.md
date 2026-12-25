# Multi-step workflows

`scripts/run_workflow.py` runs several task/framework or task/custom-adapter
steps from one JSON file. It is a thin orchestrator over `scripts/arena.py`:
each step goes through the same preflight, dataset preparation, container
launch, run manifest and scoring path as a hand-written `arena.py run` command.

Use a workflow when a study combines heterogeneous runs, for example a
framework comparison on two tasks plus a custom adapter. Use
`scripts/run_matrix.py` for the full task × framework × model design matrix.

## Quick start

Preview the steps without Docker, data downloads or API credentials:

```bash
python3 scripts/run_workflow.py workflows/example.json --dry-run
```

Run the same workflow:

```bash
python3 scripts/run_workflow.py workflows/example.json
```

Choose the output directory explicitly:

```bash
python3 scripts/run_workflow.py workflows/example.json --out runs/workflows/demo
```

Real steps need the same prerequisites as `arena.py run`: Docker, the task
dataset, and a configured model endpoint in the environment or `env_file`.

## Configuration

The workflow file is JSON. The schema is
[`schemas/workflow.schema.json`](../schemas/workflow.schema.json).

```json
{
  "schema_version": "arena-workflow/v1",
  "name": "two-topic-check",
  "description": "Run AutoResearchClaw on PsyDefDetect, then ARIS on ARC-WBE-2026.",
  "settings": {
    "timeout": 7200,
    "judge": false
  },
  "steps": [
    {"id": "psydef", "topic": "psydefdetect", "framework": "autoresearchclaw"},
    {"id": "arc", "topic": "arc_wbe_2026", "framework": "aris"}
  ]
}
```

Top-level fields:

| field | required | meaning |
|---|---|---|
| `schema_version` | yes | Must be `arena-workflow/v1`. |
| `name` | yes | Used in the default output directory. Letters, digits, `.`, `_`, `-`; at most 64 characters. |
| `description` | no | Free text recorded in the summary. |
| `settings` | no | Defaults inherited by every step. |
| `steps` | yes | Nonempty list of steps. |

Settings and step fields:

| field | applies to | meaning |
|---|---|---|
| `timeout` | both | Per-run container timeout in seconds (default `7200`). |
| `judge` | both | Run the optional process judge after scoring. |
| `env_file` | both | Plain `KEY=VALUE` file with model credentials. |
| `data_dir` | both | Dataset root (default `data/`). |
| `id` | step | Stable step ID used as the output subdirectory. Defaults to `step-01`, `step-02`, ... |
| `topic` | step | One of the five benchmark task IDs. |
| `framework` | step | Built-in adapter ID from `python3 scripts/arena.py list`. |
| `adapter` | step | Directory containing a custom `adapter.json`. |

Set exactly one of `framework` or `adapter` per step. A step-level setting
overrides the top-level `settings` value.

### Path resolution

`adapter`, `env_file`, and `data_dir` are resolved relative to the workflow
file's directory. This keeps a workflow and its adapter portable as a pair.
`--out` is resolved relative to the current working directory.

When `env_file` is omitted, `arena.py` falls back to the repository `.env` if
it exists. When `data_dir` is omitted, `arena.py` uses `data/`.

## Dry run

`--dry-run` validates the file, resolves every adapter and route, and prints a
JSON plan with the exact `arena.py` command for each step. It does not create
the output directory, contact Docker, download data, or read credentials.

```bash
python3 scripts/run_workflow.py workflows/example.json --dry-run
```

## Execution and output

Steps run serially. A failing step is recorded and the remaining steps still
run. After every step the runner rewrites `workflow_summary.json`, so an
interrupted workflow still has a partial summary.

```text
runs/workflows/<timestamp>-<name>/
├── workflow_summary.json
├── psydef/
│   ├── console.log          # captured stdout/stderr of arena.py
│   └── runs/
│       └── arena-<id>/
│           ├── summary.json # batch result rows
│           └── psydefdetect--autoresearchclaw/
│               ├── run_manifest.json
│               ├── logs/
│               └── workspace/
└── arc/
    └── ...
```

`workflow_summary.json` records:

- the config path, output directory, start and finish times;
- per step: topic, framework, custom-adapter flag, status, reason, exit code,
  batch summary path, console log path, the exact command, and one result row
  per run with `status`, `scoring_state`, `score`, `rank_eligible`, and the run
  directory;
- counts of completed, partial and failed steps.

## Statuses and exit codes

| status | meaning |
|---|---|
| `completed` | Every run in the step returned `completed`. |
| `partial` | Some runs completed and some did not. |
| `failed` | No run completed, or the runner exited without a batch summary. |

| exit code | meaning |
|---|---|
| `0` | Every step completed. |
| `1` | At least one step was partial or failed. |
| `2` | The workflow file is invalid or an adapter cannot be loaded. |
| `130` | Interrupted. |

A `completed` step is not a claim that the research result is correct. Check the
batch summary, `run_manifest.json`, and the task contract before publishing a
score.

## Custom adapters

Point `adapter` at a directory containing `adapter.json`:

```json
{
  "schema_version": "arena-workflow/v1",
  "name": "custom-adapter-check",
  "steps": [
    {"id": "custom-psydef", "topic": "psydefdetect", "adapter": "../templates/example-adapter"}
  ]
}
```

The runnable copy is
[`workflows/custom-adapter.example.json`](../workflows/custom-adapter.example.json),
which points at [`templates/example-adapter/`](../templates/example-adapter/).

The template is a preview: replace its placeholder Docker image and
`native_marker` with values emitted by your framework before a real run. A
custom adapter uses an existing Docker image; the runner does not build a
custom Dockerfile. See [Add an adapter](participant_quickstart.md#add-an-adapter)
for the route fields and mount contract.

## Limits

- Workflows are serial; there is no parallelism, dependency graph, or retry
  policy. Rerun a step by running the workflow again with a fresh `--out`.
- A workflow is not a replacement for the 160-condition matrix; use
  `scripts/run_matrix.py` for the complete design.
- Workflow files describe runs, not scores. Historical scores are never
  imported as inputs.
