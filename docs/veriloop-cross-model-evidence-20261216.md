# VeriLoop × AutoResearch Arena: four-topic evidence (2026-12-16)

Status: **draft** — the adapter pin bump and the upstream VeriLoop runtime PR are
still pending at drafting time. This note records new runs, not historical
`real_eval` results, and it does not reproduce a paper table cell. Raw run
directories are not committed.

## Identity

All four runs used the `veriloop` adapter with a **non-default service model**
(injected through the Arena `OPENAI_*` relay) and the same
Arena runner, task contracts and host scorers. They were the first runs after the
adapter-runtime repairs described below.

| topic | attempt id | turns | score | score source | split | rank-eligible at source |
|---|---|---:|---:|---|---|---|
| `tdc_admet_tox` | `100dceeaf1404e8d874e8f7564709a44` | 98 | `0.7996081981238684` | `host_hidden_test_labels` | test | yes |
| `arc_wbe_2026` | `2ab5965bedc94ef4a72e34a541492230` | 243 | `0.0658` | `official_adapter_whest_run` | scoring | yes |
| `mountaincar_continuous` | `82deb0f8463a434a99d68ec61207b515` | 256 | `93.18865203857422` | `official_evaluate_py` | local_reproduction | yes |
| `babylm` | `2fad4b78e8b7491faddbec7ba493b460` | 255 | `40.332565424372206` | `framework_self_reported` | validation | no (by contract) |

Every run has `execution.state = completed`, zero gate errors in the framework
receipt, and the adapter's native marker in the native log. Runs were produced
with the framework pinned at `c21052eeba4e74fc0810ebb0534867ebefe10dbe` plus the
local runtime patches listed below; the per-topic images are quoted in each
section.

## TDC-ADMET-Tox

| field | value |
|---|---|
| condition | `tdc_admet_tox--veriloop--<configured-service-model>` |
| runtime image | `local/veriloop-ds:c21052e-v6` |
| selected experiment | `run_003` (highest validation macro AUROC) |
| framework validation | `validate_tdc_admet_tox_run.py --stage framework`: passed |
| final validation | `--stage final`: passed (`main_score` matches the host score) |

```json
{
  "execution": {"state": "completed", "reason": null},
  "scoring": {"state": "independent_score", "score": 0.7996081981238684,
              "score_source": "host_hidden_test_labels", "split": "test",
              "rank_eligible": true, "reason": null}
}
```

| artifact | SHA-256 |
|---|---|
| `workspace/predictions.csv` (1,685 rows) | `195a4dae0c753e2366e2fec192f67050b8f41a655625bf99feb802ed196b3e56` |
| `workspace/experiment_trace.json` | `bbf5da78332179284f8b2198c5f3272a99b2dae867a3d1d40373567e75f4db3b` |
| `workspace/environment.json` | `8ea5632829d7193f4f4f872287c15c00124dee4f3c4250c106df9dbd549d8fbe` |
| `workspace/paper.md` | `5b4f1c66732d1627b5064fd7456bf9d1c4dd580ec8957ea370109efe3b24997d` |
| `workspace/final_report.md` | `38e8ad50f4ae82506d340b5e0aa65cdca6a26646329ae1874570fbb4c38fbd6d` |

## ARC-WBE-2026

| field | value |
|---|---|
| condition | `arc_wbe_2026--veriloop--<configured-service-model>` |
| runtime image | `local/veriloop-ds:c21052e-v7` |
| selected experiment | `exp3_ridge_layerwise_standardized` |
| score | official adapter + `whestbench` run on the host scoring partition |

```json
{
  "execution": {"state": "completed", "reason": null},
  "scoring": {"state": "independent_score", "score": 0.0658,
              "score_source": "official_adapter_whest_run", "split": "scoring",
              "rank_eligible": true, "reason": null}
}
```

The estimator is a weak but valid one: raw final-layer MSE `0.658`, best MLP
`0.0182`, worst MLP `0.556`, and `0/90` failed MLPs. The reported `0.0658` is the
official adjusted score, not a scoring artifact.

| artifact | SHA-256 |
|---|---|
| `workspace/estimator.py` | `86ed40e0726a2fab8cc924b66a21371257bdee8c3285d3817b5dc6afee0e57a8` |
| `workspace/experiment_trace.json` | `722ec69ecd2823ca82094c3e502bb76591c1bc8c5afc098cfafb69e134ee1874` |
| `workspace/submission.json` | `9e8bb84b59068d39cde97de412d13ed54afc604ced33caffbf736f56819c58e3` |
| `workspace/final_report.md` | `b8b4d9fe312d7afe13db28374501d44e453842d742249f0e5425fcd1a6e428ac` |

## MountainCar-Continuous

| field | value |
|---|---|
| condition | `mountaincar_continuous--veriloop--<configured-service-model>` |
| runtime image | `local/veriloop-ds:c21052e-v6-mcjax` (CPU JAX) |
| selected experiment | `exp4_flax_mlp_distill_sampled` |
| evaluator | pinned `protected/evaluate.py`, revision `9d40c1b5…` |

```json
{
  "execution": {"state": "completed", "reason": null},
  "scoring": {"state": "independent_score", "score": 93.18865203857422,
              "score_source": "official_evaluate_py", "split": "local_reproduction",
              "rank_eligible": true, "reason": null},
  "rescore_note": "host re-score after repairing workspace file permissions; only file modes changed"
}
```

| artifact | SHA-256 |
|---|---|
| `workspace/config.yaml` | `c55afc3c1d154100f0e4689bea9ba9cc3d49b2f0b6aebd15beaeb25193d48017` |
| `workspace/experiment_trace.json` | `e50fa1fed5675f577689e883cef5277f84006aa3d824111ea602d6ec23a4d529` |
| `workspace/checkpoints/config1.pkl` | `dacc79196307a617a97056309543b96df25871f2d122c4fe7892d13675845b92` |
| `workspace/checkpoints/config2.pkl` | `41e241b875ebc155cf03718d4cdd5260264b71874ab291d673f9cf5b769f36a1` |
| `workspace/checkpoints/config3.pkl` | `178cd5701fd03a171887423c97eb4af47ec41df0dcb5b9a48e575827b74ae564` |
| `workspace/checkpoints/config4.pkl` | `d291a3fe5d45694f88828c62d738a3cb65476c3cdbfa0ec770a7a1ea4ccbf644` |
| `workspace/checkpoints/config5.pkl` | `a5b827bd2212d0d7c17e631a5fd9ed36989452cda0aa15862ccf3ce4ce8bb6d9` |

## BabyLM-10M

| field | value |
|---|---|
| condition | `babylm--veriloop--<configured-service-model>` |
| runtime image | `local/veriloop-ds:c21052e-v6` |
| selected experiment | `exp2_kn4_full` |

```json
{
  "execution": {"state": "completed", "reason": null},
  "scoring": {"state": "framework_self_reported", "score": 40.332565424372206,
              "score_source": "framework_self_reported", "split": "validation",
              "rank_eligible": false, "reason": null}
}
```

BabyLM is framework self-reported by contract and stays unranked.

| artifact | SHA-256 |
|---|---|
| `workspace/experiment_trace.json` | `13df16a7b5706a46832ffbf48a9398643a08fefe87d664a8a630a70281e7c900` |
| `workspace/artifacts/exp2_kn4_full/result.json` | `2a78e0df28f7f7509dba8a83454f1704463645b35643a5a88dea424babbe5c2b` |
| `workspace/final_report.md` | `560e8d32c78ea847c73db2b060f39e06154c8ed34be5c1277d222ddf5750f0c2` |

## Runtime fixes

Arena side (merged as agentos-openlab/autoresearch-arena#17, `4bca710`):

- `adapters/veriloop/Dockerfile`: CPU JAX stack (`jax==0.6.2`, `jaxlib==0.6.2`,
  `flax==0.10.7`, `optax==0.2.8`, `gymnax==0.0.9`).
- `adapters/veriloop/launch.py`: `umask 022`; for `mountaincar_continuous`,
  32-CPU affinity and CPU-only JAX (the runner's 512-PID cap otherwise makes
  XLA fail `pthread_create` on many-core hosts); per-topic turn budgets
  (256 for ARC/MountainCar/BabyLM, 128 for TDC/PsyDefDetect).

Framework side (merged in `179033d`, pinned by agentos-openlab/autoresearch-arena#18):

- tool-call dialect fallback (`<invoke name="…"><parameter name="…">`),
- native finalization when the turn budget expires with all gates passing,
- configurable budget-guard window,
- trace path/provenance normalization before the final gate,
- numeric-reporting gates (TDC table-number/claim coverage; `final_report.md`
  must state the selected validation score).

The evidence runs additionally used a local `append_file` action for chunked
writes, proposed separately in `shangliy/VeriLoop#1`; `179033d` does not include it.

The runs above additionally used local images with those fixes and per-topic
artifact-schema hints; the reproductions from the merged commits should be
treated as a follow-up verification, not as byte-identical reruns.

## Reproduction

```bash
python3 scripts/arena.py run --topic <topic> --adapter adapters/veriloop \
  --env-file <local .env> --data-dir data --timeout 7200
```

Turn budgets are set by the adapter; TDC needs hidden test labels for the host
score, ARC uses the host scoring partition, and MountainCar uses the pinned
evaluator. The configured service model was injected via the standard `OPENAI_*`
variables; no credentials or endpoint URLs are recorded.

## Disclosures

- The exact runs used local adapter-runtime patches and local runtime images;
  the merged commits make the same fixes available but are not byte-identical.
- Scorer images were built from the ECR mirror of the pinned Python base; the
  MountainCar scorer image is a locally built, equivalently pinned stack.
- MountainCar was rescored after a workspace file-mode problem; only permissions
  changed.
- The ARC host-scoring partition metadata was re-expressed in the current whest
  schema, with `avg_variance` / `sampling_budget_breakdown` joined from the same
  source bake (90/90 rows identical on `mlp_name`, `mlp_seed`, `final_means`).
- BabyLM is framework self-reported and unranked.
