<h1 align="center">AutoResearch Arena</h1>

<p align="center"><b>An Evidence-Linked Benchmark for Auto-research Agents</b></p>

<p align="center">
  AutoResearch Arena benchmarks end-to-end computational research with shared task specifications and adapters that preserve each framework's native workflow. It reports final-artifact scores, logged trajectories, and six-dimensional process assessments across seven frameworks, five tasks, and four models.
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2612.10395">Paper</a> ·
  <a href="https://agentos-openlab.github.io/researchclaweval-arena/">Website</a> ·
  <a href="results/leaderboard.md">Leaderboard</a> ·
  <a href="docs/participant_quickstart.md">Quick start</a> ·
  <a href="docs/rules.md">Rules</a> ·
  <a href="CONTRIBUTING.md">Contributing</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2612.10395"><img src="https://img.shields.io/badge/arXiv-2612.10395-b31b1b?style=flat-square" alt="arXiv 2612.10395"></a>
  <a href="#tasks"><img src="https://img.shields.io/badge/tasks-5-blueviolet?style=flat-square" alt="5 tasks"></a>
  <a href="#framework-adapters"><img src="https://img.shields.io/badge/adapters-7-orange?style=flat-square" alt="7 adapters"></a>
  <a href="#leaderboard"><img src="https://img.shields.io/badge/models-4-teal?style=flat-square" alt="4 evaluated models"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT license"></a>
  <a href="THIRD_PARTY_NOTICES.md"><img src="https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey?style=flat-square" alt="Docs CC BY 4.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square" alt="Python 3.10+"></a>
</p>

---

<p align="center">
  <a href="https://arxiv.org/abs/2612.10395">
    <img src="assets/autoresearch-arena-overview.png" alt="AutoResearch Arena compared with existing benchmarks: native research workflow, captured process evidence, outcome and process measurements, and reliability audits" width="100%">
  </a>
</p>
<p align="center"><sub>Figure 1. Existing benchmarks isolate the agent loop; AutoResearch Arena preserves each framework's native workflow while recording evidence-linked outcomes, trajectories, process annotations, and reliability audits. From the <a href="https://arxiv.org/abs/2612.10395">paper</a>.</sub></p>

<details>
<summary><b>Table of contents</b> 📖</summary>

- [📰 News](#news)
- [✨ Features](#features)
- [🧪 Tasks](#tasks)
- [📊 Leaderboard](#leaderboard)
- [🧭 Framework process profiles](#profiles)
- [🚀 Quick start](#quick-start)
- [🧩 Add your framework](#add-your-framework)
- [📁 Repository layout](#repository-layout)
- [🤝 Contributing](#contributing)
- [📚 Citation](#citation)
- [📄 License](#license)

</details>

<a id="news"></a>
## 📰 News

- **[2026.11.26]** Added six process scores for every framework to both leaderboards.
- **[2026.11.23]** Released the public Arena: five tasks, seven adapters, 35 routes, and leaderboard tables in English and Chinese.
- **[2026.10.30]** Froze the paper snapshot used by the leaderboard.
- **[2026.10.22]** Tagged [`v0.2.3`](https://github.com/agentos-openlab/researchclaweval-arena/releases/tag/v0.2.3) with the final review fixes.

<a id="features"></a>
## ✨ Features

- Five tasks, each with a frozen contract, SHA-256-verified datasets, an execution budget, and an official scorer.
- Seven framework adapters: AI-Researcher, AI-Scientist-v2, ARIS, AutoResearchClaw, DeepScientist, Dr. Claw, and EvoScientist. Each runs through its own workflow in an isolated Docker container.
- 35 framework–task routes. `arena.py` prepares the datasets, launches one adapter per task, and writes a `summary.json` for each batch.
- Four models in the historical results: DeepSeek-V4, GPT-5.6-Luna, GPT-6-Luna, and Kimi-K2.6.
- Six process scores from a judge, alongside the task metrics: plan quality, plan–execution alignment, execution robustness, observation use, state consistency, and evidence–conclusion closure.
- A 140-cell historical matrix: five tasks × four models × seven frameworks, with 125 recorded scores at the paper's published precision.
- An example adapter for new frameworks, showing the `adapter.json`, Docker image, and launch command each task needs.
- Local runs with your own model provider. Credentials stay in your `.env`; a dry run needs no Docker, datasets, or API key.

<a id="tasks"></a>
## 🧪 Tasks

| Task | What it measures | Metric | Direction | Results |
| --- | --- | --- | :---: | --- |
| [ARC-WBE-2026](contracts/arc_wbe_2026_contract.md) | Estimate per-layer mean activations of MLPs from their weights | Adjusted final-layer score | Lower ↓ | [View](results/leaderboard.md#arc-wbe-2026) |
| [BabyLM-10M](contracts/babylm_contract.md) | Train a small language model on the BabyLM 2026 Strict-Small corpus | Word-level validation perplexity | Lower ↓ | [View](results/leaderboard.md#babylm-10m) |
| [MountainCar-Continuous](contracts/mountaincar_continuous_contract.md) | Improve a continuous-control agent on MountainCar | Mean reward | Higher ↑ | [View](results/leaderboard.md#mountaincar-continuous) |
| [PsyDefDetect](contracts/psydefdetect_contract.md) | Detect nine levels of psychological defense mechanisms in supportive conversations | Macro-F1 | Higher ↑ | [View](results/leaderboard.md#psydefdetect) |
| [TDC-ADMET-Tox](contracts/tdc_admet_tox_contract.md) | Predict AMES, hERG, and DILI toxicity from molecular data | Mean of three endpoint AUROCs | Higher ↑ | [View](results/leaderboard.md#tdc-admet-tox) |

Each link in the first column opens the task contract with its data boundary, splits, required outputs, and execution budget.

<a id="leaderboard"></a>
## 📊 Leaderboard

The leaderboard shows the paper snapshot's fixed design: five tasks, four models, and seven frameworks, for 140 cells. 125 cells have a recorded score and 15 are missing. Scores are shown at the paper's published precision and are not combined across tasks. BabyLM perplexities use different validation protocols and are not compared across frameworks.

| Resource | Link |
| --- | --- |
| Full tables | [English](results/leaderboard.md) · [中文](results/leaderboard.zh-CN.md) |
| Complete CSV | [leaderboard.csv](results/leaderboard.csv) |
| Paper snapshot data | [website/data/runs.json](website/data/runs.json) |
| Reviewed evidence | [historical-evidence.json](results/historical-evidence.json) |
| Data sources and method | [results/README.md](results/README.md) |
| Interactive website | [agentos-openlab.github.io/researchclaweval-arena](https://agentos-openlab.github.io/researchclaweval-arena/) |

Local runs do not update the published tables or the paper snapshot. The data sources and renderer are documented in [results/README.md](results/README.md).

<a id="profiles"></a>
## 🧭 Framework process profiles

<p align="center">
  <a href="results/leaderboard.md">
    <img src="assets/framework-radar-cards.svg" alt="One six-dimensional radar chart per framework on a shared 0–1 scale" width="100%">
  </a>
</p>
<p align="center"><sub>Each card shows six process scores from the judge on the same 0–1 scale: plan quality, plan–execution alignment, execution robustness, observation use, state consistency, and evidence–conclusion closure. The profiles describe the research process and do not rank the frameworks overall.</sub></p>

<a id="framework-adapters"></a>
### Framework adapters

Included adapters: [AI-Researcher](adapters/ai-researcher/) · [AI-Scientist-v2](adapters/ai-scientist-v2/) · [ARIS](adapters/aris/) · [AutoResearchClaw](adapters/autoresearchclaw/) · [DeepScientist](adapters/deepscientist/) · [Dr. Claw](adapters/dr-claw/) · [EvoScientist](adapters/evoscientist/). Every route is `experimental` until it completes a fresh end-to-end run and artifact review. See the [adapter notes](adapters/README.md) for model and platform requirements.

<a id="quick-start"></a>
## 🚀 Quick start

### Requirements

- Python **3.10+**
- **Docker** for real runs (dry runs need neither Docker nor datasets)
- A model API compatible with the adapters you run; credentials stay in your local `.env`

### 1. Check the available routes

```bash
git clone https://github.com/agentos-openlab/researchclaweval-arena.git
cd researchclaweval-arena

python3 scripts/arena.py list
python3 scripts/arena.py run --topic all --framework all --dry-run
```

`list` shows the available tasks, adapters, and route statuses. The dry run prints the 35 framework–task pairs without starting a container.

### 2. Configure a model provider

```bash
cp .env.example .env
# edit .env with your endpoint, API key, and model name
```

Only adapters that call a model need these values. The repository does not choose a provider and never stores credentials.

### 3. Run one route

```bash
python3 scripts/arena.py run --topic psydefdetect --framework autoresearchclaw
```

The runner prepares the datasets for the selected task and writes `runs/<batch>/summary.json` when the batch finishes.

### 4. Run more routes

```bash
# all seven adapters on one task
python3 scripts/arena.py run --topic psydefdetect --framework all

# all 35 framework–task routes, in sequence
python3 scripts/arena.py run --topic all --framework all
```

Routes marked `experimental` await public end-to-end verification. Framework-specific requirements are listed in the [adapter notes](adapters/README.md); the full walkthrough is in the [participant quickstart](docs/participant_quickstart.md).

<a id="add-your-framework"></a>
## 🧩 Add your framework

1. Copy the [example adapter](templates/example-adapter/).
2. Pin the upstream revision in `adapter.json`.
3. Declare the Docker image and native launch command for each supported task.
4. Validate the adapter locally.

```bash
python3 scripts/arena.py run --topic psydefdetect --adapter ./path/to/adapter
```

Required fields and output checks are documented in [Add an adapter](docs/participant_quickstart.md#add-an-adapter). To discuss a framework before building, open an issue with the [new-adapter template](.github/ISSUE_TEMPLATE/new-adapter.yml).

<a id="repository-layout"></a>
## 📁 Repository layout

```text
researchclaweval-arena/
├── adapters/        # seven framework adapters: Dockerfile, adapter.json, launch.py
├── configs/         # example provider configuration
├── contracts/       # frozen task contracts: data boundary, metric, budget
├── docs/            # quickstart, rules, metric system, FAQ, validation semantics
├── judge/           # six-dimension trajectory and report judge
├── results/         # reviewed leaderboard, CSV, evidence data
├── schemas/         # JSON schemas for adapters, topics, and runs
├── scoring/         # task scorers and official metric glue
├── scripts/         # arena.py runner and dataset setup
├── splits/          # canonical evaluation splits
├── templates/       # example adapter and submission templates
├── tests/           # unit and end-to-end checks
└── website/         # bilingual historical-results site (GitHub Pages)
```

<a id="contributing"></a>
## 🤝 Contributing

Adapters, tasks, scorers, and documentation are all welcome.

- If a run does not reproduce, open an issue with the command, batch summary, and logs.
- To add a framework, start from the [example adapter](templates/example-adapter/) and open a pull request.
- If you have a new result, include the setup, model configuration, and scoring evidence so reviewers can check it.

Read the [contribution guide](CONTRIBUTING.md) and the [results documentation](results/README.md). Security reports should follow the [security policy](SECURITY.md).

<a id="citation"></a>
## 📚 Citation

If you use AutoResearch Arena in your research, please cite the paper.

```bibtex
@article{he2026autoresearcharena,
  title   = {AutoResearch Arena: An Evidence-Linked Benchmark for Auto-research Agents},
  author  = {He, Jianbiao and Wang, Dawei and Yang, Ruofeng and Hu, Haoyuan and Wang, Mengru and Bai, Haifeng and Yang, Lei and Yang, Linyi},
  journal = {arXiv preprint arXiv:2612.10395},
  year    = {2026},
  url     = {https://arxiv.org/abs/2612.10395}
}
```

Citation metadata is also available in [CITATION.cff](CITATION.cff).

<a id="license"></a>
## 📄 License

- Code: [MIT](LICENSE)
- Documentation: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Third-party components: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)