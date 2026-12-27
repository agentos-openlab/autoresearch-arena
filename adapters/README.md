# Built-in adapter notes

The nine built-in adapters provide launch commands for 45 declared framework/topic routes. Every route remains `experimental` until it completes a fresh end-to-end run and artifact review. Check the route catalogue before starting a batch:

```bash
python3 scripts/arena.py list
```

Adapter manifests pin upstream revisions and declare the available topics. Two routes have additional requirements:

- **AIDE ML** declares all five routes, with PsyDefDetect, BabyLM, TDC-ADMET-Tox, ARC-WBE-2026 and MountainCar each backed by a task scaffold. It runs its native tree search in-process and is host-scored like the other adapters. Completed real runs cover all five tasks: PsyDefDetect macro-F1 0.1352, BabyLM perplexity 67.06 / 49.12 (self-reported), TDC mean AUROC 0.8238 / 0.7916, ARC official whest 0.0714, and MountainCar Reward Mean -11.508 (all other scores `rank_eligible: true`). See `docs/aide-psydefdetect-evidence-20261227.md` and `docs/aide-babylm-evidence-20261227.md`.
- **AI-Scientist-v2** currently accepts `gpt-4o-2024-05-13`, `gpt-4o-2024-08-06`, or `gpt-4o-mini-2024-07-18`. Its native ideation and feedback paths share this allowlist. The configured API service must provide the selected model.
- **ARIS** uses the upstream Linux x86_64 release binary. Its image cannot be built for other CPU architectures.
- **AutoResearchClaw** applies a small startup patch to the pinned upstream `topic_init` stage. If the model returns empty content, it retries once with a larger token budget and then fails with a concrete error instead of writing a zero-byte `goal.md`. The patch does not invent goal text or change the model; see `autoresearchclaw/topic_init_patch.py`. A Bianxie service-model run passed Stage 01–03 with a 13,296-byte `goal.md`; see `docs/real-start-20261214.md`.
- **AutoResearchClaw PsyDefDetect handoff (ported):** the adapter now copies the pinned framework into the workspace, applies the prior framework/topic/literature/Stage 8 patches, uses the prior topic config and execution contract, runs the pipeline under an explicit artifact root, promotes `deliverables/` to root, rewrites the finalization validator to a train-internal holdout with host-owned scoring, and validates the framework-authored idea lock. The offline handoff/launch/Stage 8/host-scoring tests are in `tests/test_autoresearchclaw_{handoff,legacy,launch,host_scoring}.py`; a complete run finished 23/23 stages and received an independent host score (`rank_eligible: true`), see `docs/autoresearchclaw-psydefdetect-evidence-20261214.md`. Other topics still use the generic path and are not yet ported.

For every route, select an API provider that supports the framework's model and API requirements. Configure the endpoint, key, and model in a local `.env` file; the repository does not choose a provider.
