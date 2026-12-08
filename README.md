# ResearchClawEval Arena

ResearchClawEval Arena is an open-source benchmark for research agents. Run seven frameworks on five public tasks, reproduce published results, or contribute an adapter of your own.

[中文](README.zh-CN.md) · [Historical leaderboard](results/leaderboard.md) · [Quickstart](docs/participant_quickstart.md) · [Contributing](CONTRIBUTING.md)

[![Historical research process scores for seven frameworks](assets/leaderboard-snapshot.svg)](results/leaderboard.md)

The radar chart shows six dimensions of the research process scored by a judge. Task scores and ranks are listed below.

## Tasks and results

| Task | Metric | Results |
| --- | --- | --- |
| [ARC-WBE-2026](contracts/arc_wbe_2026_contract.md) | Adjusted final-layer score ↓ | [Scores](results/leaderboard.md#arc-wbe-2026) |
| [BabyLM-10M](contracts/babylm_contract.md) | Validation perplexity ↓ | [Scores](results/leaderboard.md#babylm-10m) |
| [MountainCar-Continuous](contracts/mountaincar_continuous_contract.md) | Mean reward ↑ | [Scores](results/leaderboard.md#mountaincar-continuous) |
| [PsyDefDetect](contracts/psydefdetect_contract.md) | Macro-F1 ↑ | [Scores](results/leaderboard.md#psydefdetect) |
| [TDC-ADMET-Tox](contracts/tdc_admet_tox_contract.md) | Macro-AUROC ↑ | [Scores](results/leaderboard.md#tdc-admet-tox) |

The historical leaderboard ranks verified scores within each task, model, and evaluation protocol. BabyLM perplexities are reported by the frameworks and shown without ranks. [Download the CSV](results/leaderboard.csv) · [How scores were reviewed](results/README.md) · [Benchmark website](https://agentos-openlab.github.io/researchclaweval-arena/)

## Run locally

From the repository root, check the available routes with Python 3.10 or later. The dry run needs no Docker, datasets, or API credentials.

```bash
python3 scripts/arena.py list
python3 scripts/arena.py run --topic all --framework all --dry-run
```

To start a run, install Docker and copy [`.env.example`](.env.example) to `.env`. If the adapter calls a model, fill in the endpoint, key, and model name for a compatible provider of your choice. Start with one task and one framework.

```bash
python3 scripts/arena.py run --topic psydefdetect --framework autoresearchclaw
```

Use `--framework all` to run all built-in adapters on that task. Set both selectors to `all` to run the full 35-route matrix sequentially. The runner prepares datasets for the selected tasks and writes each batch's `summary.json` under `runs/`.

The included adapters are AI-Researcher, AI-Scientist-v2, ARIS, AutoResearchClaw, DeepScientist, Dr. Claw, and EvoScientist. Routes marked `experimental` are awaiting public end-to-end verification. See the [adapter notes](adapters/README.md) for model and platform requirements.

## Add your framework

Copy the [example adapter](templates/example-adapter/). Pin the upstream revision in `adapter.json` and specify the Docker image and native launch command for each supported task.

```bash
python3 scripts/arena.py run --topic psydefdetect --adapter ./path/to/adapter
```

See [Add an adapter](docs/participant_quickstart.md#add-an-adapter) for the required fields and output checks.

## Framework process profiles

[![Seven individual radar charts on the same 0–1 scale](assets/framework-radar-cards.svg)](results/leaderboard.md)

## Contributing

Open an issue to propose a task or report a problem reproducing a run. Pull requests are welcome for framework adapters, tasks, scorers, and docs. If you have a result to share, include the setup and scoring evidence so others can review it. [Contribution guide](CONTRIBUTING.md) · [Result review](results/README.md#review-criteria)

Code is licensed under MIT and documentation under CC BY 4.0. See the [third-party notices](THIRD_PARTY_NOTICES.md).
