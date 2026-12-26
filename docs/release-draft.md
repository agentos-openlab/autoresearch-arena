# Release candidate draft — v0.3.0-rc2

Status: **published as a GitHub pre-release** (`v0.3.0-rc2`, 2026-12-24) after
explicit owner approval. The archive is an offline-verified candidate: no
Docker image, dataset, or model API was used to build it, and publication does
not turn the offline checks into end-to-end research runs.

## Why this candidate exists

The legacy `v0.2.3` package predates `scripts/arena.py` and `adapters/`. A reader
who downloads that archive cannot run the five-task runner, the 45-route
catalogue, or the 160-condition matrix described in the current documentation.
This candidate is built from the current `main` commit; the commit and artifact
hashes are recorded in `dist/release-manifest.json`; it is not published.

## Candidate contents

- 9 built-in adapter manifests and their launch code (including VeriLoop and AIDE ML)
- 5 task contracts
- frozen split manifests with SHA-256
- `scripts/arena.py`, `scripts/preflight.py`, `scripts/run_workflow.py`,
  `scripts/run_matrix.py`, `scripts/run_record.py`
- multi-step workflow schema and example configurations (`schemas/workflow.schema.json`, `workflows/`)
- host-side scoring code, including TDC private-label preparation
- judge prompts and the independent `process_review.json` writer
- English and Chinese README/quickstart
- `docs/run-record.md`, `docs/model-compatibility-matrix.md`,
  `docs/historical-evidence-inventory.md`, and the reproduction report

## Build and verification

```bash
python3 scripts/build_release.py --out-dir dist --version 0.3.0-rc2
```

The builder:

1. reads Git-tracked files (never private runs or local data);
2. writes `autoresearch-arena-0.3.0-rc2.zip` and `.tar.gz`;
3. extracts the ZIP without `.git` and runs `arena.py list`, the 45-route
   dry-run, and `validate_schemas.py --all-repo`;
4. writes `dist/SHA256SUMS` and `dist/release-manifest.json` with
   `published: false`.

Check the manifest before sharing. A successful offline extraction is **not** an
end-to-end research run.

## Upgrade notes

- Use the current `main` checkout or this candidate; do not follow the old
  `v0.2.3` commands.
- Run `python3 scripts/arena.py list` and a `--dry-run` first.
- Read `docs/remaining-issues.md` before purchasing API capacity. Historical
  display labels need an explicit service-model mapping.
- Run `scripts/run_matrix.py --preflight` without credentials to see which
  conditions are blocked before spend.
- Keep `.env`, model maps with private endpoints, `data/`, and `runs/` out of
  Git.

## Known limitations

- One bounded real-run route has completed: AutoResearchClaw × PsyDefDetect
  received an independent host score (`0.11975784520844131`, `rank_eligible:
  true`). The matrix still has no completed run for the other routes; planning a
  condition is not evidence that it ran.
- No historical score was recomputed; only table rendering is reproducible.
- The private paper snapshot root is not included.
- ARIS is x86_64-only; AI-Scientist-v2's native model allowlist remains in force.
- BabyLM is framework self-reported and not rank-eligible.
- 15 historical cells remain missing.

## Rollback

Use the previous published tag/commit recorded by the project owner. This
candidate does not rewrite tags or release attachments. Removing `dist/` and
checking out the prior commit restores the source state; historical results are
untouched.

## Publication checklist (owner)

- [x] Re-run the full offline acceptance commands on the candidate commit.
- [x] Confirm `git status` is clean and the allowlist/release gate passes.
- [x] Review the candidate manifest and `docs/remaining-issues.md`.
- [x] Decide whether an authorized real run is required before publication.
- [x] Build the final archive from the candidate commit; record SHA-256.
- [x] Publish only after explicit approval; do not include private runs or keys.