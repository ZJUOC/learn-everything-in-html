# Lecture Harbor — 零人类介入讲义“理解性 + 快速学习”题目评测框架

> 基于 Harbor 隔离任务范式 + `opencode-go` 模型 CLI + SymPy 确定性判分器，在无 human-in-the-loop 条件下对任意讲义做可复现、防作弊、防专家盲区的题目级与卡点级评测。

## 1. 目录结构

```
harbor/
├── extract_views.py       # 视图剥离器：生成 lecture_study.md / lecture_skim.md / static_friction.json
├── run_harbor.py          # 4 路并发评测主引擎（隔离空沙箱 + 防工具作弊校验 + SymPy 判分 + reward.json）
└── tasks/
    └── <task_id>/
        ├── task.toml      # 任务元信息、默认模型与及格红线
        └── problems.json  # 5 道未见变式与边界陷阱题（SymPy / 数值 / 布尔 + 关键词真值）
```

## 2. 推荐 `opencode-go` 模型组合与调用方式

直接复用本机 `opencode run -m opencode-go/<model> --format json --archived`（无需重复配置 API Key，`--archived` 不污染日常会话列表）：

| 角色 | 推荐模型（`opencode-go`） | 备选 | 选型原则 |
|---|---|---|---|
| **弱模型新生代理（Student）** | `opencode-go/glm-5.3-flash` | `opencode-go/mimo-v2.6-flash`、`opencode-go/hy4-flash` | 刻意选 Flash 轻量级，测真实 **A/B 教学增益（Lift）**；对基础大章若 Control 饱和（≥0.8），应提高变式题难度（多步综合/非标准边界/课程特有符号）或切换更轻模型 |
| **杠精新手审查代理（Auditor）** | `opencode-go/qwen3.8-flash` | `opencode-go/deepseek-v4.1-flash`、`opencode-go/kimi-k3` | 中文数学表达敏感、速度快，只做 4 项二元客观挑刺（无动机空降 / 未定义符号 / 推导断链 / 伪检验），禁止模糊主观打分 |
| **确定性判卷官（Verifier）** | 纯 Python + SymPy（0 LLM） | — | 杜绝 LLM 判数学题误差，支持 `sympy` 符号等价、`numeric` 容差、`bool`+必含前提词、`choice` |

## 3. 五类未见题目设计规范（`problems.json`）

避免直接照搬讲义原题或教材高频原题（防止模型靠预训练记忆裸考满分），每套任务至少包含 5 类题：
1. **换参数直用迁移**：换分布/区间/系数，测核心步骤是否写清；
2. **构造变形迁移**：表面不合标准型，必须用到讲义强调的“构造/齐次化/配凑”动作；
3. **条件失效陷阱题**：故意破坏独立性/连续性/齐次边界等前提，测易错块与成立条件是否有效；
4. **跨节工具选型与精度对比**：在相近工具间选型并给出定量计算（测对照表是否清晰）；
5. **非标准综合/多步变式**：串联 2 个以上知识点，拉大 Control（无讲义）与 Treatment（看讲义）差距。

## 4. 一键运行与 Reward 权重

```bash
H=~/.claude/skills/learn-everything-in-html/harbor
python3 "$H/run_harbor.py" \
  --task "$H/tasks/prob_ch5_lln_clt" \
  --lecture /path/to/ch5.md \
  --student-model opencode-go/glm-5.3-flash \
  --auditor-model opencode-go/qwen3.8-flash \
  --out /tmp/harbor_eval
```

- `reward_total = 0.40 * R_transfer + 0.20 * R_lift + 0.15 * R_skim + 0.15 * R_friction + 0.10 * R_static`
- 通过红线：`PASS = (not cheat_detected) and R_transfer >= 0.80 and reward_total >= 0.80`
- 任何 `test2_friction.blocking_issues` 均附带精确行号 `L0xxx` 与修改建议，可直接喂回写手代理形成全自动返修闭环。
