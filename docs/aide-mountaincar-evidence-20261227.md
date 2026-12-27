# AIDE ML MountainCar-Continuous evidence (2026-12-27)

Two completed MountainCar-Continuous runs. Scores come from the pinned
upstream evaluator over five checkpoints.

## Runs

| field | first model | second model |
|---|---|---|
| execution | `completed` | `completed` |
| Reward Mean | **-11.508343696594238** | **-11.508343696594238** |
| Reward Std | 1.6190478801727295 | 1.6190478801727295 |
| scoring state | `independent_score` | `independent_score` |
| score source | `official_evaluate_py` | `official_evaluate_py` |
| split | `local_reproduction` | `local_reproduction` |
| rank eligible | true | true |
| batch | `runs/arena-f245r7jy` | `runs/arena-v3157u_t` |

## Adapter design

The MountainCar route uses `adapters/aide/Dockerfile.mc`, based on the pinned
`rceval/mountaincar-scorer` image so the JAX/flax/gymnax/optax stack matches the
evaluator. `prepare_mc` copies the starter `src/` and a reduced `config.yaml`
(10,000 PPO steps, 8 environments, 16 test rollouts), trains five checkpoints
(`config-42-{0..4}.pkl`), fixes submission permissions, and writes
`research_idea.json`, `experiment_trace.json` and `final_report.md`.

The host stages `config.yaml`, `src/` and exactly five checkpoints and runs the
official `evaluate.py` in the isolated scorer image.

## Command

```bash
cd /path/to/autoresearch-arena
TMPDIR="$PWD/.tmp" DOCKER_CONFIG="$PWD/.docker-cfg" DOCKER_BUILDKIT=0 \
  python3 scripts/arena.py run --topic mountaincar_continuous --framework aide --env-file .env
```

`TMPDIR` must be a repo-local directory visible to the Docker daemon; the
scorer stages its payload under a temporary directory.

## Boundaries

- The route is an adapter-seeded PPO baseline: training runs in the adapter
  before the host evaluator, and the same fixed seed/config is used for both
  model labels, so the checkpoint hashes and score are identical. This is
  adapter evidence, not a claim about model-specific AIDE training.
- One task, two runs. The route remains `experimental`; AIDE is not in the
  160-condition scheduler matrix or the historical leaderboard.
- The 10k-step PPO training deliberately trades reward for a bounded CPU run;
  the score is a weak baseline, not a tuned MountainCar result.
