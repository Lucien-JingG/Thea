Doc-ID: FEAS-2026-08-22-001
Doc-Type: feasibility
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问当前仓库能否真正复现并验证 Thea 功能
Activated-Skills: feasibility-analysis

## Summary

- 可以完整复现和验证公开仓库中的 Harness 控制逻辑与 Simulation Adapter 契约。
- 当前环境已验证 `harness/tests` 137 项和 `simulation/tests` 8 项全部通过。
- 可以进一步接入真实模型验证模型、上下文和 Tool Call 链路，但需要 API Key 或本地模型。
- 仅凭当前仓库不能直接运行真实 RoboTwin/LIBERO 任务：缺少上游环境、任务资产、primitive policy 和可导入的 Harness Factory。
- 仅凭当前仓库不能严格复现论文或视频中的成功率与具身能力，除非补齐作者实验所用策略、权重、配置、资产版本和评测协议。

## Assumptions

- “复现 Thea 功能”首先指验证公开代码实现的 Agentic Loop、Context、Tool、Memory、Safety、Scene Graph、Evaluation 和 Simulation 接口。
- 时间估算按一名熟悉 Python 和机器人仿真的开发者计算。
- 未知用户是否已有 RoboTwin/LIBERO 环境、GPU、策略权重和模型 API 凭据。

## Inputs and Assumptions

当前仓库提供 `thea-harness`、`thea-simulation`、`thea-lark` 和机器人移植模板。README 明确要求部署方提供模型凭据、仿真器或机器人 SDK、primitive policy、感知、Scene Graph 后端和执行后证据。仓库中的 simulation 测试使用协议替身，不导入真实 benchmark，也不验证特定上游版本兼容性。

## Options

### Option A：公开代码功能回归验证

- Approach：运行 Harness、Simulation 和可选 Lark 测试，查看事件流并为核心模块建立测试覆盖矩阵。
- Pros：当前即可执行；确定性强；无需 GPU、模型 API 和仿真器。
- Cons：不能证明真实环境中的感知、策略和物理执行能力。
- Dependencies：Python 3.10+、仓库本地包、pytest。
- Effort and Cost：已完成核心部分；完整整理约 0.5 天；无外部服务费用。
- Risks：容易把接口验证误解为真实具身能力验证。

### Option B：真实 LLM + 可控模拟 Tool 闭环

- Approach：使用真实模型 Provider，保留 Fake/轻量环境，提供可观测的 Tool、Evaluation 和事件日志，验证模型真的依据 Context 做 Tool Call 和停止决策。
- Pros：能验证 Provider Adapter、System Prompt、Context、Tool Schema 和真实模型决策链；排除脚本模型的局限。
- Cons：仍不验证 RoboTwin 物理过程和真实动作策略；结果受模型随机性影响。
- Dependencies：模型 API Key 或可用 Ollama、本地配置、一个小型验证脚本或 Factory。
- Effort and Cost：约 0.5-1 天；API 成本通常较低，取决于模型和运行次数。
- Risks：模型输出不稳定；需要固定输入、种子或可接受区间，不能只看单次成功。

### Option C：真实 RoboTwin/LIBERO 端到端验证

- Approach：安装并固定上游 benchmark 版本，准备任务配置和资产，实现 primitive policy 与 Harness Factory，运行真实 Observation、动作、Evaluator 和 Agentic Loop。
- Pros：能验证 Thea 与真实仿真器的集成及实际任务闭环。
- Cons：当前仓库不包含关键策略、权重、任务部署模块或现成 Factory；无法一条命令启动。
- Dependencies：RoboTwin 或 LIBERO、物理引擎、任务资产、兼容 Python 环境、图像依赖、策略实现/权重、模型、GPU（取决于策略）、版本锁定。
- Effort and Cost：若已有可运行策略约 2-5 天；从零实现或训练策略通常至少 1-3 周，训练成本另计。
- Risks：上游版本、CUDA/驱动、资产路径和动作空间不兼容；任务成功可能由策略而非 Harness 决定。

## Comparison

| 方案 | 验证对象 | 当前可行性 | 外部依赖 | 能否证明真实具身能力 |
|---|---|---:|---|---:|
| A | Thea 代码与接口契约 | 高，已通过核心测试 | 低 | 否 |
| B | 真实模型决策 + Thea 闭环 | 高 | 模型服务/本地模型 | 否 |
| C | 真实 benchmark 端到端 | 中，需集成工作 | 高 | 可以验证所选任务 |
| 论文/视频精确复现 | 原实验结果与能力 | 当前仓库单独不足 | 极高且部分缺失 | 需要作者完整实验资产 |

## Risk Matrix

| 风险 | 可能性 | 影响 | 分数 | 缓解措施 | Owner |
|---|---:|---:|---:|---|---|
| 将 Fake 测试误认为真实任务复现 | 4 | 5 | 20 | 分层报告测试结论，明确替身边界 | 验证者 |
| 上游 RoboTwin/LIBERO 版本不兼容 | 4 | 4 | 16 | 固定 commit、先做 reset-observe-step-close 冒烟测试 | 集成者 |
| 缺少可用 primitive policy | 5 | 5 | 25 | 优先复用已有策略/权重，再接入 Thea | 策略负责人 |
| 模型输出非确定导致结果波动 | 3 | 3 | 9 | 固定任务集，多次运行并记录事件与成功率 | 评测负责人 |
| GPU、CUDA 或资产配置失败 | 3 | 4 | 12 | 在接入 Thea 前独立验证 benchmark 和策略 | 环境负责人 |
| 无法对齐论文具体实验配置 | 4 | 5 | 20 | 获取作者 commit、配置、权重、数据和评测协议 | 项目负责人 |

## Cost and Timeline

- Option A：当前已完成核心回归；扩展到 Lark 和覆盖报告约 0.5 天。
- Option B：约 0.5-1 天，另有少量模型 API 费用或本地推理资源。
- Option C：已有可用策略时约 2-5 天；没有策略时至少 1-3 周，训练可能更久。
- 论文级精确复现：当前信息不足，无法可靠估时；取决于是否能获得未随仓库发布的实验资产。

## Recommendation

采用分层验证，而不是直接跳到论文级复现。先把 Option A 作为框架基线，再完成 Option B 证明真实模型能够驱动 Tool 闭环，最后只选择一个已能在上游独立成功的 RoboTwin 或 LIBERO 任务做 Option C。这样可以把 Harness 问题、模型问题、仿真器问题和策略问题分开定位。

## MVP Path

1. 保存当前基线：Harness 137 项与 Simulation 8 项测试全部通过。
2. 输出一次 Fake RoboTwin 的完整事件流，核对 Observation、Tool Call、`process -> success`、`done` 和关闭资源。
3. 配置一个真实 LLM，使用无物理依赖的确定性 Tool 验证 Context 和 Tool Calling。
4. 单独安装并验证一个上游 benchmark episode，可完成 reset-observe-step-close。
5. 选择一个已有 primitive policy 的单任务，先让它脱离 Thea 独立成功。
6. 将 Episode、Projector、Tool Policy、Evaluator 和 Harness 组装后做多次端到端运行。

## Open Questions

- 目标是验证公开 Harness 功能，还是严格复现论文/视频中的某个任务与成功率？
- 当前是否已有 RoboTwin/LIBERO、GPU 和可工作的 primitive policy/权重？

## Next Steps

- 下一步建议先完成真实 LLM + 确定性 Tool 的验证，它是从当前 Fake 测试到真实具身仿真之间成本最低、信息增益最高的一步。

---

Doc-ID: FEAS-2026-08-22-002
Doc-Type: feasibility
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户要求评估 alice_ws 的 LLM API 能否用于 Thea 第二级复现
Activated-Skills: feasibility-analysis

## Summary

- `alice_ws` 主项目使用 DashScope Qwen 的 OpenAI-compatible Chat Completions API。
- Alice 通过 `DASHSCOPE_API_KEY`、`QWEN_MODEL`、`QWEN_BASE_URL` 配置，当前工作区中这些项目已配置，但本次没有读取或调用凭据内容。
- Alice 的客户端只发送普通 `messages` 并解析文本 `content`，没有 Tool Calling 支持，不能直接充当 Thea 第二级模型实现。
- Thea 原生 `provider: qwen` 使用同一类 DashScope API，能够发送 Tool Definitions、回传 Tool Result 并解析 `tool_calls`，适合第二级验证。
- 当前 Thea `.venv` 尚未安装 `openai` SDK，需要安装 `./harness[openai]`。
- Alice 存在硬编码凭据且 `.env` 权限为 `664`；旧 Key 应立即轮换，不能直接复用暴露凭据。

## Assumptions

- 用户有权使用对应的 DashScope 账户，并接受第二级验证产生的少量 API 调用费用。
- Alice 配置的 Qwen 模型在当前 DashScope 账户与区域中支持 Function/Tool Calling；需要一次在线 smoke test 最终确认。
- 不要求复用 Alice 的 LLM 客户端类，只要求复用同一个 API 服务。

## Inputs and Assumptions

Alice 的 `QwenChatClient` 使用标准库 `urllib`，向 DashScope compatible-mode 的 `/chat/completions` 端点发送 Bearer Token、模型、消息和温度，并读取 `choices[0].message.content`。它实现了超时、重试和绕过代理，但没有 `tools` 请求字段、`tool_calls` 响应解析或 Tool Result 历史。Thea 的 Qwen Provider 使用 OpenAI SDK，base URL 为 compatible-mode 的 `/v1` 根路径，并由统一 OpenAI Adapter 完整处理 Tool Definition、assistant Tool Call 和 `role=tool` 消息。

## Options

### Option A：使用 Thea 原生 Qwen Provider（推荐）

- Approach：轮换 DashScope Key，在 Thea 环境安装 OpenAI extra，配置 `provider: qwen` 和 Alice 使用的模型名，由 Thea 自己发送 Tool Calling 请求。
- Pros：改动最小；完整走 Thea Provider Adapter 和 Agentic Loop；可直接验证第二级目标。
- Cons：Alice 的 `QWEN_NO_PROXY` 和自定义重试配置不会自动迁移；需单独处理网络环境。
- Dependencies：新 DashScope Key、`openai>=1.40,<3`、可访问 DashScope 的网络、支持 Tool Calling 的模型。
- Effort and Cost：约 1-2 小时实现和单次验证，10 次回归约 0.5 天；API 成本较低但取决于模型价格。
- Risks：模型或区域不支持 Tool Calling；代理/VPN 阻断；模型偶发不调用 Tool。

### Option B：扩展 Alice 客户端并适配 `ModelProtocol`

- Approach：给 Alice 客户端增加 `tools`、Tool Result 消息和 `tool_calls` 解析，再写一层 Thea `ModelProtocol` Adapter。
- Pros：可以保留 Alice 的无代理和重试行为。
- Cons：重复实现 Thea 已有能力；需要维护两套消息转换；更容易出现 Tool Call ID 和历史格式错误。
- Dependencies：与 Option A 相同，另需跨仓库代码维护。
- Effort and Cost：约 1-2 天。
- Risks：适配行为与 Thea 内建 OpenAI Adapter 分叉。

### Option C：直接在 Alice Conda 环境运行 Thea

- Approach：把 Thea 安装进 `alice_llm_env` 并共用其 OpenAI SDK 与网络配置。
- Pros：少安装一个 SDK。
- Cons：混合两个项目依赖和 `PYTHONPATH`；ROS/用户包注入可能影响可重复性；污染 Alice 环境。
- Dependencies：Alice 环境可写且依赖无冲突。
- Effort and Cost：表面约 0.5 小时，后续排错成本不可控。
- Risks：环境耦合和不可复现性高，不推荐。

## Comparison

| 方案 | Tool Calling | 环境隔离 | 实现成本 | 推荐度 |
|---|---:|---:|---:|---:|
| A. Thea 原生 Qwen Provider | 原生支持 | 高 | 低 | 高 |
| B. 扩展 Alice Client | 需开发 | 中 | 中 | 低 |
| C. 混用 Alice 环境 | 可通过 Thea 支持 | 低 | 表面低、风险高 | 不推荐 |

## Risk Matrix

| 风险 | 可能性 | 影响 | 分数 | 缓解措施 | Owner |
|---|---:|---:|---:|---|---|
| 仓库中的旧 Key 已泄露 | 5 | 5 | 25 | 立即吊销/轮换；从脚本移除；凭据文件设为 `600` | 凭据所有者 |
| Qwen 模型不返回 `tool_calls` | 2 | 5 | 10 | 先做最小 Function Calling smoke test | 验证者 |
| VPN/代理阻断 DashScope | 3 | 4 | 12 | 先使用 `NO_PROXY`；必要时由管理员配置受控路由 | 环境负责人 |
| 错把完整 `/chat/completions` URL 配给 Thea | 3 | 3 | 9 | Thea 使用 `/compatible-mode/v1` 根 URL或省略 `base_url` | 集成者 |
| 混用 Alice 与 Thea Python 环境 | 3 | 4 | 12 | 保持 Thea `.venv`，仅共享服务配置 | 集成者 |
| 真实模型输出波动 | 3 | 3 | 9 | 固定简单任务，连续运行 10 次并记录事件 | 评测者 |

## Cost and Timeline

- 安全处置与配置：约 15-30 分钟。
- 安装 Provider 依赖和离线构造验证脚本：约 30-60 分钟。
- 一次在线 Tool Calling smoke test：约 5-10 分钟。
- 10 次第二级完整回归与结果汇总：约 30-60 分钟。
- API 费用：通常是少量短上下文请求，准确金额取决于所选 Qwen 模型定价。

## Recommendation

可以使用 Alice 所依赖的 DashScope API 服务完成 Thea 第二级复现，但应使用 Thea 原生 `qwen` Provider，而不是导入 `alice_ws.brain.llm.QwenChatClient`。在任何联网调用前，先轮换已暴露的旧凭据，并把新 Key 仅放入权限受限的环境文件或进程环境。Thea 的配置应使用 DashScope `/v1` 根 URL，不能直接复制 Alice 客户端所需的完整 `/chat/completions` URL。

建议配置：

```yaml
llm:
  provider: qwen
  model: qwen3-max
  api_key_env: DASHSCOPE_API_KEY
  max_tokens: 1024

context:
  compaction:
    enabled: false

servers: []
```

若使用标准 DashScope 地址，可省略 `base_url`；如必须显式填写，应使用：

```yaml
base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
```

## MVP Path

1. 吊销并轮换 Alice 工作区中暴露的 DashScope Key，移除脚本硬编码，并限制 `.env` 权限。
2. 在 Thea `.venv` 安装 `./harness[openai]`，不混用 Alice Conda 环境。
3. 配置 `provider: qwen`、`model: qwen3-max` 和新 `DASHSCOPE_API_KEY`。
4. 先发送一次只含一个确定性 Tool 的在线请求，确认响应包含合法 `tool_calls`。
5. 运行完整二轮 Harness 验证：Tool Call、Tool Result 回写、最终回答引用验证码、`done(completed)`。
6. 连续运行 10 次，统计 Tool 选择、参数合法、结果引用和任务完成率。

## Open Questions

- 是否已经轮换暴露的 DashScope Key？
- 当前网络是否仍需绕过 VPN 才能访问 DashScope？
- 是否授权下一步产生少量费用的真实 API smoke test？

## Next Steps

- 获得新 Key 与联网调用授权后，实现并运行 Thea 第二级验证脚本。

---

Doc-ID: FEAS-2026-08-24-001
Doc-Type: feasibility
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户希望在尚未安装 LIBERO 的情况下评估 Qwen LLM + Scene Graph + Thea 全链路仿真方案
Activated-Skills: feasibility-analysis

## Summary

- 当前仓库具备 LIBERO `Episode`、RGB Observation Projector、Simulation Runtime 和 Evaluator，但没有现成可运行的 LIBERO Harness Factory。
- 当前仓库只定义 Scene Graph 协议、Brief 和查询 Tool，没有 LIBERO 感知、跟踪或图构建后端。
- 当前系统和项目 `.venv` 均未安装 `libero`；本次未执行安装。
- 对当前 `qwen3-max` 文本决策模型，最适合的第一版是由 LIBERO 仿真真值生成文本 `SceneGraphBrief`，不向模型发送图片。
- 第一阶段推荐固定一个简单单物体 pick-and-place 任务和 initial state，用演示动作回放或现成策略完成低层动作，先验证完整 Harness 闭环。
- 真正缺失的两个核心模块是 `LIBERO state -> Scene Graph` 和 `semantic Tool -> continuous action policy`。

## Assumptions

- 时间估算按一名熟悉 Python、MuJoCo/robosuite 和机器人策略部署的开发者计算。
- 当前 `qwen3-max` 按文本 Tool-Calling 模型使用，不依赖其视觉能力。
- 第一阶段目标是验证 Thea 全链路，而不是复现 LIBERO 论文成功率或训练通用策略。
- 用户允许后续创建独立环境并下载官方 LIBERO、任务资产或 demonstrations，但本次不安装。

## Inputs and Assumptions

当前仓库的 `LiberoEpisode.from_suite()` 已能通过官方 benchmark API 构造 `OffScreenRenderEnv`，选择 suite、`task_id`、`initial_state_id` 和 seed，并将 `reset/step/check_success/close` 统一为 Thea Simulation 接口。`SimulationRuntime` 已能注册动作 Tool、保存 `run_id` 对应的执行后证据，`SimulationTaskEvaluator` 已能把 LIBERO `check_success()` 映射为 `process/success/failure`。

缺失部分包括：LIBERO 的安装与版本锁定、真实任务 factory、低层动作策略、Scene Graph Provider、文本模型适用的 Observation 策略、Qwen 配置以及真实环境测试。`project_libero_observation()` 会把所有 `*_image` 字段编码为图像消息；若把 Qwen 当作纯文本 LLM 使用，不应直接把它作为模型 Observation Provider，而应让 Scene Graph 独立读取环境状态并把 Brief 放入 Refreshed context。

## Options

### Option A：仿真真值 Scene Graph + 固定 demonstration 回放

- Approach：固定一个简单 LIBERO 单任务、initial state 和 seed，从 LIBERO 环境真值读取对象位姿与机器人状态生成 Scene Graph；Qwen 根据 Brief 调用一个语义 Tool；Tool 回放该初始状态对应的 demonstration action 序列。
- Pros：最快形成真实 LIBERO `reset -> Qwen -> Tool -> actions -> check_success -> evaluator -> done` 闭环；无需训练策略或视觉检测器；问题定位清晰。
- Cons：动作只适用于匹配的任务和 initial state；Qwen 的规划价值有限；不能证明泛化能力。
- Dependencies：官方 LIBERO 环境与任务资产、选定任务的 demonstration action、Thea `harness[openai]` 和 `simulation`、DashScope 凭据。
- Effort and Cost：环境安装和冒烟 0.5-1.5 天；Scene Graph 与 factory 1-2 天；回放与验证 1 天；合计约 2.5-4.5 天。无需策略训练费用。
- Risks：demonstration 与环境版本/初始状态不一致；LIBERO 对象状态读取 API 需要安装后确认。

### Option B：仿真真值 Scene Graph + 现成或训练好的 LIBERO 策略

- Approach：保留特权 Scene Graph，由 Qwen 选择 `pick_object`、`place_object` 或任务级 `execute_task`；Tool 后端调用预训练 LIBERO policy 产生连续 action chunk。
- Pros：能在多个 initial state 上验证 Qwen 决策和真实策略执行；比回放更接近可用系统；仍然避开视觉感知误差。
- Cons：需要可用 checkpoint、预处理、相机与动作空间完全对齐；若只有任务级 policy，Qwen 仍只是在选择任务入口。
- Dependencies：Option A 的全部依赖、策略代码/权重、推理 GPU、观测归一化和动作反归一化配置。
- Effort and Cost：已有兼容 checkpoint 时约 5-10 个工作日；若从 demonstration 训练新策略，通常至少 3-6 周，GPU 成本另计。
- Risks：checkpoint 与 suite、机器人、图像尺寸、初始状态和控制频率不兼容；成功率主要受策略影响。

### Option C：RGB/RGB-D 感知 Scene Graph + 策略

- Approach：从 `agentview_image` 和 `robot0_eye_in_hand_image` 做目标检测/分割、位姿估计、跨帧关联和关系推断，再生成 Scene Graph；Qwen 只读取 Brief，Tool 调用学习策略或运动规划器。
- Pros：最接近以后迁移真实机器人的体系；不依赖仿真特权状态；Scene Graph 能真正承担文本 LLM 的视觉代理。
- Cons：感知、跟踪、坐标变换和策略四套误差叠加；LIBERO 的 RGB 视角未必足够稳定恢复全部几何信息。
- Dependencies：Option B 的依赖、检测/分割模型、相机标定与深度/位姿、对象关联和 graph storage。
- Effort and Cost：已有感知组件时约 3-6 周；从零搭建通常更久；需要额外 GPU 推理资源。
- Risks：遮挡、语义混淆、ref 抖动、坐标系错误会导致 Qwen 调用错误对象。

## Comparison

| 方案 | 全链路真实性 | Scene Graph 来源 | 策略泛化 | 首次跑通时间 | 推荐阶段 |
|---|---:|---|---:|---:|---|
| A. 真值图 + demo 回放 | 中 | 仿真真值 | 无 | 2.5-4.5 天 | 首个 MVP |
| B. 真值图 + 学习策略 | 高 | 仿真真值 | 取决于 checkpoint | 5-10 天起 | 第二阶段 |
| C. 感知图 + 学习策略 | 最高 | RGB/RGB-D 感知 | 取决于两者 | 3-6 周起 | 迁移实机前 |

## Required Architecture

```text
LIBERO OffScreenRenderEnv
  ├─ reset / step / check_success
  │        │
  │        └─ LiberoEpisode -> SimulationRuntime -> Evaluator
  │
  ├─ simulator object/robot state
  │        └─ LiberoSceneGraph.refresh_from_perception()
  │              └─ SceneGraphBrief(text)
  │
  └─ continuous actions
           ▲
Qwen LLM -> semantic Tool -> demo replay / policy
```

建议新增一个独立部署包，例如：

```text
libero_runtime/
├── factory.py       # 构造 Episode、Runtime、Scene Graph、Tools、Harness
├── scene_graph.py   # LIBERO 真值状态到 SceneGraphBrief/relations
├── policies.py      # demonstration replay 或 policy action chunks
├── run.py           # 非 Lark standalone 入口，可选
└── tests/           # Fake env、Scene Graph、factory 和事件链测试
configs/
└── libero_standalone.yaml
```

`LiberoSceneGraph` 至少应实现：

- `refresh_from_perception()`：读取最新对象位姿、机器人末端/夹爪状态和任务相关容器状态；
- `brief()`：产生稳定语义 ref，例如 `red_mug_1`、`wooden_table_1`，同时给出粗位置、freshness、confidence 和 holding；
- `apply_confirmed_execution()`：只在 evaluator 确认成功后更新 execution-derived graph state；
- 可选的 `has_ref()`、`get_object_relations()` 和 `get_image()` 查询边界。

对于第一版文本 Qwen，Brief 应包含做决策所需的全部对象和位置，不建议注册 `get_image`，也不建议把 `runtime.observation_provider` 直接传给 Harness，因为它会发布图像块。可让 Scene Graph 直接读取同一个 Episode/环境，并使用空或文本安全的 Observation Provider。等换成 VLM 后，再恢复 `project_libero_observation()`。

## Risk Matrix

| 风险 | 可能性 | 影响 | 分数 | 缓解措施 | Owner |
|---|---:|---:|---:|---|---|
| LIBERO 与当前 Python/MuJoCo/robosuite 版本冲突 | 4 | 4 | 16 | 使用独立 conda 环境，固定 LIBERO commit 和依赖锁 | 环境负责人 |
| 仓库已有 adapter 与安装版本 API 不一致 | 3 | 4 | 12 | 先运行 `from_suite/reset/observe/step/close` 冒烟，不立即接 Qwen | 集成者 |
| `qwen3-max` 收到图像块后忽略或拒绝请求 | 4 | 4 | 16 | MVP 不发布图像，只发送 SceneGraphBrief 文本 | 模型负责人 |
| Scene Graph ref 不稳定或语义不足 | 3 | 5 | 15 | 仿真对象名建立确定性 ref；测试跨 Turn 和动作后稳定性 | Scene Graph 负责人 |
| demonstration 与 initial state 不匹配 | 4 | 4 | 16 | 固定 suite/task/init-state/seed/version，并校验首帧哈希或状态 | 策略负责人 |
| 缺少可用 primitive policy | 5 | 5 | 25 | 第一阶段用 demonstration 回放；第二阶段再接 checkpoint | 策略负责人 |
| Harness completed 被误报为 LIBERO success | 3 | 5 | 15 | 只以 evaluator `success` 和 `check_success()` 统计任务成功 | 评测负责人 |
| 特权 Scene Graph 掩盖真实感知难度 | 5 | 3 | 15 | 报告中标记 privileged perception，并将感知迁移列为独立阶段 | 项目负责人 |

## Cost and Timeline

- 环境阶段：0.5-1.5 天；只完成 LIBERO 安装、suite 枚举、固定任务和 `reset/observe/step/close`。
- 接线阶段：1-2 天；完成部署 factory、文本 Observation 策略、Evaluator 配置和资源关闭。
- Scene Graph MVP：1-2 天；支持单任务相关对象、机器人 holding 和基本 `on/inside/near` 关系。
- demonstration 回放：约 1 天；固定任务和 initial state，验证动作维度和成功条件。
- Qwen 全链路验证：0.5-1 天；先 Scripted Model，再 Qwen，记录 Tool Call、run_id、Evaluator 和 `done`。
- 总计：单人约 3-6 个工作日可形成一个可信的 Option A MVP，具体取决于 LIBERO 安装与状态 API 兼容性。

## Recommendation

采用 Option A 作为第一阶段，再演进到 Option B。不要一开始接入通用视觉 Scene Graph，也不要先训练新策略。当前目标应是证明：LIBERO 真实 episode 能启动；仿真真值能稳定转换成文本 Brief；Qwen 能根据 Brief 选择合法 Tool/ref；动作确实进入 LIBERO；最终成功来自 `check_success()` 和 evaluator。

首个任务应选择固定 initial state 的简单单物体 pick-and-place，不要从 `libero_10` 的长程多步骤任务或多对象歧义任务开始。安装后先枚举实际 suite 与语言指令，再从 `libero_object` 或 `libero_spatial` 中选择对象少、关系明确、已有 demonstration 的任务。仓库文档的 `libero_10/task_id=0` 可用于 adapter 冒烟，但不应在未查看任务和策略资产前直接作为首个 MVP。

## MVP Path

1. 创建独立 LIBERO conda 环境，按所选官方 commit 的要求安装 LIBERO、MuJoCo/robosuite 和任务资产；不要污染当前 Thea `.venv`。
2. 在该环境 editable 安装 `./harness[openai]` 与 `./simulation`，保留 `provider: qwen` 配置。
3. 枚举 suite/task/language/init states，选择一个简单单物体 pick-and-place 和固定 initial state。
4. 单独运行 `LiberoEpisode.from_suite()` 的 `reset -> observe -> one safe step -> check_success -> close` 冒烟，记录 observation keys 和 action shape。
5. 获取该 initial state 对应的 demonstration actions，并先在不经过 Thea 时完成回放验证。
6. 实现最小 `LiberoSceneGraph`：稳定语义 ref、对象粗位置、robot holding、必要关系和 freshness。
7. 实现 `libero_runtime.factory:create_harness`，注册一个语义动作 Tool，将 `required_tools` 和 `segment_tools` 配好，并使用 `SimulationTaskEvaluator`。
8. 使用 Scripted Model 先验证 `process -> success -> done`，避免同时调试 Qwen。
9. 切换到 `qwen3-max`，只发送文本 SceneGraphBrief 和 Tool Definitions，不发布相机图像；验证 Tool 名称、ref 和参数合法性。
10. 固定任务后运行至少 10 个 episode，分别统计环境启动率、Scene Graph 正确率、Tool Call 合法率、策略执行率和 LIBERO 成功率。

## Success Metrics

- LIBERO 环境：10/10 次可重复 reset 到同一 initial state，资源正常关闭。
- Scene Graph：所有任务相关对象拥有唯一稳定 ref；动作前后 Brief 与仿真真值一致。
- Qwen 决策：至少 9/10 次选择正确 Tool，参数只引用 Brief 中存在的 ref。
- 协议：每次动作具有唯一 `run_id`，Evaluator 证据能与该 run 对应。
- 任务：成功只在 LIBERO `check_success()` 为真时计数，不使用模型文本作为成功依据。

## Open Questions

- 希望首个目标只是固定 initial state 的全链路 smoke，还是需要跨多个 initial state 的成功率？
- 是否已有 LIBERO demonstrations 或希望后续接入某个具体预训练策略？
- 当前机器的 CUDA、MuJoCo/EGL 和 conda 版本是否已有其他项目约束？
- `qwen3-max` 是否明确按纯文本模型使用，还是后续允许更换为视觉 Qwen 模型？

## Next Steps

- 在获得安装授权后，第一步只创建隔离环境、安装并锁定 LIBERO，然后输出 suite/task/observation/action 接口探测结果；暂不接 Qwen、不训练策略。

---

Doc-ID: FEAS-2026-08-24-002
Doc-Type: feasibility
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户希望 LIBERO GUI 在等待任务、Qwen 调用、真实动作执行和任务结束后持续显示
Activated-Skills: feasibility-analysis

## Summary

- 当前 robosuite 1.4 已包含基于 OpenCV 的实时 renderer，现有环境具备 GUI 条件。
- 推荐将 GUI 作为 deployment-local observer，Qwen 继续只读取文本 Scene Graph。
- 需要显式维持 render event loop，并将动作回放限速到记录的 `20 Hz`。
- 推荐 GUI 在任务结束后继续打开，直到用户按 `q`、`Esc`、Enter 或 `Ctrl-C`。

## Assumptions

- 从有桌面会话和有效 `DISPLAY` 的本机终端启动。
- 第一阶段仍只支持固定 bowl-on-plate 任务。
- GUI 不改变动作、Scene Graph 或 evaluator success 语义。

## Open Questions

- 任务结束后的退出键最终选择 `q/Esc` 还是终端 Enter。

## Inputs and Assumptions

- 当前 `GroundTruthReplayEnv` 使用 `has_renderer=False`。
- `python-libero` 默认使用 EGL；robosuite GUI 是 `OpenCVRenderer` 显示离屏 camera frame。
- 当前 CLI 立即使用配置中的 instruction，不等待终端输入，且 Harness 结束后立即关闭环境。

## Options

### Option A：同进程 OpenCV GUI（推荐）

- 环境以 `has_renderer=True`、`render_camera=agentview` 创建。
- reset 后通过 render/poll 循环等待终端任务。
- Qwen 选中工具后，每个 `episode.step()` 后调用一次 `render()`，并以 `20 Hz` pacing。
- done 后进入 keep-open loop，直到用户显式退出。
- 优点：复用现有 renderer，画面与真实执行环境完全一致，改动较小。
- 缺点：Qwen 网络请求期间窗口可能短暂停止刷新，但窗口不会关闭。
- 工作量：约 0.5-1 个工作日，含测试。

### Option B：独立 GUI observer 进程

- 仿真进程持续发布 state/XML，第二进程同步 state 并渲染。
- 优点：GUI 与模型/动作执行完全解耦，网络等待期间仍保持响应。
- 缺点：需要 IPC、状态同步和双环境资源，容易出现观察画面与真实执行错位。
- 工作量：约 1-2 个工作日，风险更高。

## Comparison

Option A 已满足“窗口先打开、终端发送任务、Qwen 决策、可见动作、结束后保留”的目标。Option B 只有在 Qwen 请求可能阻塞很久且必须保持窗口持续高帧率时才有价值。

## Risk Matrix

| 风险 | 可能性 | 影响 | 分数 | 缓解措施 | Owner |
|---|---:|---:|---:|---|---|
| 无有效 `DISPLAY` 导致 OpenCV 窗口失败 | 2 | 4 | 8 | 启动前检查桌面会话；给出明确错误 | deployment |
| 479 步执行过快看不清 | 5 | 3 | 15 | 按 HDF5 `control_freq=20` 限速 | replay |
| Qwen 网络等待期间 GUI 短暂不响应 | 3 | 2 | 6 | MVP 接受；后续再引入线程/IPC | CLI |
| GUI 生命周期提前被 `Harness.close()` 结束 | 4 | 3 | 12 | keep-open loop 放在 close 之前，finally 统一清理 | CLI |
| GUI 误将 RGB 发布给 Qwen | 2 | 5 | 10 | 保持 `use_camera_obs=False` 和 text-only projector | factory |

## Cost and Timeline

- Option A：0.5-1 个工作日，包括 GUI flags、交互等待、20 Hz pacing、退出处理和 smoke test。
- Option B：1-2 个工作日，包括 IPC、同步和双进程资源管理。

## Recommendation

采用 Option A。GUI 仅作为本地观察器，维持现有 Qwen text-only contract；动作仍逐步进入同一个 LIBERO env，成功仍只由 native predicate 和 evaluator 决定。

## MVP Path

1. 增加 `--gui --interactive --keep-open`，并保留当前无参数 headless 行为。
2. env builder 接受 `has_renderer` 和 `render_camera`，wrapper 暴露 `render()`。
3. reset 后循环 `render()` 并轮询 stdin；收到任务文本后才调用 Harness。
4. Tool 每步后 render，并按 `20 Hz` 控制播放速度。
5. done 后继续 render，直到 `q/Esc/Enter/Ctrl-C`，随后执行现有 close 路径。
6. 测试 GUI 不改变动作数、run_id、evaluator verdict、Scene Graph 和无图片 Prompt。

## Open Questions

- 任务输入是否只用当前终端，还是未来需要从 Lark/HTTP 通道发送？
