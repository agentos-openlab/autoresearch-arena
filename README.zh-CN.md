<h1 align="center">AutoResearch Arena</h1>

<p align="center"><b>面向自动科研 Agent 的证据关联基准</b></p>

<p align="center">
  AutoResearch Arena 通过共享任务规范和保留各框架原生流程的适配器，评估端到端的计算科研；同时报告最终产物成绩、记录轨迹和六维过程评分，覆盖七个框架、五项任务和四个模型。
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2612.10395">论文</a> ·
  <a href="https://agentos-openlab.github.io/researchclaweval-arena/zh/">基准网站</a> ·
  <a href="results/leaderboard.zh-CN.md">历史榜单</a> ·
  <a href="docs/participant_quickstart.zh-CN.md">快速开始</a> ·
  <a href="docs/rules.md">比赛规则</a> ·
  <a href="CONTRIBUTING.md">参与贡献</a> ·
  <a href="README.md">English</a>
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2612.10395"><img src="https://img.shields.io/badge/arXiv-2612.10395-b31b1b?style=flat-square" alt="arXiv 2612.10395"></a>
  <a href="#tasks"><img src="https://img.shields.io/badge/tasks-5-blueviolet?style=flat-square" alt="5 项任务"></a>
  <a href="#framework-adapters"><img src="https://img.shields.io/badge/adapters-7-orange?style=flat-square" alt="7 个适配器"></a>
  <a href="#leaderboard"><img src="https://img.shields.io/badge/models-4-teal?style=flat-square" alt="4 个评测模型"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT 许可"></a>
  <a href="THIRD_PARTY_NOTICES.md"><img src="https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey?style=flat-square" alt="文档 CC BY 4.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square" alt="Python 3.10+"></a>
</p>

---

<p align="center">
  <a href="https://arxiv.org/abs/2612.10395">
    <img src="assets/autoresearch-arena-overview.png" alt="AutoResearch Arena 与现有基准的对比：原生科研流程、过程证据、结果与过程测量，以及可靠性审计" width="100%">
  </a>
</p>
<p align="center"><sub>图 1。现有基准把 agent 循环隔离在基准内部；AutoResearch Arena 保留每个框架的原生流程，同时记录可关联的最终产物、轨迹、过程标注和可靠性审计。图来自<a href="https://arxiv.org/abs/2612.10395">论文</a>。</sub></p>

<details>
<summary><b>目录</b> 📖</summary>

- [📰 动态](#news)
- [✨ 特性](#features)
- [🧪 任务](#tasks)
- [📊 榜单](#leaderboard)
- [🧭 框架过程画像](#profiles)
- [🚀 快速开始](#quick-start)
- [🧩 接入自己的框架](#add-your-framework)
- [📁 仓库结构](#repository-layout)
- [🤝 参与贡献](#contributing)
- [📚 引用](#citation)
- [📄 许可](#license)

</details>

<a id="news"></a>
## 📰 动态

- **[2026.11.26]** 为中英文榜单补充每个框架的六项过程评分。
- **[2026.11.23]** 公开发布 Arena：五项任务、七个适配器、35 条路线，以及中英文榜单。
- **[2026.10.30]** 冻结榜单使用的论文快照。
- **[2026.10.22]** 发布 [`v0.2.3`](https://github.com/agentos-openlab/researchclaweval-arena/releases/tag/v0.2.3)，完成最后一轮评审修复。

<a id="features"></a>
## ✨ 特性

- 五项任务，每项都有冻结的契约、经过 SHA-256 校验的数据集、运行预算和官方评分器。
- 七个框架适配器：AI-Researcher、AI-Scientist-v2、ARIS、AutoResearchClaw、DeepScientist、Dr. Claw 和 EvoScientist。每个框架在独立的 Docker 容器中按自己的流程运行。
- 35 条框架–任务路线。`arena.py` 准备数据集，为每项任务启动一个适配器，并为每个批次写出 `summary.json`。
- 历史结果覆盖四个模型：DeepSeek-V4、GPT-5.6-Luna、GPT-6-Luna 和 Kimi-K2.6。
- 评审模型还会给出六项过程评分：计划质量、计划与执行一致性、执行稳健性、观察利用、状态一致性、证据与结论闭合。
- 140 个历史评测单元：5 项任务 × 4 个模型 × 7 个框架，125 项有记录的成绩，按论文公布精度显示。
- 示例适配器展示了每项任务需要的 `adapter.json`、Docker 镜像和启动命令。
- 在本地运行时可使用自己的模型服务。凭据保存在本机 `.env`；试运行不需要 Docker、数据集或 API Key。

<a id="tasks"></a>
## 🧪 任务

| 任务 | 评测内容 | 主要指标 | 方向 | 历史成绩 |
| --- | --- | --- | :---: | --- |
| [ARC-WBE-2026](contracts/arc_wbe_2026_contract.md) | 从 MLP 权重估计各层平均激活值 | 调整后的末层得分 | 越低越好 ↓ | [查看](results/leaderboard.zh-CN.md#arc-wbe-2026) |
| [BabyLM-10M](contracts/babylm_contract.md) | 在 BabyLM 2026 Strict-Small 语料上训练小语言模型 | 词级验证集困惑度 | 越低越好 ↓ | [查看](results/leaderboard.zh-CN.md#babylm-10m) |
| [MountainCar-Continuous](contracts/mountaincar_continuous_contract.md) | 提升连续控制智能体在 MountainCar 上的平均奖励 | 平均奖励 | 越高越好 ↑ | [查看](results/leaderboard.zh-CN.md#mountaincar-continuous) |
| [PsyDefDetect](contracts/psydefdetect_contract.md) | 在支持性对话中识别九类心理防御机制 | Macro-F1 | 越高越好 ↑ | [查看](results/leaderboard.zh-CN.md#psydefdetect) |
| [TDC-ADMET-Tox](contracts/tdc_admet_tox_contract.md) | 根据分子数据预测 AMES、hERG 和 DILI 毒性 | 三个端点 AUROC 的均值 | 越高越好 ↑ | [查看](results/leaderboard.zh-CN.md#tdc-admet-tox) |

第一列的任务链接指向对应任务契约，包含数据边界、数据切分、必需产物和运行预算。

<a id="leaderboard"></a>
## 📊 榜单

榜单展示论文快照中的固定设计：5 项任务、4 个模型、7 个框架，共 140 个单元。125 个单元有记录的成绩，15 个缺失。成绩按论文公布精度显示，不同任务之间不合并。BabyLM 使用不同的验证协议，困惑度不跨框架比较。

| 资源 | 链接 |
| --- | --- |
| 完整榜单 | [中文](results/leaderboard.zh-CN.md) · [English](results/leaderboard.md) |
| 完整 CSV | [leaderboard.csv](results/leaderboard.csv) |
| 论文快照数据 | [website/data/runs.json](website/data/runs.json) |
| 复核证据 | [historical-evidence.json](results/historical-evidence.json) |
| 数据来源与说明 | [results/README.md](results/README.md) |
| 交互式网站 | [agentos-openlab.github.io/researchclaweval-arena](https://agentos-openlab.github.io/researchclaweval-arena/zh/) |

本地运行不会更新公开榜单或论文快照。数据来源和生成方式见 [results/README.md](results/README.md)。

<a id="profiles"></a>
## 🧭 框架过程画像

<p align="center">
  <a href="results/leaderboard.zh-CN.md">
    <img src="assets/framework-radar-cards.svg" alt="七个框架各自的六维雷达图，统一使用 0–1 刻度" width="100%">
  </a>
</p>
<p align="center"><sub>每张卡片展示评审模型给出的六项过程评分，统一使用 0–1 刻度：计划质量、计划与执行一致性、执行稳健性、观察利用、状态一致性、证据与结论闭合。过程画像描述的是科研过程，不构成框架的综合排名。</sub></p>

<a id="framework-adapters"></a>
### 框架适配器

内置适配器：[AI-Researcher](adapters/ai-researcher/) · [AI-Scientist-v2](adapters/ai-scientist-v2/) · [ARIS](adapters/aris/) · [AutoResearchClaw](adapters/autoresearchclaw/) · [DeepScientist](adapters/deepscientist/) · [Dr. Claw](adapters/dr-claw/) · [EvoScientist](adapters/evoscientist/)。所有路线在完成一次全新的端到端运行和产物复核前都标记为 `experimental`。模型和平台要求见[适配器说明](adapters/README.md)。

<a id="quick-start"></a>
## 🚀 快速开始

### 环境要求

- Python **3.10+**
- 实际运行需要 **Docker**（试运行不需要 Docker 或数据集）
- 与所运行适配器兼容的模型 API；凭据只保存在本机 `.env`

### 1. 查看可用路线

```bash
git clone https://github.com/agentos-openlab/researchclaweval-arena.git
cd researchclaweval-arena

python3 scripts/arena.py list
python3 scripts/arena.py run --topic all --framework all --dry-run
```

`list` 会列出可用任务、适配器和路线状态。试运行只打印 35 组框架–任务组合，不启动容器。

### 2. 配置模型服务

```bash
cp .env.example .env
# 在 .env 中填写服务地址、API Key 和模型名
```

只有需要调用模型的适配器才需要这些配置。仓库不指定服务商，也不保存凭据。

### 3. 运行一条路线

```bash
python3 scripts/arena.py run --topic psydefdetect --framework autoresearchclaw
```

运行器会准备所选任务的数据集，并在批次结束后写出 `runs/<batch>/summary.json`。

### 4. 运行更多路线

```bash
# 在同一任务上运行全部七个适配器
python3 scripts/arena.py run --topic psydefdetect --framework all

# 按顺序运行完整的 35 条路线
python3 scripts/arena.py run --topic all --framework all
```

标为 `experimental` 的路线仍待公开端到端验证。各框架的模型与平台要求见[适配器说明](adapters/README.md)；完整流程见[参与者快速开始](docs/participant_quickstart.zh-CN.md)。

<a id="add-your-framework"></a>
## 🧩 接入自己的框架

1. 复制[示例适配器](templates/example-adapter/)。
2. 在 `adapter.json` 中固定上游版本。
3. 为每个支持的任务声明 Docker 镜像和原生启动命令。
4. 在本地验证适配器。

```bash
python3 scripts/arena.py run --topic psydefdetect --adapter ./path/to/adapter
```

清单字段和产物要求见[添加适配器](docs/participant_quickstart.zh-CN.md#添加适配器)。构建前想讨论框架，可以使用 [new-adapter 模板](.github/ISSUE_TEMPLATE/new-adapter.yml) 开 Issue。

<a id="repository-layout"></a>
## 📁 仓库结构

```text
researchclaweval-arena/
├── adapters/        # 七个框架适配器：Dockerfile、adapter.json、launch.py
├── configs/         # 模型服务配置示例
├── contracts/       # 冻结的任务契约：数据边界、指标、预算
├── docs/            # 快速开始、规则、指标体系、FAQ、验证语义
├── judge/           # 六维轨迹与报告评审器
├── results/         # 复核后的榜单、CSV、证据数据
├── schemas/         # 适配器、任务和运行的 JSON Schema
├── scoring/         # 任务评分器和官方指标适配
├── scripts/         # arena.py 运行器与数据集准备脚本
├── splits/          # 规范化的评测切分
├── templates/       # 示例适配器和提交模板
├── tests/           # 单元与端到端测试
└── website/         # 中英双语历史榜单网站（GitHub Pages）
```

<a id="contributing"></a>
## 🤝 参与贡献

适配器、任务、评分器和文档都欢迎提交。

- 复现遇到问题时，开 Issue 并附上命令、批次 summary 和日志。
- 想接入新框架，可以从[示例适配器](templates/example-adapter/)开始，然后提交 PR。
- 有新结果时，请附上运行配置、模型配置和评分证据，便于他人复核。

请阅读[贡献指南](CONTRIBUTING.md)和[结果说明](results/README.md)。安全问题请按[安全策略](SECURITY.md)报告。

<a id="citation"></a>
## 📚 引用

如果 AutoResearch Arena 对你的研究有帮助，请引用论文。

```bibtex
@article{he2026autoresearcharena,
  title   = {AutoResearch Arena: An Evidence-Linked Benchmark for Auto-research Agents},
  author  = {He, Jianbiao and Wang, Dawei and Yang, Ruofeng and Hu, Haoyuan and Wang, Mengru and Bai, Haifeng and Yang, Lei and Yang, Linyi},
  journal = {arXiv preprint arXiv:2612.10395},
  year    = {2026},
  url     = {https://arxiv.org/abs/2612.10395}
}
```

引用信息也可以从 [CITATION.cff](CITATION.cff) 获取。

<a id="license"></a>
## 📄 许可

- 代码：[MIT](LICENSE)
- 文档：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 第三方组件：[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)