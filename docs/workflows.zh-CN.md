# 多步骤工作流

`scripts/run_workflow.py` 用一个 JSON 文件按顺序运行多个任务/框架或任务/自定义适配器步骤。它是 `scripts/arena.py` 之上的一层编排：每一步都走与手写 `arena.py run` 相同的预检、数据准备、容器启动、运行清单和评分流程。

当一个研究需要组合异构运行时（例如两个任务上的框架对比，外加一个自定义适配器），使用工作流；完整的设计矩阵仍用 `scripts/run_matrix.py`。

## 快速开始

不启动 Docker、不下载数据、不读凭证，先预览步骤：

```bash
python3 scripts/run_workflow.py workflows/example.json --dry-run
```

执行同一工作流：

```bash
python3 scripts/run_workflow.py workflows/example.json
```

显式指定输出目录：

```bash
python3 scripts/run_workflow.py workflows/example.json --out runs/workflows/demo
```

真实运行与 `arena.py run` 的前提相同：Docker、任务数据集，以及环境变量或 `env_file` 中配置好的模型端点。

## 配置

工作流文件是 JSON，schema 见 [`schemas/workflow.schema.json`](../schemas/workflow.schema.json)。

```json
{
  "schema_version": "arena-workflow/v1",
  "name": "two-topic-check",
  "description": "先在 PsyDefDetect 上运行 AutoResearchClaw，再在 ARC-WBE-2026 上运行 ARIS。",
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

顶层字段：

| 字段 | 必填 | 含义 |
|---|---|---|
| `schema_version` | 是 | 必须为 `arena-workflow/v1`。 |
| `name` | 是 | 用于默认输出目录。字母、数字、`.`、`_`、`-`，最多 64 字符。 |
| `description` | 否 | 写入汇总的自由文本。 |
| `settings` | 否 | 所有步骤继承的默认设置。 |
| `steps` | 是 | 非空步骤列表。 |

设置与步骤字段：

| 字段 | 作用范围 | 含义 |
|---|---|---|
| `timeout` | 两者 | 单次运行的容器超时秒数（默认 `7200`）。 |
| `judge` | 两者 | 评分后运行可选的过程评审。 |
| `env_file` | 两者 | 保存模型凭证的纯 `KEY=VALUE` 文件。 |
| `data_dir` | 两者 | 数据集根目录（默认 `data/`）。 |
| `id` | 步骤 | 稳定步骤 ID，用作输出子目录，默认 `step-01`、`step-02`…… |
| `topic` | 步骤 | 五个基准任务 ID 之一。 |
| `framework` | 步骤 | `python3 scripts/arena.py list` 中的内置适配器 ID。 |
| `adapter` | 步骤 | 包含自定义 `adapter.json` 的目录。 |

每一步必须且只能设置 `framework` 或 `adapter` 之一。步骤级设置覆盖顶层 `settings`。

### 路径解析

`adapter`、`env_file`、`data_dir` 相对于工作流文件所在目录解析，便于工作流和适配器一起移动。`--out` 相对于当前工作目录解析。

省略 `env_file` 时，`arena.py` 会使用仓库根目录下存在的 `.env`；省略 `data_dir` 时使用 `data/`。

## Dry run

`--dry-run` 会校验文件、解析每个适配器与路由，并以 JSON 打印每一步将执行的 `arena.py` 命令。它不会创建输出目录、不访问 Docker、不下载数据、不读取凭证。

```bash
python3 scripts/run_workflow.py workflows/example.json --dry-run
```

## 执行与输出

步骤串行执行。某一步失败会被记录，后续步骤仍会继续。每一步结束后都会重写 `workflow_summary.json`，因此中断时仍保留部分汇总。

```text
runs/workflows/<timestamp>-<name>/
├── workflow_summary.json
├── psydef/
│   ├── console.log          # 捕获的 arena.py stdout/stderr
│   └── runs/
│       └── arena-<id>/
│           ├── summary.json # 批次结果行
│           └── psydefdetect--autoresearchclaw/
│               ├── run_manifest.json
│               ├── logs/
│               └── workspace/
└── arc/
    └── ...
```

`workflow_summary.json` 记录：

- 配置路径、输出目录、开始与结束时间；
- 每一步的 topic、framework、是否自定义适配器、状态、原因、退出码、批次 summary 路径、console 日志路径、完整命令，以及每个 run 的 `status`、`scoring_state`、`score`、`rank_eligible` 和运行目录；
- completed / partial / failed 的计数。

## 状态与退出码

| 状态 | 含义 |
|---|---|
| `completed` | 该步骤的所有 run 都返回 `completed`。 |
| `partial` | 部分 run 完成、部分未完成。 |
| `failed` | 没有 run 完成，或运行器退出时没有批次 summary。 |

| 退出码 | 含义 |
|---|---|
| `0` | 所有步骤均完成。 |
| `1` | 至少一个步骤为 partial 或 failed。 |
| `2` | 工作流文件非法或适配器无法加载。 |
| `130` | 被中断。 |

`completed` 只表示流程完成，不代表科研结论正确。发布分数前仍应检查批次 summary、`run_manifest.json` 和任务契约。

## 自定义适配器

把 `adapter` 指向包含 `adapter.json` 的目录：

```json
{
  "schema_version": "arena-workflow/v1",
  "name": "custom-adapter-check",
  "steps": [
    {"id": "custom-psydef", "topic": "psydefdetect", "adapter": "../templates/example-adapter"}
  ]
}
```

可直接运行的副本见 [`workflows/custom-adapter.example.json`](../workflows/custom-adapter.example.json)，它指向 [`templates/example-adapter/`](../templates/example-adapter/)。

模板只用于预览：真实运行前，把占位 Docker 镜像和 `native_marker` 替换为框架实际输出的值。自定义适配器使用已有 Docker 镜像，运行器不会构建自定义 Dockerfile。路由字段与挂载契约见[接入适配器](participant_quickstart.zh-CN.md#添加适配器)。

## 限制

- 工作流是串行的：没有并行、依赖图或重试策略。重跑某一步时换一个新的 `--out` 再运行。
- 工作流不是 160 条件矩阵的替代品；完整设计请用 `scripts/run_matrix.py`。
- 工作流文件只描述运行，不导入历史分数。
