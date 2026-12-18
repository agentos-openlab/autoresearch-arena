# 社区排行榜（快照后）

日期：2026-12-18。框架：VeriLoop；适配器 pin：`179033dec036`。

这些运行在冻结的论文快照之后收集，**不属于论文矩阵**，只在同一任务与协议内比较。原始运行目录不入库，每行给出 run id 与评分来源。

| 任务 | 模型 | 指标 | 得分 | 状态 |
|---|---|---|---:|---|
| ARC-WBE-2026 | DeepSeek-V4 | 调整后的末层得分 | 0.0658 | 已核验 |
| ARC-WBE-2026 | GPT-6-Luna | 调整后的末层得分 | 0.0657 | 已核验 |
| BabyLM-10M | DeepSeek-V4 | 验证集困惑度 | 40.3326 | 框架自报 |
| BabyLM-10M | GPT-6-Luna | 验证集困惑度 | 125.0713 | 框架自报 |
| MountainCar-Continuous | DeepSeek-V4 | 平均奖励 | 93.19 | 已核验 |
| MountainCar-Continuous | GPT-6-Luna | 平均奖励 | -11.30 | 已核验 |
| PsyDefDetect | GPT-6-Luna | 类别 1–8 的 Macro-F1 | 0.1616 | 已核验 |
| TDC-ADMET-Tox | DeepSeek-V4 | 三端点平均 AUROC | 0.7996 | 已核验 |
| TDC-ADMET-Tox | GPT-6-Luna | 三端点平均 AUROC | 0.8644 | 已核验 |

BabyLM 困惑度为框架自报，不参与排名。共享参考协议与框架自有协议不跨协议比较。

完整字段与证据指纹见 [`community-leaderboard.csv`](community-leaderboard.csv)。
