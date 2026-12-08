# ResearchClawEval Arena

ResearchClawEval Arena 是面向科研 Agent 的开源基准。仓库提供五项公开任务和七个框架的启动配置，欢迎复现已有结果，也欢迎接入自己的框架。

[English](README.md) · [历史榜单](results/leaderboard.zh-CN.md) · [快速开始](docs/participant_quickstart.zh-CN.md) · [参与贡献](CONTRIBUTING.md)

[![七个框架的历史过程评分雷达图](assets/leaderboard-snapshot.svg)](results/leaderboard.zh-CN.md)

雷达图展示评审模型给出的六项科研过程评分。各任务的成绩和名次见下表。

## 任务与成绩

| 任务 | 主要指标 | 历史成绩 |
| --- | --- | --- |
| [ARC-WBE-2026](contracts/arc_wbe_2026_contract.md) | 调整后的末层得分 ↓ | [查看成绩](results/leaderboard.zh-CN.md#arc-wbe-2026) |
| [BabyLM-10M](contracts/babylm_contract.md) | 验证集困惑度 ↓ | [查看成绩](results/leaderboard.zh-CN.md#babylm-10m) |
| [MountainCar-Continuous](contracts/mountaincar_continuous_contract.md) | 平均奖励 ↑ | [查看成绩](results/leaderboard.zh-CN.md#mountaincar-continuous) |
| [PsyDefDetect](contracts/psydefdetect_contract.md) | Macro-F1 ↑ | [查看成绩](results/leaderboard.zh-CN.md#psydefdetect) |
| [TDC-ADMET-Tox](contracts/tdc_admet_tox_contract.md) | Macro-AUROC ↑ | [查看成绩](results/leaderboard.zh-CN.md#tdc-admet-tox) |

历史榜单按任务、模型和评测协议分别排名，只有通过复核的成绩有名次。BabyLM 的困惑度由框架报告，单独列出。[下载完整 CSV](results/leaderboard.csv) · [结果复核方法](results/README.md) · [基准网站](https://agentos-openlab.github.io/researchclaweval-arena/zh/)

## 本地运行

在仓库根目录用 Python 3.10 或更新版本查看任务和框架。加上 `--dry-run` 只查看本批次会运行哪些组合，无需 Docker、数据集或 API 配置。

```bash
python3 scripts/arena.py list
python3 scripts/arena.py run --topic all --framework all --dry-run
```

实际运行需要 Docker。若框架需要调用模型，将 [`.env.example`](.env.example) 复制为 `.env`，填入你选择的兼容服务地址、API Key 和模型名。可以先跑一项任务、一个框架。

```bash
python3 scripts/arena.py run --topic psydefdetect --framework autoresearchclaw
```

把 `--framework` 改为 `all`，即可在同一任务上运行全部内置框架。两个参数都设为 `all` 时，按顺序运行 35 组组合。运行器会为所选任务准备数据，并在 `runs/` 下为每个批次生成 `summary.json`。

内置框架包括 AI-Researcher、AI-Scientist-v2、ARIS、AutoResearchClaw、DeepScientist、Dr. Claw 和 EvoScientist。标为 `experimental` 的组合仍待公开端到端验证。模型和平台要求见[适配器说明](adapters/README.md)。

## 接入自己的框架

复制[示例适配器](templates/example-adapter/)，在 `adapter.json` 中固定上游代码版本，为支持的任务填写 Docker 镜像和框架的原生启动命令。

```bash
python3 scripts/arena.py run --topic psydefdetect --adapter ./path/to/adapter
```

清单字段和产物要求见[添加适配器](docs/participant_quickstart.zh-CN.md#添加适配器)。

## 各框架的过程评分

[![七个框架各自的六维雷达图，统一使用 0–1 刻度](assets/framework-radar-cards.svg)](results/leaderboard.zh-CN.md)

## 社区贡献

复现遇到问题或想提议新任务，可以开 Issue。适配器、任务、评分器和文档都欢迎提交 PR。分享运行结果时，请附上运行配置和评分证据，便于他人复核。[贡献指南](CONTRIBUTING.md) · [结果复核要求](results/README.md#review-criteria)

代码采用 MIT 许可，文档采用 CC BY 4.0。见[第三方许可声明](THIRD_PARTY_NOTICES.md)。
