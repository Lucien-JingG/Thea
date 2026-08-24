Doc-ID: QA-2026-08-21-001
Doc-Type: qa
Owner: Thea
Date: 2026-08-21
Version: v1.0
Status: final
Source: 用户询问仓库中的具体 Agentic Loop 示例及其实现方式
Activated-Skills: qa-basic

## Summary

- 最小示例是 `harness/tests/test_standalone_distribution.py` 中的两轮 `echo` Tool 测试。
- 具身示例是 `simulation/tests/test_simulation.py` 中的 RoboTwin Adapter 测试。
- 外层循环由模型轮次驱动，每轮最多执行模型返回的第一个 Tool Call。
- 对于 `segment_tools`，单次 Tool Call 内部可执行多个动作段，并在每段后由 Evaluator 判断 `process`、`success` 或失败。
- 模型不再返回 Tool Call 时，任务以 `model_returned_no_tool_call` 结束。

## Assumptions

- 这里的 Agentic Loop 指 `Harness.run_stream()` 发起的任务级推理与执行闭环。

## Open Questions

- None

## Question

仓库里有没有具体例子？整个 Agentic Loop 是怎么完成的？

## Answer

`test_two_turn_standalone_agentic_loop` 展示了最小闭环：模型第一轮调用 `echo`，Tool Result 被写回上下文，第二轮模型返回 `Done.` 且不再调用 Tool，任务结束。`test_robotwin_adapter_runs_through_the_agentic_loop` 展示了具身闭环：模型调用一次 `pick_object`，该 Tool 在同一个模型决策内部连续执行两个 action segment，Evaluator 依次返回 `process` 和 `success`；随后模型进入下一轮，看到更新后的上下文并返回完成文本。主循环位于 `harness/runtime/agentic_loop.py`，Tool 执行与 segment 循环位于 `harness/runtime/execution.py`，参数校验和结果规范化位于 `harness/tools/registry.py`，观测、安全上下文与 Scene Graph 的刷新位于 `harness/runtime/core.py`。

## References

- `harness/tests/test_standalone_distribution.py`
- `simulation/tests/test_simulation.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/execution.py`
- `harness/runtime/core.py`
- `harness/tools/registry.py`

## Next Steps

- 下一步可沿 RoboTwin 示例逐函数展开一次完整调用栈。

---

Doc-ID: QA-2026-08-21-002
Doc-Type: qa
Owner: Thea
Date: 2026-08-21
Version: v1.0
Status: final
Source: 用户询问仓库中包含哪些具身相关任务
Activated-Skills: qa-basic

## Summary

- 仓库正式提供 LIBERO 与 RoboTwin 2.0 的通用 Episode Adapter，但不内置上游 benchmark 的任务资产。
- 唯一具名的 RoboTwin 示例任务是 `pick_dual_bottles:demo_clean`，指令为拾取两个瓶子。
- LIBERO 示例选择 `libero_10` 的 `task_id=0`；实际任务语言和 BDDL 来自外部 LIBERO 安装。
- 仿真测试还使用一个抽象的单物体抓取任务验证执行与评估闭环。
- 真实机器人移植模板提供导航、抓取、放置三种示例 Tool 接口，但不是可直接运行的任务实现。

## Assumptions

- “任务”同时涵盖 benchmark episode 与仓库示例中的具身技能组合。

## Open Questions

- None

## Question

当前仓库中有哪些具身相关任务？

## Answer

仓库在任务层面接入 LIBERO 和 RoboTwin 2.0，任务清单由上游环境动态提供，而不是保存在 Thea 仓库中。仓库内可明确点名的实例包括 RoboTwin 的 `pick_dual_bottles:demo_clean` 双瓶抓取，以及测试中的 LIBERO 单物体抓取；LIBERO 文档还演示了动态加载 `libero_10` 的第 0 个任务。`examples/port-template` 中的 `navigate_to`、`pick_object` 和 `place_object` 是真实机器人移植接口示例，不包含机器人 SDK 或策略实现。

## References

- `simulation/README.md`
- `simulation/thea_simulation/adapters/libero.py`
- `simulation/thea_simulation/adapters/robotwin.py`
- `simulation/tests/test_simulation.py`
- `examples/port-template/tools.py`

## Next Steps

- 可进一步分析如何把一个具体 LIBERO 或 RoboTwin 任务接入 Tool Policy 和 Agentic Loop。

---

Doc-ID: QA-2026-08-21-003
Doc-Type: qa
Owner: Thea
Date: 2026-08-21
Version: v1.0
Status: final
Source: 用户要求用一个 RoboTwin 任务说明 Thea 各部分的具体作用
Activated-Skills: qa-basic

## Summary

- 示例任务为 `pick_dual_bottles:demo_clean:0`，指令是 `Pick up both bottles.`。
- `RoboTwinEpisode` 统一任务初始化、观测、低层动作、成功信号和资源关闭。
- `SimulationRuntime` 将相机观测发布给模型，将语义 Tool 连接到动作策略，并保存执行后证据。
- Harness Context 将指令、Observation、Tool Schema、记忆、安全信息与 Scene Graph 组织成模型输入。
- Agentic Loop 每轮允许模型选择一个 Tool；Tool Registry 校验后交给策略执行。
- Evaluator 在每个动作段后返回 `process`、`success` 或 `failure`，控制继续执行或退出。
- 测试使用脚本模型、Fake 环境和占位动作，只验证控制流，不代表已经实现真实双瓶抓取策略。

## Assumptions

- 说明以仓库测试中的 RoboTwin 双瓶任务为例，同时描述真实部署时各接口应承担的职责。

## Open Questions

- None

## Question

以一个 RoboTwin 任务为例，Thea 工作流中的各个部分怎样发挥具体作用？

## Answer

任务进入 `Harness.run_stream()` 后，Harness 在每轮刷新由 `RoboTwinEpisode` 提供并由 Projector 转换的当前视觉 Observation，再把指令、系统约束、Tool 定义、记忆、安全上下文和 Scene Graph 交给模型。模型只负责选择一个高层 Tool，例如 `pick_object(target="bottle_1")`；`ToolRegistry` 校验名称和参数，`SimulationRuntime` 调用该 Tool 背后的 primitive policy，policy 生成低层动作并通过 `RoboTwinEpisode.step()` 发送给环境。每个动作段产生带 `run_id` 的执行证据，`SimulationTaskEvaluator` 根据 RoboTwin 的成功、终止和截断状态返回 `process`、`success` 或 `failure`；仅当 Tool 配置为 `segment_tools` 且状态为 `process` 时，Harness 才在同一个模型决定内继续动作段。评估退出后，Tool Result 回写上下文，模型下一轮根据新观测决定继续或结束；最后 Harness 合并任务记忆、发出 `done` 并关闭 Episode。

## References

- `simulation/tests/test_simulation.py`
- `simulation/thea_simulation/adapters/robotwin.py`
- `simulation/thea_simulation/runtime.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/execution.py`
- `harness/runtime/core.py`
- `harness/tools/registry.py`

## Next Steps

- 可继续具体分析 `pick_object` primitive policy 应怎样把视觉目标转换成 RoboTwin 动作序列。

---

Doc-ID: QA-2026-08-21-004
Doc-Type: qa
Owner: Thea
Date: 2026-08-21
Version: v1.0
Status: final
Source: 用户询问运行 simulation 测试所需的最低准备工作
Activated-Skills: qa-basic

## Summary

- 仓库自带的 simulation 协议测试不需要安装 LIBERO、RoboTwin、MuJoCo、SAPIEN、模型 API 或 Lark。
- 最低环境要求是 Python 3.10+，并在隔离环境中安装本地 `harness[test]`、`simulation[test]`。
- 双瓶 Agentic Loop 测试可通过精确 pytest node id 单独运行。
- 真实 RoboTwin 任务还需要外部 RoboTwin 环境、任务配置与资产、Observation 依赖、primitive policy、模型和 Harness 组装代码。
- 当前工作区没有 `.venv`、`.env`、`config.yaml`，`thea_simulation` 未安装，系统 `pytest` 也因缺少 `exceptiongroup` 无法启动。

## Assumptions

- “这个测试”首先指 `test_robotwin_adapter_runs_through_the_agentic_loop`，同时需要说明它与真实 RoboTwin 仿真的准备差异。

## Open Questions

- None

## Question

至少完成哪些准备工作，才能在 simulation 中运行该测试？

## Answer

对仓库自带的 Fake RoboTwin 测试，只需 Python 3.10+、独立虚拟环境，以及本地安装 `./harness[test]` 和 `./simulation[test]`；随后从仓库根目录通过 pytest 的完整 node id 运行即可，不需要模型密钥、Lark 或真实 RoboTwin。若要运行真实 `pick_dual_bottles`，则必须额外安装并先独立验证 RoboTwin，准备任务 YAML、embodiment assets 和 setup 参数，实现能产出 `qpos`、`ee` 或 `delta_ee` 动作的 primitive policy，并组装 `RoboTwinEpisode`、Observation Projector、`SimulationRuntime`、Tool Registry、Evaluator、模型和 Harness。通过根目录 `simulation` 模式托管时还需要 Lark 凭据和一个真实可导入的 `module:callable` Harness Factory；直接在 Python 中调用 `run_stream()` 则不需要 Lark。

## References

- `simulation/pyproject.toml`
- `simulation/README.md`
- `simulation/tests/test_simulation.py`
- `simulation/thea_simulation/adapters/robotwin.py`
- `simulation/thea_simulation/runtime.py`
- `docs/setup/index.md`
- `README.md`
- `install.sh`
- `run.sh`

## Next Steps

- 先创建隔离环境并运行单个 Fake RoboTwin Agentic Loop 测试，再决定是否投入真实 RoboTwin 接入。

---

Doc-ID: QA-2026-08-22-005
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问最低成本 simulation 测试的性质及其无需环境、GPU 和模型 API 的原因
Activated-Skills: qa-basic

## Summary

- 该测试是针对 Thea 仿真接入控制链的组件集成测试，不是真实机器人任务测试。
- `_FakeRoboTwinEnv` 用内存计数器替代 RoboTwin、物理引擎、场景和相机渲染。
- `_one_action` 只产生常量动作 `[0.0]`，没有运行视觉模型、VLA 或运动规划算法。
- `TwoStepModel` 返回硬编码的 Tool Call 和完成文本，没有发送网络模型请求。
- 测试仍经过真实的 `Harness`、`SimulationRuntime`、`ToolRegistry`、分段执行器和 `SimulationTaskEvaluator`。
- 它能验证 Agentic Loop 接线和生命周期，不能验证真实双瓶抓取能力、物理正确性或模型决策质量。

## Assumptions

- “最低成本测试”指 `test_robotwin_adapter_runs_through_the_agentic_loop`。

## Open Questions

- None

## Question

最低成本跑通的仓库测试是什么测试，为什么不需要仿真环境、GPU 和模型 API？

## Answer

这是一个在单进程内运行的协议/组件集成测试。Fake 环境实现 `set_instruction`、`get_obs`、`take_action`、`check_success` 和 `close_env`，并用 `frame >= 2` 代表成功；动作策略只返回常量列表，脚本模型则第一轮固定调用 `pick_object`、第二轮固定返回完成文本。因此测试无需加载 RoboTwin、物理引擎、资产、相机渲染、神经网络权重或外部模型服务。它验证的是真实 Thea 编排路径：Observation 发布、Tool 注册和参数传递、`process -> success` 动作段续执行、结果回写、任务结束和资源关闭。

## References

- `simulation/tests/test_simulation.py`
- `simulation/thea_simulation/runtime.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/execution.py`

## Next Steps

- 可把测试逐行对照成一次事件序列，观察每个断言具体保护哪项框架行为。

---

Doc-ID: QA-2026-08-22-006
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问最低成本 RoboTwin 测试的运行原理和覆盖内容
Activated-Skills: qa-basic

## Summary

- 测试用内存 Fake 环境、常量动作策略和脚本模型替代外部 RoboTwin、机器人策略和模型 API。
- 第一轮模型只产生一次 `pick_object` Tool Call。
- 第一个动作段后环境未成功，Evaluator 返回 `process`，Harness 在同一个 Tool Call 内续跑第二段。
- 第二段后 Fake 环境成功，Evaluator 返回 `success`，最终 Tool Result 写回模型上下文。
- 第二轮模型不再调用 Tool，Agentic Loop 完成任务并关闭 Runtime。
- 断言重点验证 `process -> success` 评估序列、最终 `done` 事件和资源关闭。

## Assumptions

- “这个测试”指 `test_robotwin_adapter_runs_through_the_agentic_loop`。

## Open Questions

- None

## Question

这个测试的运行原理是什么，测试了哪些内容？

## Answer

测试先用 `_FakeRoboTwinEnv` 构造一个两次动作后成功的 Episode，再将它接入真实的 `RoboTwinEpisode`、`SimulationRuntime`、`ToolRegistry`、`SimulationTaskEvaluator` 和 `Harness`。脚本模型第一轮固定返回 `pick_object(target="bottle_1")`；该 Tool 每个 segment 只产生动作 `[0.0]`，第一次执行使 `frame=1` 并得到 `process`，分段执行器因此重复同一个 Tool Call，第二次使 `frame=2` 并得到 `success`。第二轮模型固定返回完成文本，Harness 发出最终 `done` 并关闭环境。测试验证 Thea 的编排、Tool 注册与调用、执行证据、Evaluator 驱动的 segment continuation、结果回写和资源生命周期；它不验证真实视觉、物理仿真、抓取策略、LLM 决策质量或上游 RoboTwin 兼容性。

## References

- `simulation/tests/test_simulation.py`
- `simulation/thea_simulation/adapters/robotwin.py`
- `simulation/thea_simulation/runtime.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/execution.py`

## Next Steps

- 可继续打印并逐项解释该测试产生的完整事件流。

---

Doc-ID: QA-2026-08-22-007
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户要求结合 Thea 核心模块说明 RoboTwin Fake Agentic Loop 测试覆盖的功能
Activated-Skills: qa-basic

## Summary

- 直接覆盖 Agentic Loop、Tool Registry、执行流水线、分段动作、Simulation Runtime、RoboTwin Adapter、Evaluator 和资源生命周期。
- 间接经过基础 Context、Observation、Task Notes、Memory consolidation 和统一模型协议，但没有充分断言这些模块的内部语义。
- 未覆盖真实模型 Provider Adapter、真实 RoboTwin 图像投影和物理环境、Scene Graph、安全过滤、Skills、Context Compaction、MCP、Lark 与真实机器人接入。
- 测试最关键的契约是：一次模型 Tool Call 可在 Evaluator 的 `process` 驱动下执行多个 segment，最终以 `success` 退出。

## Assumptions

- “这个测试”指 `test_robotwin_adapter_runs_through_the_agentic_loop`，而不是完整的八项 simulation 测试集。

## Open Questions

- None

## Question

结合 Thea 的所有核心功能模块，这个测试具体测试了哪些模块的什么功能？

## Answer

该测试直接验证 Harness 能初始化任务并运行两轮 Agentic Loop；Tool Registry 能注册和执行合法的 `pick_object`；Execution Pipeline 能把一次模型调用展开为两个 action segment；Simulation Runtime 能连接 Episode、Tool、Observation 和执行证据；RoboTwin Adapter 能设置指令、发送 `qpos` 动作、读取成功条件并关闭环境；Evaluator 能依次返回 `process` 和 `success`；Harness 最后能发出 `done` 并释放 owned resource。它还间接经过 Context 组装、Observation 发布、Task Notes 和任务结束 consolidation，但测试中的模型忽略 Context，且断言没有检查这些内容，因此只能算烟雾覆盖。真实模型 Provider、RGB Projector、物理仿真、Scene Graph、安全、Skills、Compaction、MCP、Lark 和真实机器人能力均未被该测试验证。

## References

- `simulation/tests/test_simulation.py`
- `simulation/thea_simulation/runtime.py`
- `simulation/thea_simulation/adapters/robotwin.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/execution.py`
- `harness/runtime/core.py`
- `harness/tools/registry.py`

## Next Steps

- 可按未覆盖模块选择对应测试，形成完整的 Thea 测试地图。

---

Doc-ID: QA-2026-08-22-008
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问如何验证第二级的真实 LLM 与确定性 Tool 闭环
Activated-Skills: qa-basic

## Summary

- 使用真实模型 Provider 和进程内确定性 Tool，暂不接入 RoboTwin 或 Lark。
- Tool 返回 Prompt 中不存在的运行标识和确定结果，用于证明模型真正读取了 Tool Result。
- 验证 Tool Definition、参数生成、执行、结果回写、下一轮停止和最终任务状态。
- 单次检查完整事件序列，随后重复 10 次统计闭环成功率。
- 可增加内存 Observation 和确定性 Evaluator，验证 Observation 刷新与 `success` 退出码。

## Assumptions

- 第二级指真实 LLM 驱动的 Thea 闭环，但仍使用无物理依赖的确定性环境与 Tool。

## Open Questions

- 需要选择一个可用 Provider：Anthropic、OpenAI 兼容服务或本地 Ollama。

## Question

应该怎样验证第二级的功能？

## Answer

建议新建独立验证脚本，直接构造 `Harness`，注入真实 Provider 和 `inspect_object(ref)` 确定性 Tool。任务要求模型检查 `bottle_1` 并报告结果；Tool 返回 Prompt 中预先不可见的 `location` 和 `verification_code`，从而排除模型靠猜测完成。验收事件应依次包含 Tool 列表、真实模型返回的合法 Tool Call、成功 Tool Result、第二轮无 Tool Call 的模型回答，以及 `task_status=completed` 的 `done`；最终回答还必须包含 Tool 返回的位置和验证码，且 Tool 只能执行一次。增强版让 Tool 改变内存环境状态，并连接 Observation Provider、post-execution evidence 和确定性 Evaluator，从而验证下一轮 Observation 刷新及 `success` 退出码。完成单次调试后连续运行 10 次，记录 Tool 选择正确率、参数合法率、结果引用正确率、任务完成率和平均轮次。

## References

- `harness/models/client.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/core.py`
- `harness/tools/registry.py`
- `harness/evaluation/`
- `harness/observability/`

## Next Steps

- 确定模型 Provider 后，可实现验证脚本、配置和自动验收断言。

---

Doc-ID: QA-2026-08-22-007
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问 hysteria-client systemd 服务是否启动、如何启动及启动效果
Activated-Skills: qa-basic

## Summary

- `hysteria-client.service` 当前为 `active (running)`，自 2026-08-22 16:26:56 CST 起运行。
- 服务当前为 `disabled`，重启电脑后不会自动启动。
- 客户端已经连接 `38.180.136.77:443`，并启用了 UDP。
- 本机 HTTP 代理监听 `127.0.0.1:7890`，SOCKS5 代理监听 `127.0.0.1:1080`。
- 通过 HTTP 代理访问 `https://www.google.com/generate_204` 实测返回 HTTP 204，代理链路可用。
- 启动服务本身不会自动让所有应用走代理，应用或系统仍需显式配置代理地址。

## Assumptions

- `/etc/hysteria/client.yaml` 中的服务器、认证和 TLS 配置符合用户预期。

## Open Questions

- None

## Question

`/etc/systemd/system/hysteria-client.service` 是否已经启动，如何启动，启动后有什么效果？

## Answer

服务已经启动并正常运行，主进程为 `/usr/local/bin/hysteria client -c /etc/hysteria/client.yaml`。当前日志表明远端连接成功，本机程序可通过 HTTP 代理 `127.0.0.1:7890` 或 SOCKS5 代理 `127.0.0.1:1080` 使用 Hysteria 隧道访问网络；实际 HTTP 代理请求已成功返回 204。服务配置了 `Restart=always`，进程异常退出后 systemd 会在 3 秒后重启；但目前未启用开机自启。可用 `sudo systemctl start hysteria-client` 手动启动，或用 `sudo systemctl enable --now hysteria-client` 同时立即启动并设置开机自启。

## References

- `/etc/systemd/system/hysteria-client.service`
- `systemctl status hysteria-client.service`
- `journalctl -u hysteria-client.service`

## Next Steps

- 需要开机自动运行时，执行 `sudo systemctl enable hysteria-client`。

---

Doc-ID: QA-2026-08-22-008
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问如何开启 hysteria-client 开机自动启动
Activated-Skills: qa-basic

## Summary

- 使用 `sudo systemctl enable --now hysteria-client` 开启开机自启并确保服务立即运行。
- 使用 `systemctl is-enabled hysteria-client` 验证开机自启状态。
- 使用 `systemctl is-active hysteria-client` 验证当前运行状态。

## Assumptions

- 服务单元 `/etc/systemd/system/hysteria-client.service` 已存在且配置有效。

## Open Questions

- None

## Question

如何开启 `hysteria-client` 开机自动启动？

## Answer

执行 `sudo systemctl enable --now hysteria-client`。其中 `enable` 创建开机启动链接，`--now` 同时启动当前服务；成功后，`systemctl is-enabled hysteria-client` 应输出 `enabled`，`systemctl is-active hysteria-client` 应输出 `active`。

## References

- `/etc/systemd/system/hysteria-client.service`
- `systemctl enable --now hysteria-client`

## Next Steps

- 执行验证命令确认状态为 `enabled` 和 `active`。

---

Doc-ID: QA-2026-08-22-009
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户询问上上级目录 alice_ws 工作空间中集成了哪些功能
Activated-Skills: qa-basic

## Summary

- `alice_ws` 主体是一个基于 PocketFlow 的具身机器人上层任务规划与执行系统。
- 主链路包含自然语言到 TaskDAG、SkillDAG、参数绑定、冲突/安全检查和 Skill 执行反馈循环。
- 已集成 YAML 知识库、Qwen/OpenAI-compatible LLM 客户端、ROS2 仿真通信和真机三端口 HTTP 通信。
- 配套能力包括事件日志、SSE/JSONL 观测、React 工作流可视化、场景仿真和契约/集成测试。
- 三端口通信、severity 重规划、Monitor Flow 等模块已有代码或演示，但部分尚未接入正式运行入口。

## Assumptions

- “集成的功能”指工作空间中已有实现的运行时、通信、观测与测试能力，不把 PocketFlow 自带的所有 cookbook 示例都视为 alice_ws 业务功能。

## Open Questions

- None

## Question

上上级目录下的 `alice_ws` 工作空间中集成了哪些功能？

## Answer

`alice_ws` 已集成一条从用户自然语言指令到机器人执行的分层链路：L0 使用 Qwen 或回退规则生成 TaskDAG，L1 做实体/意图处理、按模板构建 SkillDAG 并从 YAML 知识库绑定位置、物体、抓取策略、语音和 VLM 参数，L2 做冲突与安全分支，L3 负责调度、执行、反馈、重试/替换/跳过，L4 提供快照、残留状态清理和重规划拼接。现有模板覆盖交付、搬运、关灯、回充、通知、待命、盘点、引导和巡检，原子 Skill 包括导航、精确定位、抓取、语音、放置、关灯、回充、扫描、等待和验证。系统同时提供 ROS2 内存仿真总线、真机 HTTP 三端口、JSON 落盘、仿真机器人、干跑/交互/服务模式、事件日志、SSE 推送和 ReactFlow 监控页面，并配有超市世界、加速时钟、脚本事件源、契约验证和多层集成测试。需要注意：正式 `main_flow` 未接入 `ResourceConflictDetector`、`MonitorFlow` 和 HTTP `TaskReplanner`；部分安全/澄清/L4 逻辑仍标注为 stub，且 `run_real.py` 仍使用旧轮询参数，与已改为“下发后由机器人主动推送反馈”的 `HttpDispatchClient` 存在版本不一致，因此真机闭环不宜视为已经完全跑通。

## References

- `/home/hhs/workspace/projects/alice_ws/brain/flows/main_flow.py`
- `/home/hhs/workspace/projects/alice_ws/brain/config/skill_templates.py`
- `/home/hhs/workspace/projects/alice_ws/brain/knowledge/query_impl.py`
- `/home/hhs/workspace/projects/alice_ws/brain/interfaces/ros2_comm/http_client.py`
- `/home/hhs/workspace/projects/alice_ws/brain/interfaces/ros2_comm/http_server.py`
- `/home/hhs/workspace/projects/alice_ws/brain/app/run_sim.py`
- `/home/hhs/workspace/projects/alice_ws/ui/src/App.tsx`
- `/home/hhs/workspace/projects/alice_ws/tests/scenarios/TEST_REPORT.md`

## Next Steps

- 如需复用到 Thea，可进一步按“可直接迁移 / 需重构 / 仅参考”对 `alice_ws` 各模块做映射。

---

Doc-ID: QA-2026-08-22-010
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户提供第二级 Qwen 验收与依赖安装输出并请求判断下一步
Activated-Skills: qa-basic

## Summary

- `harness[openai]` 已成功安装，当前 OpenAI SDK 版本为 `2.54.0`。
- 真实 Qwen 验收完成两轮模型决策、一次 Tool Call、一次成功 Tool Result，并通过自动断言。
- 本次真实验收显式读取了外部 `.env`，尚需用 Thea 默认 `.env` 再运行一次确认运行时解耦。

## Assumptions

- 用户粘贴的两段输出均来自当前 Thea 工作区和 `.venv`。

## Open Questions

- None

## Question

如何判断粘贴的安装和真实 Qwen 验收输出，下一步做什么？

## Answer

安装和真实 Agentic Loop 均已通过。下一步应删除命令中的 `--env ../../alice_ws/.env`，直接运行 `scripts/validate_level2_qwen.py --runs 1`；若仍得到 `Summary: 1/1 passed`，即可证明 Thea 根目录 `.env` 独立生效。

## References

- `scripts/validate_level2_qwen.py`
- `docs/level2-qwen-validation.md`

## Next Steps

- 使用 Thea 默认 `.env` 完成一次独立 smoke test。

---

Doc-ID: QA-2026-08-23-012
Doc-Type: qa
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户询问 RoboTwin 原生仿真验证后应继续测试当前环境还是接入 Thea
Activated-Skills: qa-basic

## Summary

- 当前 RoboTwin 原生 XPolicyLab 评测已经完整运行到结束，并生成 `_result.txt` 与 `episode0.mp4`。
- 结果文件为 `0.0`；原因是 `demo_policy` 是零动作 smoke policy，不代表仿真器或 WebSocket 链路失败。
- 不建议继续重复运行同一个 `demo_policy`；下一步应进入 Thea 的真实 RoboTwin Episode 接入。
- Thea 接入仍需单独验证真实环境构造、RGB Observation 投影、primitive policy 和 Harness Agentic Loop。

## Assumptions

- `RoboTwin/eval_result/pick_dual_bottles/demo_policy/demo_clean/smoke/2026-08-23_15-31-52_551025/_result.txt` 是本次用户运行产生的结果。

## Open Questions

- Thea 中使用的真实 primitive policy 是直接实例化模型，还是通过已启动的 XPolicyLab policy server 调用。

## Question

RoboTwin 原生仿真已经跑通后，下一步应继续测试当前环境，还是接入 Thea 做完整尝试？

## Answer

当前环境只需保留已有结果作为基线，不需要继续重复零动作评测。应按分阶段方式接入 Thea：先用真实 RoboTwin `task_env` 构造 `RoboTwinEpisode`，用 `project_robotwin_observation` 发布相机图像，再用一个确定性的 primitive policy 跑通 `reset -> observe -> tool -> step -> evaluator -> close`；随后再替换为真实 XPolicyLab policy 或其他能产生有效 `qpos`/`ee`/`delta_ee` 动作的策略，最后再接入真实模型和 Lark/CLI。Thea 仿真适配器已经规定了 `setup_demo/get_obs/take_action/check_success` 边界，但仓库现有测试使用 Fake RoboTwin，不能代替这次真实环境验证。

## Context

本次原生评测已生成 `episode0.mp4` 和 `_result.txt`，后者记录成功率 `0.0`。RoboTwin 原生脚本的有效性边界是 `setup_demo`、策略观测/动作循环、`eval_success` 或 `step_lim`、以及 `close_env`；Thea 则通过 `RoboTwinEpisode` 和 `SimulationRuntime` 重新编排这些边界。

## References

- `RoboTwin/eval_result/pick_dual_bottles/demo_policy/demo_clean/smoke/2026-08-23_15-31-52_551025/_result.txt`
- `RoboTwin/scripts/eval_policy_xpolicylab.py`
- `simulation/thea_simulation/adapters/robotwin.py`
- `simulation/thea_simulation/runtime.py`
- `simulation/README.md`

## Next Steps

- 创建 Thea 的 RoboTwin composition module/factory，先接确定性 primitive policy 做真实 `reset-observe-step-close`。
- 再接真实策略服务或模型，并用多 episode 统计成功率。

---

Doc-ID: QA-2026-08-23-013
Doc-Type: qa
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户要求核对 Thea 官方仓库的 RoboTwin 接入方式
Activated-Skills: qa-basic

## Summary

- 本地仓库远程地址为 `https://github.com/EIT-HAI/Thea.git`，当前 `HEAD` 与 `origin/main` 一致。
- GitHub 官方 `main` 的 `simulation/README.md` 与本地文件 SHA-256 完全一致。
- 官方 `simulation/thea_simulation/adapters/robotwin.py` 与本地文件 SHA-256 完全一致。
- 前面建议的 `RoboTwinEpisode -> SimulationRuntime -> primitive policy -> Harness factory` 流程就是官方流程。
- XPolicyLab WebSocket 不是 Thea 官方强制接口，只能作为 primitive policy 的一种实现方式。

## Assumptions

- 官方内容以 GitHub `EIT-HAI/Thea` 的 `main` 分支为准。

## Open Questions

- Thea 中最终采用本地策略模型，还是把 XPolicyLab WebSocket 封装成 primitive policy，由后续实现决定。

## Question

Thea 官方仓库接入 RoboTwin 是否按照前面描述的方法进行？

## Answer

确认。官方 README 要求先安装 RoboTwin 2.0，再通过一个可导入的 Harness factory 连接一个 RoboTwin episode 及其 primitive policies，然后使用 `./run.sh --mode simulation --check/运行` 启动。官方 simulation guide 明确使用 `RoboTwinEpisode` 包装 `setup_demo/get_obs/take_action/check_success`，用 `SimulationRuntime` 注册 policy-backed primitive Tools、投影 Observation、保存执行证据并接入 `SimulationTaskEvaluator`，最后把 runtime、model、registry 和 evaluator 组合进 Harness。这个流程与当前仓库代码和前面的接入建议一致；但官方没有要求通过 XPolicyLab WebSocket，XPolicyLab 应被视为可选策略后端，而不是 Thea 的 episode 接口。

## References

- https://github.com/EIT-HAI/Thea
- https://raw.githubusercontent.com/EIT-HAI/Thea/main/README.md
- https://raw.githubusercontent.com/EIT-HAI/Thea/main/simulation/README.md
- `simulation/thea_simulation/adapters/robotwin.py`
- `simulation/thea_simulation/runtime.py`
- `README.md:70-89`
- `simulation/README.md:110-145`
- `simulation/README.md:147-229`

## Next Steps

- 按官方流程实现实际的 `build_episode()`、primitive policy 和 `my_runtime.sim:create_harness`。
- 若复用 XPolicyLab，单独写 policy bridge，把 `update_obs/get_action` 和动作格式转换封装在 primitive policy 内。

---

Doc-ID: QA-2026-08-22-011
Doc-Type: qa
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户确认使用 Thea 默认 `.env` 的第二级 Qwen 验收已通过
Activated-Skills: qa-basic

## Summary

- Thea 自有 `.env` 已能独立完成真实 Qwen 请求。
- Agentic Loop、Tool Calling、Tool Result 回写与两轮终止验收均通过。
- 第二级模型接入不再依赖其他工作区的代码、环境或配置文件路径。

## Assumptions

- “passed”指不带外部 `--env` 参数运行后得到 `Summary: 1/1 passed`。

## Open Questions

- None

## Question

使用 Thea 默认 `.env` 的真实 Qwen 验收已经通过，这说明什么？

## Answer

这说明 Thea 第二级真实模型接入已经完成 smoke test：模型能看到 Tool Schema、生成合法 Tool Call、读取回写的动态 Tool Result，并在第二轮正确结束。Thea 当前使用自己的 `.venv`、`.env` 和原生 `qwen` Provider，运行链路与其他工作区解耦。

## References

- `scripts/validate_level2_qwen.py`
- `docs/level2-qwen-validation.md`

## Next Steps

- 可运行离线 pytest 固化回归，或开始第三级仿真环境接入。

---

Doc-ID: QA-2026-08-23-014
Doc-Type: qa
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户询问 `model_returned_no_tool_call` 的 RoboTwin Standalone 结果是否成功
Activated-Skills: qa-basic

## Summary

- Standalone episode 正常结束，但 RoboTwin 任务没有成功。
- 模型没有调用 `pick_object`，因此没有执行 XPolicyLab 动作。
- `completed=1/1` 表示 runner 完成了一次运行，不等于 `task_success=true`。
- 当前仅证明环境初始化、Observation 到模型和流程收尾链路可用。

## Assumptions

- 日志中没有被省略的 Tool 调用、`actions_executed` 或 evaluator `success` 事件。

## Open Questions

- 四路相机画面中确实没有瓶子，还是模型未能从当前视觉 Observation 中识别到瓶子，需要查看实际相机帧确认。

## Question

日志显示 `task_status=completed` 和 `model_returned_no_tool_call`，是否代表接入成功？

## Answer

只代表本次程序流程正常完成，不代表机器人任务成功。模型明确返回没有看到瓶子并且没有生成 Tool Call，因此 `pick_object`、XPolicyLab policy、RoboTwin action execution 和任务成功条件均未被触发。真正的任务成功应出现 `pick_object` Tool 调用、正数的 `actions_executed`，以及最终 `task_success=true` 或 evaluator `success`。

## Context

`[SUMMARY] completed=1/1` 统计的是 runner 结束的 episode 数，而不是 RoboTwin 成功率。当前结果可作为 Observation/模型链路 smoke test，但不能作为完整 Agentic Loop 的成功验收。

## References

- 用户提供的运行日志：`termination_reason=model_returned_no_tool_call`
- `robotwin_runtime/run.py`
- `robotwin_runtime/factory.py`

## Next Steps

- 先用明确要求调用 `pick_object` 的 instruction 做协议闭环测试，再检查四路相机实际图像是否包含瓶子。

---

Doc-ID: QA-2026-08-23-015
Doc-Type: qa
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户要求分析 RoboTwin Standalone 上一次运行的超长终端输出
Activated-Skills: qa-basic

## Summary

- 超长输出来自 Observation 事件中的四路 PNG base64，而不是异常堆栈或无限循环。
- `robotwin_runtime/run.py` 当前对每个 Harness event 直接执行 `json.dumps()`，图片字符串没有被摘要化。
- 日志中的单个 Observation 模型上下文标记为约 `283417` 字符；附件本身约 `123139` 字节，并包含超过十万字符的单行。
- 上一次运行在第一轮正常结束，但模型没有调用 `pick_object`，所以没有执行策略动作。
- 从附件恢复的 `left_camera` 图像中可以清楚看到一瓶可乐，模型的“看不到瓶子”判断与画面不一致。

## Assumptions

- 用户粘贴的附件是该次 Standalone runner 的连续终端输出，开头可能因粘贴长度限制被截断。

## Open Questions

- 当前 `qwen3-max` 是否实际消费了 OpenAI-compatible 请求中的视觉块，还是只依据相机 caption 和空 Scene Graph 作答，需要单独做视觉能力验证。

## Question

为什么上一次终端输出特别多，运行过程中具体发生了什么？

## Answer

runner 将 Harness 的原始 Observation event 整体序列化到 stdout，其中 `visual_outputs` 包含 `data:image/png;base64,...`，所以四张相机图被作为长文本打印。环境和模型调用本身没有出现 Traceback；模型收到了四路视觉 Observation 的上下文，但返回 `tool_call_count=0`，随后以 `model_returned_no_tool_call` 结束。至少一张恢复出的相机图明确包含瓶子，因此本次失败不是“场景中没有瓶子”，而是视觉判断或模型视觉能力链路尚未验证。

## Context

`context_compaction` event 已经把后续快照中的图片改成 `char_count/data_char_count/sha256` 摘要，但更早的原始 Observation event 仍携带完整 base64。`Scene Graph Brief objects=0` 表示当前集成没有向 Thea Scene Graph 填充对象，并不能否定相机画面中的物体。

## References

- 用户提供的终端输出附件
- `robotwin_runtime/run.py:203-212`
- `harness/context/snapshots.py:290-344`
- `configs/robotwin_standalone.yaml:4-6`

## Next Steps

- runner 终端输出应改为事件摘要，隐藏图片 base64，同时保留 Tool Call、动作数、evaluator 状态和最终结果。
- 使用明确支持视觉和 Tool Calling 的模型验证同一帧，或先对恢复出的相机图做单独视觉识别测试。

---

Doc-ID: QA-2026-08-23-016
Doc-Type: qa
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户询问压缩终端输出后的 RoboTwin 运行结果和相机图是否可见
Activated-Skills: qa-basic

## Summary

- RoboTwin 环境、XPolicyLab WebSocket 和四路相机采集均已成功初始化。
- 模型第一轮没有调用 `pick_object`，因此没有执行机器人动作，任务未成功。
- 终端输出中的 `data_char_count` 与 `sha256` 是图片摘要，不是模型收到的图片替代品。
- 当前 CLI 不会显示或保存实际相机帧；模型内部仍收到原始 PNG data URL。
- 本次四张图的哈希与上一次完全相同，先前恢复的 `left_camera` 画面中明确有一瓶可乐。

## Assumptions

- 用户使用的是刚修改过的 Standalone runner，未另外启用视频或图像保存功能。

## Open Questions

- `qwen3-max` 是否实际支持并正确处理当前 OpenAI-compatible 视觉输入，尚未通过独立视觉测试确认。

## Question

这次运行结果代表什么，当前能否看到 camera 的实际图片？

## Answer

这次只完成了环境到模型的视觉 Observation smoke test，没有完成机器人任务。日志显示四张 PNG 均已生成并进入 Observation，但模型返回 `tool_call_count=0`，随后以 `model_returned_no_tool_call` 结束。当前终端为了避免 base64 刷屏只输出图片摘要，所以不能直接查看实际帧；需要增加可选的 observation 图片落盘功能，才能在每个 episode 后直接打开四张 PNG。

## Context

四个图片哈希与上一次输出一致：`front_camera=9ff0...`、`head_camera=51e8...`、`left_camera=0cff...`、`right_camera=3019...`。上一次从原始 base64 恢复出的 `left_camera` 图像右侧清楚显示一瓶可乐，因此模型的“没有看到任何瓶子”结论值得单独验证。

## References

- 用户提供的本次 Standalone 日志
- `robotwin_runtime/run.py`
- `simulation/thea_simulation/adapters/robotwin.py`

## Next Steps

- 为 Standalone runner 增加可选的 `--save-observations DIR`，将每次 Observation 的四路 PNG 保存到按 episode/turn 分组的目录。

---

Doc-ID: QA-2026-08-23-017
Doc-Type: qa
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户询问刚才启动的实验具体是什么实验
Activated-Skills: qa-basic

## Summary

- 本次启动的是 `pick_dual_bottles:demo_clean` 的真实 RoboTwin 仿真 episode。
- Thea 将四路相机 Observation 交给 Qwen，并暴露 `pick_object` Tool。
- 外部 XPolicyLab server 使用 `demo_policy`，只用于零动作协议 smoke test。
- 本次 Qwen 没有调用 Tool，所以没有动作送入 RoboTwin，任务没有成功。

## Assumptions

- 所指实验为用户最近一次包含 `tool_call_count=0` 和 `model_returned_no_tool_call` 的运行。

## Open Questions

- None

## Question

刚刚那组实验实际上启动的是一个怎样的实验？

## Answer

它是一个真实 RoboTwin 仿真环境上的 Thea 端到端视觉决策 smoke test：seed `0` 的双臂双瓶任务被初始化，四路相机图送入 Thea/Qwen，模型可以选择调用 `pick_object`，调用后才会通过 XPolicyLab 获取底层动作并在 SAPIEN 中执行。本次模型只给出文字回答，没有调用 Tool，因此实验只验证到环境、相机、Harness 和模型请求链路；没有验证策略动作链路，更没有完成双瓶抓取任务。

## Context

- 任务：`pick_dual_bottles:demo_clean`。
- 机器人：`aloha-agilex` 双臂。
- 策略服务：XPolicyLab `demo_policy` WebSocket server。
- 成功判据：两只瓶子都进入各自目标位置并达到规定高度。

## References

- `README_CN.md`
- `robotwin_runtime/run.py`
- `robotwin_runtime/factory.py`
- `RoboTwin/envs/pick_dual_bottles.py`

## Next Steps

- 使用强制 Tool 指令触发 `pick_object`，可继续验证 XPolicyLab 动作协议和 evaluator；真实任务成功仍需要有效策略。

---

Doc-ID: QA-2026-08-24-001
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户确认所指实验是否为本次 RoboTwin Standalone 日志
Activated-Skills: qa-basic

## Summary

- 是的，所指的正是用户贴出的这组实验。
- RoboTwin、XPolicyLab 连接和四路相机 Observation 已启动成功。
- Qwen 没有调用 `pick_object`，因此机器人动作链路没有运行。
- `completed=1/1` 仅表示 Harness 正常收尾，不表示抓取任务成功。

## Assumptions

- None

## Open Questions

- None

## Question

此前所说的实验是否就是本次贴出的这组运行日志？

## Answer

是。日志中的 `[CONNECTED]` 和 `vision_success=true, n_images=4` 表明策略服务连接、真实 RoboTwin episode 及四路视觉 Observation 已经工作；`tool_call_count=0` 和 `termination_reason=model_returned_no_tool_call` 表明模型只返回文字，没有调用 `pick_object`，所以没有策略动作进入 RoboTwin，也没有完成双瓶任务。

## References

- 用户提供的 RoboTwin Standalone 终端日志
- `README_CN.md`

## Next Steps

- 若要验证动作链路，可改用明确要求调用 `pick_object` 的指令再次运行。

---

Doc-ID: QA-2026-08-24-002
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问为何日志中没有 demo_policy，以及为何没有调用 pick_object
Activated-Skills: qa-basic

## Summary

- `demo_policy` 是 `pick_object` 背后的 XPolicyLab 服务端实现，不是 Qwen 直接可见的 Tool 名称。
- 本次只建立了 WebSocket 连接，没有触发 `update_obs/get_action`。
- Qwen 判断画面中没有瓶子，因此返回澄清文本而非结构化 Tool Call。
- Scene Graph 为空是因为当前部署没有物体检测后端，不能据此认定相机画面确实没有瓶子。

## Assumptions

- XPolicyLab 终端 1 运行的是当前仓库中的 `demo_policy` server。

## Open Questions

- 当前 `qwen3-max` 调用是否实际、正确地解析了四张视觉输入，仍需独立验证。

## Question

为什么日志中没有看到 `demo_policy`，以及为什么没有调用 `pick_object`？

## Answer

Thea 只向 Qwen 暴露语义 Tool `pick_object`；`demo_policy` 位于该 Tool 的后端，只有 Tool 被执行后才会收到 `update_obs` 并运行 `get_action`。本次模型响应明确表示它认为四路画面都没有瓶子，并提出澄清问题，因此返回 `tool_call_count=0`。Harness 随即以 `model_returned_no_tool_call` 正常收尾，后端策略没有推理机会，所以客户端日志中只有 WebSocket 连接成功，没有 demo policy 的观测和动作日志。

## Context

`tools_listed` 中只有 `pick_object` 是符合设计的；`demo_policy` 不应出现在该列表。若调用成功，通常会在 server 终端看到 `[Model] Received observation` 和 `[Model] Generated action`。

## References

- 用户提供的 RoboTwin Standalone 日志
- `robotwin_runtime/factory.py`
- `robotwin_runtime/xpolicylab.py`
- `RoboTwin/XPolicyLab/policy/demo_policy/model.py`

## Next Steps

- 使用明确要求调用 `pick_object` 的指令验证后端策略链路；随后再单独确认所选 Qwen 模型的视觉能力。

---

Doc-ID: QA-2026-08-24-003
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问 Thea 如何判断视觉内容，以及云端是否为 LLM
Activated-Skills: qa-basic

## Summary

- Thea 当前不在本地执行目标检测或图像分类。
- RoboTwin 四路 RGB 帧被编码成 PNG，并作为视觉消息发给云端 Qwen。
- 图像语义、目标是否存在以及是否调用 `pick_object`，由云端多模态 LLM/VLM 判断。
- RoboTwin 最终任务成功不依赖 LLM 自报，而由 `check_success()` 和 evaluator 判断。

## Assumptions

- 当前配置仍使用 `provider=qwen` 和 `model=qwen3-max`。

## Open Questions

- 当前配置的 `qwen3-max` 是否在该 DashScope OpenAI-compatible 接口上完整支持并实际消费视觉 data URL，需要独立视觉请求验证。

## Question

Thea 如何判断视觉内容，云端是否是一个 LLM？

## Answer

RoboTwin 先通过 `get_obs()` 产生各相机 RGB 数组，Thea Simulation adapter 将有效的 `HxWx3` 图像编码为 PNG，并构造 `VisualEvidence`。Harness 把视觉块、任务指令、Tool schema 和 Scene Graph Brief 组成上下文，经 OpenAI-compatible provider 发给云端 Qwen。真正从图中判断物体以及决定调用 Tool 的是云端模型，因此必须使用支持图像的多模态 LLM/VLM；Thea 本身主要承担编排、上下文、Tool 和 evaluator。动作完成后的真实成功状态则直接来自 RoboTwin 环境，而不是让云端模型看图猜测。

## Context

`n_images=4` 只能证明本地生成了四个视觉消息，不能单独证明所选云端模型正确接收并理解了图片。当前 Scene Graph 没有物体检测后端，所以它为空也不能作为“画面没有瓶子”的证据。

## References

- `simulation/thea_simulation/adapters/robotwin.py`
- `harness/models/openai_adapter.py`
- `harness/models/client.py`
- `simulation/thea_simulation/runtime.py`
- `configs/robotwin_standalone.yaml`

## Next Steps

- 使用相同 provider/model 对一张已知含瓶子的静态图片做独立视觉问答，确认接口与模型支持视觉后，再判断 Thea Tool 决策问题。

---

Doc-ID: QA-2026-08-24-004
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问只看 Harness 时，抓取饮料任务会经过哪些步骤
Activated-Skills: qa-basic

## Summary

- Harness 先建立任务作用域，并加载 Tool、记忆、Skill、Embodiment Profile 和系统约束。
- 每轮刷新当前 Observation、Scene Graph 和安全信息，再与任务历史组合成模型上下文。
- 模型只做高层决策，例如选择 `pick_object(target="drink")`，Harness 每轮最多接受一个 Tool Call。
- Tool 参数通过 schema 校验和动作前安全 Hook 后，才调用部署层提供的真实抓取能力。
- 动作后 Evaluator 根据执行证据返回 `process`、`success` 或 `failure`，而不是让模型自行宣布成功。
- Tool Result 和最新观测回写上下文，模型据此继续规划或输出最终答复。
- 任务结束时 Harness 合并任务记忆、释放任务级上下文并发出唯一的 `done` 事件。

## Assumptions

- 机器人部署已经向 Harness 提供 Observation、`pick_object` Tool、动作前安全检查和 Evaluator；低层轨迹与电机控制不属于 Harness。

## Open Questions

- None

## Question

只看 Harness 的部分，Thea 完成“抓取饮料”会经过哪些步骤？

## Answer

Harness 收到“抓取饮料”后，先创建一个 Task，加载当前可用 Tool、记忆、Skill 和机器人能力说明。每个 Turn 开始时，它刷新相机等 Observation、Scene Graph 与安全信息，然后把这些内容连同任务指令和 Tool schema 发给模型。模型若选择 `pick_object(target="drink")`，Harness 只取第一个 Tool Call，校验名称和参数，并运行 pre-execution Hook；通过后才调用部署层提供的抓取函数。抓取函数返回动作结果和 `run_id`，隐藏的 Evaluator 再根据执行后观测判定 `process`、`success` 或 `failure`；对于 `segment_tools`，`process` 会让 Harness 在预算内自动续跑动作段。最终 Tool Result、Evaluator verdict 和新观测进入上下文，模型下一轮决定继续操作还是给用户最终回复。任务结束时 Harness 整理 Task Notes、持久化允许保留的经验、清理临时观测和 Tool Result，并发出 `done`。

## Context

Harness 负责“组织、约束、执行、验证和续航”，但不会凭空完成目标检测、轨迹规划或关节控制；这些必须由 Observation Provider、Tool executor、策略服务和机器人 SDK 提供。若部署只注册一个 `pick_object`，那么定位饮料、接近、抓取和抬起通常都封装在该 Tool 背后的策略里；若注册 `navigate_to`、`locate_object`、`pick_object`、`handover_object` 等多个 Tool，模型就会跨多个 Turn 逐步规划。

## References

- `harness/runtime/core.py`
- `harness/runtime/agentic_loop.py`
- `harness/runtime/execution.py`
- `harness/runtime/action_segments.py`
- `harness/tools/registry.py`
- `harness/evaluation/`

## Next Steps

- 可进一步用事件序列展开这个例子，展示每一步会产生哪些 `user_message`、`observation`、`model_response`、`tool_call`、`tool_result`、`evaluator` 和 `done` 事件。

---

Doc-ID: QA-2026-08-24-005
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问官方复现方法中的模型选型和推荐复现任务
Activated-Skills: qa-basic

## Summary

- 官方安装生成的默认配置使用 Anthropic `claude-sonnet-4-20250514`，并非当前 RoboTwin standalone 使用的 Qwen。
- Harness 对模型保持 provider-neutral，也支持 OpenAI、OpenRouter、Qwen、DeepSeek、Ollama、MiMo、Mock 和自定义 `ModelProtocol`。
- 官方首页展示的代表性实机任务是 `Grab me a water.`，本质是感知、导航、抓取和交付组成的日常长程任务。
- 官方公开仓库没有包含该实机演示的机器人 SDK、策略、感知和 evaluator，因此不能仅克隆仓库就完整复现。
- 官方真正可直接复现的第一步是 Harness-only CLI 模型闭环；仿真复现则要求用户自行安装 LIBERO 或 RoboTwin 并提供 primitive policy 和 Harness factory。
- 仿真文档给出的具体接线示例是 LIBERO `libero_10/task_id=0` 和 RoboTwin `pick_dual_bottles:demo_clean:0`，属于接口示例而非官方成功率基准推荐。

## Assumptions

- “官方”指上游 Thea README、公开配置和公开文档，不把当前工作区新增的 RoboTwin standalone 文件视为上游默认方案。

## Open Questions

- 论文或演示使用的实际实机模型、机器人平台和策略 checkpoint 是否另有未进入公开仓库的发布材料，需要结合论文正文或官方演示说明确认。

## Question

官方提供的复现方法中模型如何选型，官方推荐复现什么任务？

## Answer

官方 Quick Start 和安装脚本复制的 `config.yaml` 都选择 `provider: anthropic`、`model: claude-sonnet-4-20250514`、`max_tokens: 4096`，因此官方基线明显以 Claude Sonnet 4 作为 Agentic Loop 的高层模型。代码并未把 Harness 绑定到 Claude；内置 provider 还支持 OpenAI、OpenRouter、Qwen、DeepSeek、Ollama、MiMo 和 Mock，并允许部署注入自定义 `ModelProtocol`。对于具身任务，模型至少需要稳定的 Tool Calling；涉及相机视觉时还必须选择能够实际消费图像输入的多模态模型。

官方首页用 `Grab me a water.` 作为代表性任务，README 的代码示例用 `Put bottle_1 on desk_1.`，实机移植模板则提供 `navigate_to`、`pick_object` 和 `place_object`，共同表明官方重点是需要多步语义规划和执行验证的日常 pick-and-place 任务。公开仓库本身只发布 Harness、仿真 adapter 和移植模板，机器人 SDK、策略、感知、Scene Graph 和执行后 evaluator 由部署者提供，所以首页实机任务不是开箱即跑的复现包。官方可直接运行的首个验证是 CLI 指令 `Notify the user that the Harness is ready, then explain what ran.`；进入仿真后可以选择 LIBERO 或 RoboTwin，文档分别展示 `libero_10/task_id=0` 和 `pick_dual_bottles:demo_clean:0` 的接法，但没有声明其中某一个是官方统一推荐的 benchmark 任务。

## Context

当前工作区的 `configs/robotwin_standalone.yaml` 使用 `qwen3-max`，这是本地 RoboTwin 接入方案，不是官方 `harness/config.example.yaml` 或安装生成配置的默认模型。同样，当前完整的 `pick_dual_bottles + XPolicyLab` runner 是本地新增部署层；上游 simulation 文档只提供了这一任务的 adapter 构造示例。

## References

- `README.md`
- `harness/config.example.yaml`
- `lark/config.example.yaml`
- `docs/setup/index.md`
- `harness/docs/model-and-tools.md`
- `harness/models/client.py`
- `simulation/README.md`
- `examples/port-template/tools.py`
- `examples/port-template/factory.py`

## Next Steps

- 若目标是忠实复现官方叙事，建议采用 Claude Sonnet 4 加一个可验证的饮料瓶 pick-and-place 任务；若目标是先验证开源代码，应先跑 CLI 闭环，再接一个固定 seed 的 LIBERO/RoboTwin 单任务。

---

Doc-ID: QA-2026-08-24-006
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问 Thea 的决策模型是否必须是 VLM
Activated-Skills: qa-basic

## Summary

- Thea 的 `ModelProtocol` 不强制模型类型必须是 VLM。
- 如果模型需要直接理解相机图片并选择目标或 Tool，就必须使用支持图像输入和 Tool Calling 的 VLM。
- 如果独立感知模块已把图像转换成 Scene Graph、目标 ref 和结构化状态，纯文本 LLM 也可以承担高层决策。
- 最稳健的机器人部署通常采用独立感知加 VLM/LLM 决策的混合方案，并由 Evaluator 独立判断执行结果。

## Assumptions

- “决策模型”指 Harness 的 `ModelProtocol`，不包括低层 VLA、抓取策略或运动控制器。

## Open Questions

- None

## Question

Thea 的决策模型必须是一个 VLM 吗？

## Answer

不必须。Harness 只要求决策模型实现 `ModelProtocol`，能够读取上下文并返回文本或 Tool Call；接口本身没有规定它必须处理图像。如果 Observation 直接包含相机图片，而任务要求模型从图中判断哪一个是饮料、它在哪里以及应该操作什么，那么决策模型必须是支持图像输入和 Tool Calling 的 VLM。反过来，如果独立视觉系统已经把图片处理成 `bottle_1`、类别、位置、关系和可抓取状态，并通过 Scene Graph 或文本 Observation 交给 Harness，那么普通 LLM 就可以只基于结构化信息规划 `navigate_to`、`pick_object` 等 Tool。

## Context

当前 RoboTwin standalone 没有独立目标检测或 Scene Graph 感知后端，四路 RGB 图像直接发送给 Qwen，因此这条具体链路实际要求选择一个视觉能力有效的 VLM。模型能接收图片还不够，还需要稳定支持 Tool Calling。低层动作策略可以是 VLA、视觉策略、传统规划器或机器人 SDK，这与 Harness 决策模型是否为 VLM 是两个独立问题。

## References

- `harness/protocols.py`
- `harness/models/client.py`
- `harness/runtime/core.py`
- `harness/world/scene_graph.py`
- `simulation/thea_simulation/adapters/robotwin.py`

## Next Steps

- 选型时应先决定由谁承担目标识别：若由决策模型承担，选 VLM；若已有可靠感知与 Scene Graph，可优先比较纯 LLM 和 VLM 的规划效果、延迟与成本。

---

Doc-ID: QA-2026-08-24-007
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求给出自行操作的 LIBERO 第一阶段实施步骤
Activated-Skills: qa-basic

## Summary

- 第一阶段目标是固定一个简单 LIBERO 任务和 initial state，使用仿真真值 Scene Graph 与 demonstration 回放跑通完整 Harness 链。
- 环境、原生任务、demonstration、Scene Graph、Scripted Model、Qwen 应按顺序验证，前一步不通过时不要继续叠加后续模块。
- 文本 `qwen3-max` 第一阶段只读取 SceneGraphBrief 和 Tool Definitions，不接收 LIBERO 相机图像。
- LIBERO 和 Thea 必须存在于同一 Python 3.10+ 运行环境；若官方 LIBERO commit 不支持该版本，应先处理兼容性或改为跨进程桥接。
- 任务成功只以 LIBERO `check_success()` 和 Evaluator `success` 为准。

## Assumptions

- 用户自行执行安装和实现操作，当前回复只提供步骤与验收条件。
- 第一阶段不训练新策略，不构建 RGB 感知 Scene Graph，不追求跨 initial state 泛化。

## Open Questions

- 安装后需要根据实际 suite、任务语言和 demonstration 资产确定最终 `suite_name/task_id/initial_state_id`。

## Question

根据 LIBERO + Qwen LLM + 仿真真值 Scene Graph 的方案，第一阶段需要按什么步骤操作？

## Answer

第一阶段应按八个检查点推进：先建立兼容的独立 LIBERO 环境并安装 Thea；随后枚举 suite 和任务，固定一个简单单物体 pick-and-place、initial state 和 seed；先完成原生 `reset/observe/safe-step/close`；再获取匹配的 demonstration 并在不经过 Thea 时回放到 `check_success()`；之后实现读取同一 LIBERO 环境的 `LiberoSceneGraph`，输出稳定语义 ref、对象粗位置、关系和 robot holding；实现一个带状态游标的 demonstration Tool 与 `libero_runtime.factory:create_harness`；先用 Scripted Model 验证 `tool_call -> actions -> evaluator success -> done`；最后换成 `qwen3-max`，只给模型 SceneGraphBrief 和 Tool schema，并用固定任务运行多次。

## Context

`project_libero_observation()` 会发布图像消息，第一阶段不要把 `runtime.observation_provider` 传给文本 Qwen；Harness 可以使用默认空 Observation，Scene Graph 仍会在每次模型调用前刷新。`SimulationRuntime` 继续负责 Tool、动作、`run_id` 和 post-execution evidence。若 demonstration 分块执行，policy 必须保存当前动作 cursor，避免 `segment_tools` 每一段都从第 0 帧重放。

## References

- `simulation/thea_simulation/adapters/libero.py`
- `simulation/thea_simulation/runtime.py`
- `harness/runtime/core.py`
- `harness/world/scene_graph.py`
- `harness/docs/scene-graph.md`
- `simulation/tests/test_simulation.py`

## Next Steps

- 用户完成环境安装和 suite/task 枚举后，保存 commit、Python 版本、任务语言、observation keys、action shape 和 demonstration 路径，再据此确定具体 Scene Graph 字段和 Tool schema。

---

Doc-ID: QA-2026-08-24-008
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求检查上一级目录已有的 LIBERO 与环境能否复用，并说明如何接入 Thea
Activated-Skills: qa-basic

## Summary

- 上一级目录已有官方 LIBERO checkout：`/home/hhs/workspace/projects/lucien_guo_ws/LIBERO`，并包含自定义 BDDL、MimicGen adapter 和 demonstration 数据。
- `libero` 与 `mimicgen` Conda 环境都是 Python 3.8，不能在同一进程中导入当前 Thea；现有 `actioncodec` 环境是 Python 3.10.14，可同时加载 LIBERO、Harness 和 `thea_simulation`。
- 在 `actioncodec` 中已实测成功重置并关闭官方 `libero_object:0:0` 和自定义 bowl-on-plate 场景，均获得双相机 RGB、机器人状态和对象状态。
- `actioncodec` 的 robosuite 导入当前需要设置 `NUMBA_DISABLE_JIT=1`；运行时还应设置 `PYTHONNOUSERSITE=1`、Thea `PYTHONPATH` 和 EGL 变量。
- 第一条完整链路应复用 bowl-on-plate 任务及其 154 条 MimicGen demonstrations，通过仿真真值 Scene Graph 向文本 Qwen 提供结构化状态。
- `actioncodec` 当前加载的是其 `site-packages` 中的 LIBERO 代码；checkout 新增的 `green_coffee_mug` 类未被加载，因此 red-cup-on-plate 自定义任务暂不能直接在该环境运行。
- `actioncodec` 当前未安装 Qwen OpenAI-compatible 客户端依赖 `openai`；仿真层可直接运行，Qwen 同进程调用前仍需安装 `harness[openai]` 或采用独立模型服务。

## Assumptions

- 当前只做环境与资产复用诊断，不安装依赖、不改 Conda 环境、不修改 LIBERO checkout。
- 第一阶段允许 Scene Graph 读取 LIBERO 仿真真值，不要求先实现 RGB 感知。

## Open Questions

- 需要实现后再验证选定 demonstration 的精确初始 state、动作回放和 `check_success()` 是否与当前 robosuite 1.4.0 完全一致。

## Question

上一级目录是否已有可直接复用的 LIBERO 与环境，若可复用，应该如何接入 Thea？

## Answer

可以复用，推荐由 `/home/hhs/miniconda3/envs/actioncodec/bin/python` 启动 Thea 和 LIBERO 的同一进程。官方 suite 可直接使用 `LiberoEpisode.from_suite()`；自定义 bowl-on-plate 任务应根据 BDDL 创建 `OffScreenRenderEnv`，再传入 `LiberoEpisode`。在同一个 episode 上构建 `SimulationRuntime`、读取仿真对象与机器人状态的 `LiberoSceneGraph`、demonstration action-chunk Tool 和 `SimulationTaskEvaluator`。文本 Qwen 只读取 `SceneGraphBrief` 与 Tool schema，不传 `runtime.observation_provider` 发布的 RGB 图像。

## Context

已验证 `actioncodec` 内 Python 3.10.14、LIBERO 0.1.1、robosuite 1.4.0、MuJoCo 3.2.3 和 BDDL 1.0.1 可协同工作。LIBERO 的 bddl/assets 路径配置指向上一级 checkout，但导入的 Python 包仍来自 `actioncodec` 的 `site-packages`。自定义任务文件为 `custom_libero_tasks/bddl_files/LIBERO_Kitchen_Bowl_On_Plate.bddl`，可复用 demonstration 为 `mimic_logs/mimicgen-20260729-204355/generation/libero_bowl_on_plate_smoke/demo.hdf5`，其中有 154 条 demo。red-cup-on-plate 依赖 checkout 新增的 `green_coffee_mug` 注册，当前实测会报 `KeyError`。该环境没有安装 `openai`，因此还不能直接调用 Harness 的 Qwen backend。LIBERO checkout 存在用户修改和未跟踪资产，应原样保留。

## References

- `simulation/thea_simulation/adapters/libero.py`
- `simulation/thea_simulation/runtime.py`
- `harness/protocols.py`
- `harness/runtime/core.py`
- `harness/world/scene_graph.py`
- `../LIBERO/custom_libero_tasks/bddl_files/LIBERO_Kitchen_Bowl_On_Plate.bddl`
- `../LIBERO/mimic_logs/mimicgen-20260729-204355/generation/libero_bowl_on_plate_smoke/demo.hdf5`

## Next Steps

- 新建部署层 `libero_runtime`，依次完成自定义 episode factory、真值 Scene Graph、demo action-chunk Tool、Scripted Model 闭环和 Qwen 文本决策验证。

---

Doc-ID: QA-2026-08-24-009
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问是否可以使用 Thea 自身环境准备 LIBERO 集成
Activated-Skills: qa-basic

## Summary

- 仓库没有名为 `Thea` 的 Conda 环境，但存在项目本地 `.venv`，它就是当前 Thea 的隔离运行环境。
- `.venv` 使用 Python 3.10.19，已 editable 安装 `thea-harness` 和 `thea-simulation`，并已有 `openai 2.54.0`，适合直接调用 Qwen。
- `.venv` 当前没有 LIBERO、robosuite、MuJoCo、BDDL、NumPy、OpenCV 和 HDF5 依赖，因此尚不能运行 LIBERO。
- 推荐在 `.venv` 中补充最小 LIBERO 运行依赖和上一级 checkout，而不是安装 LIBERO 完整训练 requirements。
- 当前 `.venv` 的 `pip check` 还报告 `generate-parameter-library-py` 缺少 `jinja2` 与 `typeguard`，正式安装前应一并修复并记录 freeze。

## Assumptions

- “Thea 环境”指仓库根目录 `/home/hhs/workspace/projects/lucien_guo_ws/Thea/.venv`。
- 当前阶段只需要场景 reset、真值 Scene Graph、demonstration 回放与 Qwen 决策，不需要 LIBERO lifelong training。

## Open Questions

- None

## Question

LIBERO 是否可以安装并运行在 Thea 自己的环境中？

## Answer

可以，并且对当前目标比复用 `actioncodec` 更合适。Thea `.venv` 已经满足 Python 版本并包含 Harness、Simulation 和 Qwen 客户端，只需增加最小仿真依赖、以 editable 方式接入上一级 LIBERO checkout，以及接入现有 MimicGen adapter。这样 Qwen、Scene Graph、SimulationRuntime 和 LIBERO 可以在同一个 Python 进程中运行，同时能直接加载 checkout 中新增的自定义对象代码。

## Context

不建议直接执行 `pip install -r ../LIBERO/requirements.txt`，因为其中包含 NumPy 1.22.4、Transformers 4.21.1、WandB、旧 Robomimic 等面向完整训练流程的固定版本，会扩大依赖面并增加冲突风险。应先修复当前 `.venv` 的两个缺失依赖，再安装经过 smoke test 所需的 LIBERO 最小运行集合。

## References

- `.venv/pyvenv.cfg`
- `harness/pyproject.toml`
- `simulation/pyproject.toml`
- `../LIBERO/requirements.txt`
- `../LIBERO/setup.py`

## Next Steps

- 保存 `.venv` 当前 package freeze，修复已有 `pip check` 问题，安装最小 LIBERO runtime，并依次验证 import、官方 suite reset 和自定义 bowl-on-plate reset。
Doc-ID: QA-2026-08-24-001
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问当前距离 Thea 框架完整接入 LIBERO 还缺少哪些工作
Activated-Skills: qa-basic

## Summary

- LIBERO 环境、Thea adapter、自定义场景和官方 suite smoke 已经通过。
- 主要缺口不再是仿真安装，而是 scene graph、决策工具、低层动作执行器和完整运行入口的串联。
- Qwen LLM 适合负责高层技能决策，连续 7 维机器人动作应由独立 controller/policy 产生。
- 第一阶段应以一个固定任务打通 reset、感知、决策、执行、成功判定和日志闭环。

## Assumptions

- 当前 Qwen 是文本 LLM，主要消费 scene graph，而不是直接读取 RGB 图像。
- 首个闭环任务会从已验证的 bowl/cup on plate 场景中选择一个。

## Open Questions

- 首个闭环是采用 scripted controller，还是接入已有 imitation/VLA policy 负责低层动作？

## Next Steps

- 明确首个任务和低层 controller 后，设计最小运行入口与 scene graph schema。

## Question

根据当前进展，距离 Thea 框架完整接入 LIBERO 还有哪些事情要做？

## Answer

当前已经完成“环境和仿真边界”，剩余工作集中在端到端任务闭环：为 LIBERO observation 构造 scene graph；把 scene graph 和任务指令交给 Qwen；定义 Qwen 可调用的高层技能工具；将技能参数交给能够产生 LIBERO 7 维连续动作的 controller/policy；建立 episode runner 反复执行 observe、decide、act、check_success；最后补充任务配置、超时/失败处理、轨迹日志和多 seed 成功率评测。

## Context

Thea 已有 `LiberoEpisode`、视觉投影和 Harness 边界，但尚未证明文本 Qwen 能通过 scene graph 与低层动作策略协作完成一个真实 LIBERO manipulation task。

## References

- `simulation/thea_simulation/adapters/libero.py`
- `docs/implementation-report.md`

---
---

Doc-ID: QA-2026-08-24-901
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户询问 LIBERO Standalone 所需 API key 是否可以复用 RoboTwin 环境配置
Activated-Skills: qa-basic

## Summary

- `DASHSCOPE_API_KEY` 是阿里云百炼 DashScope 的 Qwen API key。
- RoboTwin 与 LIBERO Standalone 使用同一个 Qwen provider 和同一个环境变量名，因此可以复用。
- 是否自动生效取决于密钥是写在 Thea 根目录 `.env`，还是只存在于某个 conda shell 的临时环境变量中。

## Assumptions

- RoboTwin 配置使用当前仓库的 Qwen provider，而不是另一套私有代理认证方式。

## Open Questions

- None

## Next Steps

- 运行 LIBERO `--check` 后，在同一密钥环境中执行一个正式 episode。

## Question

这个 API key 是什么，是否可以使用 RoboTwin 环境中已经配置好的 API key？

## Answer

它是 DashScope 的 Qwen API key。只要 RoboTwin 使用的也是 `DASHSCOPE_API_KEY`，就可以直接复用；Thea 的两个 Standalone 配置并不要求不同密钥。

如果密钥位于 Thea 根目录 `.env`，LIBERO runner 会自动加载。如果密钥只通过 conda activation 或当前终端的 `export` 设置，则需要在相同 shell 中运行 `.venv/bin/python-libero`，或将变量安全地写入 Thea `.env`。

## References

- `configs/libero_standalone.yaml`
- `configs/robotwin_standalone.yaml`
- `libero_runtime/run.py`
- `robotwin_runtime/run.py`
---

Doc-ID: QA-2026-08-24-903
Doc-Type: qa
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求解释 Thea + LIBERO Standalone 成功运行输出并确认是否可查看仿真画面
Activated-Skills: qa-basic

## Summary

- 输出证明 Qwen、Harness、动作真值 replay、LIBERO native success、Evaluator 和 Scene Graph 更新完整闭环成功。
- `actions_executed=479` 表示 497 步轨迹在第 479 步已满足 LIBERO 原生目标，因此提前停止。
- `observation available=false` 仅表示没有发布 RGB 或 base-clearance Observation，不表示仿真环境未创建。
- 当前 deployment 为 headless/text-only，不能从该命令直接看到画面，但可通过后续启用 viewer 或 offscreen 视频观察。

## Assumptions

- 用户询问的是当前 `libero_runtime.run` 的真实运行画面，而不是单独使用 LIBERO 官方可视化脚本。

## Open Questions

- 希望实时 GUI 观看，还是生成 MP4 后回放？

## Next Steps

- 根据展示方式选择 viewer 或 offscreen video，且继续保持 Qwen 输入为 text-only。

## Question

这段输出代表什么，是否可以在仿真环境中看到动作执行？

## Answer

运行已经成功完成固定任务：Qwen 调用唯一动作工具，LIBERO 在第 479 个动作后报告任务成功，Evaluator 确认 success，Scene Graph 写入 bowl `on` plate，模型第二轮结束任务。当前环境构造关闭 renderer 和 camera observation，因此命令行不会显示画面；可以增加独立的 GUI viewer 或离屏视频录制，而不必把 RGB 发送给 Qwen。

## References

- `libero_runtime/episode.py`
- `libero_runtime/factory.py`
- `libero_runtime/run.py`
- `configs/libero_standalone.yaml`
