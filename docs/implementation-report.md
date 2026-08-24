Doc-ID: IMPL-2026-08-22-001
Doc-Type: implementation
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户要求安装最低成本 simulation 测试环境并说明运行方式
Activated-Skills: code-agent-core

## TL;DR

本文件包含历史环境准备记录和 2026-08-23 的 RoboTwin Standalone 接入记录；最新条目已完成部署包、CLI、协议桥接、参数说明及离线测试。

## Summary

- 使用系统 Python 3.10.19 创建仓库本地 `.venv`。
- 以 editable 模式安装 `./harness[test]` 和 `./simulation[test]`。
- 安装 `pytest 9.1.1` 及 Harness 的通用运行依赖。
- 未安装 RoboTwin、LIBERO、物理引擎、GPU/CUDA、模型 SDK 或模型权重。
- RoboTwin Fake Agentic Loop 单测和完整 simulation 测试集均通过。

## Assumptions

- 最低成本测试指 `test_robotwin_adapter_runs_through_the_agentic_loop`，不包含真实 RoboTwin 任务运行。

## Open Questions

- None

## Plan Summary

1. 创建隔离虚拟环境。
2. 安装本地 Harness、Simulation 和测试依赖。
3. 检查依赖完整性并隔离外部 ROS Python 路径。
4. 运行目标测试和完整 simulation 测试集。

## Changes

- 创建 `.venv` 作为仓库本地运行环境。
- 新增本实施报告；未修改业务代码和测试代码。

## Tests Run

- `env -u PYTHONPATH .venv/bin/python -m pip check`：通过，未发现损坏依赖。
- `env -u PYTHONPATH .venv/bin/python -m pytest -q simulation/tests/test_simulation.py::test_robotwin_adapter_runs_through_the_agentic_loop`：`1 passed in 0.04s`。
- `env -u PYTHONPATH .venv/bin/python -m pytest -q simulation/tests`：`8 passed in 0.04s`。

## Risks and Rollback Notes

- 当前 shell 注入了 ROS Humble 的 `PYTHONPATH`，会让虚拟环境看到 `/opt/ros/humble` 中不完整的包；运行最低测试时使用 `env -u PYTHONPATH` 可保持隔离。
- 本次仅验证协议替身和真实 Thea 编排路径，不验证实际 RoboTwin 安装、任务资产、物理仿真或动作策略。
- `.venv` 可随时删除后按相同安装命令重建；业务源码不受影响。

## Follow-ups

- 真实 RoboTwin 集成需要单独准备 RoboTwin、任务 YAML 和资产、primitive policy、模型配置以及 Harness Factory。

---

Doc-ID: IMPL-2026-08-22-002
Doc-Type: implementation
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: unverified
Source: 用户要求逐步实现第二级真实模型接入，并由用户自行运行命令
Activated-Skills: code-agent-core, parameter-sanity

## Summary

- 新增真实 Qwen -> Thea -> 确定性 Tool -> Tool Result 回写 -> Qwen 完成的二级验收脚本。
- 每次执行动态生成模型事先不可见的验证码，并自动检查模型最终回答是否来自 Tool Result。
- 新增不访问网络的脚本验收测试、逐步运行文档和参数规格。
- 按用户要求未运行安装、测试或模型 API 命令。

## Assumptions

- Alice `.env` 仍使用 `DASHSCOPE_API_KEY`、`QWEN_MODEL` 和 `QWEN_BASE_URL`。
- 第二级定义为真实模型 Agentic Loop 验证，不包含物理仿真或 GPU 策略。

## Changes

- `scripts/validate_level2_qwen.py`：真实 Qwen 闭环与自动验收入口。
- `harness/tests/test_level2_qwen_validation.py`：离线验收逻辑测试。
- `docs/level2-qwen-validation.md`：用户自行执行的分步说明。
- `docs/parameter-spec.md`：默认参数、范围、成本和通过标准。

## Tests Run

- 未运行。用户明确要求由其自行运行所有命令。

## Risks and Rollback Notes

- 文件尚未经过本机语法、格式、离线测试或真实 API 验证。
- 真实调用通常每次验收消耗两次模型请求；`--runs 10` 应在单次通过后再使用。
- 删除上述新增文件并移除本报告条目即可回滚；未修改 Harness 核心运行代码。

---

Doc-ID: IMPL-2026-08-22-003
Doc-Type: implementation
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: review
Source: 用户要求将第二级 Qwen 验证与其他工作区完全解耦
Activated-Skills: code-agent-core

## Summary

- 第二级验证默认只读取 Thea 仓库根目录自己的 `.env`。
- Thea 的 `.env.example` 现在声明 Qwen 模型与 DashScope API 根地址。
- 运行文档不再引用外部工作区路径，所有安装和验证均在 Thea `.venv` 中完成。
- 验证脚本仍使用 Thea 原生 `qwen` Provider，不引入新的运行时依赖边界。

## Assumptions

- 用户会在 Thea 根目录 `.env` 中自行填写有效的 `DASHSCOPE_API_KEY`。
- 历史 QA 和可行性文档中对其他工作区的分析属于记录，不参与运行时解析。

## Open Questions

- None

## Plan Summary

1. 将默认 dotenv 路径锚定到 Thea 仓库根目录。
2. 在本仓库环境模板中声明 Qwen 配置。
3. 清理当前验证代码、测试名、参数说明和操作文档中的外部工作区依赖。
4. 保留用户自行执行的离线与真实 API 验证步骤。

## Changes

- `scripts/validate_level2_qwen.py`：默认读取仓库根目录 `.env`，移除外部工作区描述。
- `.env.example`：新增 `QWEN_MODEL` 和 `QWEN_BASE_URL` 默认配置。
- `harness/tests/test_level2_qwen_validation.py`：测试名改为通用 endpoint 语义。
- `docs/level2-qwen-validation.md`：改为完全仓库内的五步验证流程。
- `docs/parameter-spec.md`：模型参数依据改为 Thea 自有配置。

## Tests Run

- 未运行。用户明确要求由其自行运行所有命令。

## Risks and Rollback Notes

- 本次修改尚未执行语法检查、离线测试或真实 Qwen 调用。
- `.env.example` 不包含有效凭据；缺少本地 `.env` 时真实验证会以退出码 `2` 结束。
- 回滚以上小范围文件改动即可恢复；Harness 核心代码未改变。

## Follow-ups

- 按 `docs/level2-qwen-validation.md` 依次完成环境配置、离线测试和单次真实 smoke test。

---

Doc-ID: IMPL-2026-08-22-004
Doc-Type: implementation
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: final
Source: 用户要求将现有 DashScope 密钥填写到 Thea 自有配置
Activated-Skills: code-agent-core

## Summary

- 基于 Thea 的 `.env.example` 创建了仓库根目录 `.env`。
- 仅从现有配置迁移 `DASHSCOPE_API_KEY`，没有迁移代理、超时或其他工作区变量。
- Thea 自己管理 `QWEN_MODEL=qwen3-max` 和标准 DashScope `/v1` 根地址。
- 通过不联网检查确认三个必需配置均存在，且未输出密钥。

## Assumptions

- 现有 DashScope Key 仍然有效，并允许调用 `qwen3-max`。

## Open Questions

- None

## Plan Summary

1. 从 Thea 环境模板创建本地 `.env`。
2. 在内存中读取现有 Key 并写入 Thea `.env`。
3. 仅检查必需字段存在性，不进行模型调用。

## Changes

- `.env`：新增本地 Thea Qwen 配置；该文件已被 `.gitignore` 忽略。

## Tests Run

- dotenv 完整性检查：通过，输出 `THEA_QWEN_CONFIG_OK`。
- 未运行模型 API 或 Agentic Loop 测试。

## Risks and Rollback Notes

- 配置存在不等于 API Key 当前有效；只有真实请求才能验证权限、余额和网络。
- 删除 Thea 根目录 `.env` 可移除本次本地配置，不影响其他工作区。

## Follow-ups

- 安装 `harness[openai]` 后运行离线测试，再执行一次真实 Qwen smoke test。

---

Doc-ID: IMPL-2026-08-23-001
Doc-Type: implementation
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户运行 RoboTwin 内置 XPolicyLab `demo_policy` debug 评测时出现 `KeyError: sim`
Activated-Skills: code-agent-core, parameter-sanity

## Summary

- 修复 `demo_policy` 无法使用 RoboTwin 单环境配置启动的问题。
- 保留完整配置中的原始 batch size 解析行为。
- 仅当缺少 `config.sim` 时采用单环境默认值 `batch_size=1`。
- 通过模型构造测试和 XPolicyLab debug 闭环验证。

## Assumptions

- RoboTwin 当前的 `arx_x5.yml` 是单环境配置，且有意不包含 RoboDojo/Isaac 的 `config.sim` 字段。

## Open Questions

- None

## Plan Summary

1. 对比 RoboTwin 环境配置与 XPolicyLab `get_batch_size()` 契约。
2. 在 `demo_policy` 中增加精确的单环境 fallback。
3. 验证模型初始化和 WebSocket debug 闭环。

## Changes (by file/module)

- `RoboTwin/XPolicyLab/policy/demo_policy/model.py`：缺少 `config.sim` 时将 `batch_size` 设为 1；其他 `KeyError` 继续抛出。
- `docs/parameter-spec.md`：记录该 fallback 的约束和验证依据。

## Tests Run

- `demo_policy` 模型构造测试：通过，`batch_size=1`，动作维度与 `arx_x5` 双臂配置一致。
- `EVAL_ENV_TYPE=debug bash eval.sh ...`：通过，策略服务器、WebSocket 客户端、观测和动作闭环完成。

## Risks and Rollback Notes

- 修改位于 XPolicyLab 子模块工作区；上游当前版本仍存在同一兼容性问题，更新子模块时需确认该修复是否已合入。
- 删除 `model.py` 中的 `try/except` 并恢复直接调用 `get_batch_size()` 即可回滚。

## Follow-ups

- 使用 `test_num=1` 启动一次真实 RoboTwin/SAPIEN 仿真评测。

---

Doc-ID: IMPL-2026-08-23-002
Doc-Type: implementation
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户提供的《RoboTwin 接入 Thea 的实现计划》
Activated-Skills: code-agent-core, parameter-sanity

## Summary

- 新增独立 `robotwin_runtime` 部署包，将 Thea Harness、`SimulationRuntime`、RoboTwin/SAPIEN Episode 和 XPolicyLab WebSocket policy 串成 Standalone Agentic Loop。
- 默认任务为 `pick_dual_bottles:demo_clean`，默认策略协议为 `joint -> qpos`，默认 `render_freq=0` 且关闭视频录制。
- 新增 `pick_object(target)` Tool、RoboTwin observation 到 XPolicyLab `v1.0` observation 的转换、双臂 action chunk 转换和 evaluator evidence 生命周期。
- 新增 `python -m robotwin_runtime.run` CLI，支持 `--check`、多 episode、seed 递增和本地 WebSocket 代理清理。
- 保持 Thea 通用 Harness/Simulation API 不变；RoboTwin、SAPIEN 和 XPolicyLab 依赖只在部署环境加载。

## Assumptions

- RoboTwin checkout 位于仓库根目录 `RoboTwin/`，或由 `ROBOTWIN_ROOT`/`--root-dir` 指定。
- Thea 的 `harness` 和 `simulation` 已安装到 `RoboTwin` conda 环境，且该环境提供 NumPy、PyYAML、OpenCV 及 RoboTwin 的 SAPIEN 依赖。
- XPolicyLab policy server 由外部进程启动，Standalone runner 只连接、调用并关闭 client。
- `demo_policy` 仍是协议 smoke-test 策略，零动作不代表任务成功。

## Open Questions

- 不同 RoboTwin embodiment 的 action 维度应由实际 observation 或 policy profile 继续校准；当前默认验证目标是双臂 6+1 / 6+1 的 `arx_x5` 协议。

## Plan Summary

1. 在部署层构造真实 RoboTwin task env，并延迟到 `reset()` 执行 `setup_demo()`。
2. 用 `RoboTwinEpisode` 提供稳定的 reset/observe/step/close 和三态 transition。
3. 用 XPolicyLab WebSocket bridge 完成 `prepare_case -> reset -> update_obs -> get_action -> trial_end`。
4. 通过 `action_chunk_tool()` 注册 `pick_object`，由 `SimulationTaskEvaluator` 驱动 segment continuation。
5. 提供不依赖 Lark 的 CLI 和 `--check` 离线预检。

## Changes (by file/module)

- `robotwin_runtime/episode.py`：加载任务 YAML；强制 `render_freq=0`、`eval_video_log=false`、`eval_video_save_dir=None`、`collect_data=false`、`save_data=false`、`eval_mode=true`；构造 `RoboTwinEpisode`；避免向 `setup_demo` 重复传递 `seed/now_ep_num`。
- `robotwin_runtime/xpolicylab.py`：复用已验证的 observation/action 转换；校验空 chunk、EE 7D pose 和与当前 observation 一致的 joint 维度；保存 seed 并发送 `trial_end`。
- `robotwin_runtime/factory.py`：注册 `pick_object`，连接 `SimulationRuntime`、evaluator、Harness 及 owned-resource close 生命周期；对 RoboTwin policy 异常/空 chunk 做部署层 terminal failure 包装，不改变通用 SimulationRuntime API。
- `robotwin_runtime/run.py`：Standalone CLI、可嵌入的 `run_episode(...)`、配置加载、参数校验、`--check`、多 episode 统计和 localhost 代理清理。
- `configs/robotwin_standalone.yaml`：Qwen、context compaction、evaluation segment 和默认 RoboTwin 配置。
- `robotwin_runtime/tests/test_xpolicylab.py`：动作转换、空 chunk、维度错误、observation 契约和 policy 调用顺序测试。

## Tests Run

- `python -m compileall -q robotwin_runtime simulation harness`：通过。
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation conda run -n RoboTwin python -m pytest -q robotwin_runtime/tests`：`7 passed`。
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation conda run -n RoboTwin python -m pytest -q simulation/tests`：`8 passed`。
- `env -u PYTHONPATH .venv/bin/python -m pytest -q harness/tests`：`139 passed`。
- `python -m robotwin_runtime.run --check`：通过；懒加载设计使该检查不创建 SAPIEN，也不要求先连接 policy server。
- `PYTHONPATH=simulation conda run -n RoboTwin python -m robotwin_runtime.run --check`：通过；未创建 SAPIEN scene 或 WebSocket 连接。
- 尚未在本次实现后启动真实 Thea + RoboTwin episode；真实策略运行需先启动 XPolicyLab server，并需要有效 Qwen API key。

## Risks and Rollback Notes

- `demo_policy` 生成零动作，Standalone runner 可能以任务失败结束；验收重点应先看 WebSocket、Tool、evaluator 和 close 生命周期。
- RoboTwin 的 `Base_Task` 会调用 SAPIEN renderer，即使 `render_freq=0` 也需要正确安装 SAPIEN/资产；无桌面窗口只表示不打开 viewer，不替代渲染运行库。
- 运行时若环境仍注入 ROS 的 `PYTHONPATH` 或 HTTP proxy，应使用文档中的 `PYTHONPATH=simulation` 和 localhost proxy 清理方式。
- 回滚只需移除 `robotwin_runtime/`、`configs/robotwin_standalone.yaml` 和本条文档记录；没有修改通用 Harness/Simulation API。

## Follow-ups

- 在 `RoboTwin` 环境先运行 XPolicyLab `setup_eval_policy_server.sh`，再用 Standalone CLI 做单 episode smoke test。
- 将 `demo_policy` 替换为训练 checkpoint 后，固定至少 5 个 seed，与原生 XPolicyLab 评测比较成功率。

---

Doc-ID: IMPL-2026-08-23-003
Doc-Type: implementation
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: RoboTwin Standalone 部署层收尾验证
Activated-Skills: code-agent-core

## Summary

- 修正 Standalone runner 的 dotenv 加载顺序，使仓库根目录 `.env` 中的 `QWEN_MODEL` 和 `QWEN_BASE_URL` 能在 Qwen 配置未显式覆盖时生效。
- RoboTwin task config 额外显式设置 `save_data=false` 和 `eval_video_save_dir=None`，避免不同任务实现重新开启轨迹或视频写盘。
- 增加对应的离线配置回归测试，并更新 episode 默认关闭项断言。

## Tests Run

- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q robotwin_runtime/tests`：`8 passed`。
- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q simulation/tests`：`8 passed`。
- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q harness/tests`：`139 passed`。
- `python -m robotwin_runtime.run --check`：通过；未创建 SAPIEN scene 或 WebSocket 连接。
- `python -m compileall -q robotwin_runtime simulation harness`：通过。
- `git diff --check`：通过。

## Risks and Follow-ups

- 本次未发起真实 Qwen API 请求，也未在当前工具会话中重复启动跨进程 policy server；真实验收仍按 `docs/robotwin-standalone.md` 的两终端流程执行。
- `demo_policy` 的零动作行为仍预计任务失败；正式成功率需要替换训练 checkpoint 后再统计至少 5 个 seed。

---

Doc-ID: IMPL-2026-08-23-004
Doc-Type: implementation
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: review
Source: 用户要求修复 RoboTwin Standalone 初始化时的 `KeyError: left_embodiment_config`
Activated-Skills: code-agent-core

## Summary

- 修复部署层只读取 `demo_clean.yml`、未展开 RoboTwin embodiment 与 camera 配置的问题。
- 按官方 `load_task_args()` 契约注入双臂 robot path、左右 embodiment config、双臂模式、相机尺寸和 XPolicyLab observation flags。
- robot path 解析为绝对路径，无需移动或复制 RoboTwin 资产。
- 增加一体式双臂、双独立机器人和未知 embodiment 的回归测试。

## Assumptions

- 首个验证任务仍为 `pick_dual_bottles:demo_clean`，embodiment 为 `aloha-agilex`。
- 用户从 `Thea/RoboTwin` 目录启动，以兼容 RoboTwin 代码中其余仍以 `./assets` 表示的路径。

## Open Questions

- None

## Plan Summary

1. 对齐 RoboTwin 官方 `scripts/eval_policy_xpolicylab.py::load_task_args()` 的配置展开逻辑。
2. 在 Thea 部署层加载 embodiment/camera catalog 和机器人 `config.yml`。
3. 增加配置边界测试并运行部署包与通用模块回归。
4. 尝试真实 episode 初始化，区分代码问题与当前执行环境的 GPU 能力。

## Changes (by file/module)

- `robotwin_runtime/episode.py`：新增 YAML mapping 校验、embodiment 展开、camera 展开和 observation flags；为一体式双臂设置 `dual_arm_embodied=true`，为双独立机器人设置 `embodiment_dis`。
- `robotwin_runtime/tests/test_episode.py`：验证 `demo_clean` 的完整 `setup_demo()` 参数，以及未知/双机器人配置分支。

## Tests Run

- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q robotwin_runtime/tests`：`10 passed`。
- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q simulation/tests`：`8 passed`。
- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q harness/tests`：`139 passed`。
- `conda run -n RoboTwin env PYTHONPATH=simulation python -m compileall -q robotwin_runtime simulation harness`：通过。
- `conda run -n RoboTwin env PYTHONPATH=simulation python -m robotwin_runtime.run --check`：通过。
- `git diff --check`：通过。
- 真实 `demo_clean` 配置展开检查：通过，输出 `CONFIG_EXPANSION_OK True 240 320 True` 和绝对 robot path。
- 真实 episode 初始化尝试：当前工具执行环境在导入 Curobo 时报告 `No CUDA GPUs are available`，未能进入 SAPIEN reset；该失败发生在 task import 阶段，与本次配置展开无关。

## Risks and Rollback Notes

- RoboTwin 其余模块仍有依赖当前工作目录的 `./assets` 路径；当前应继续从 `Thea/RoboTwin` 启动，不能据此移动资产目录。
- 当前工具会话无法完成 GPU/SAPIEN 实例化，最终真实运行需在用户此前可执行原生 RoboTwin 评测的 GPU 终端复验。
- 回滚本次修复只需移除 `episode.py` 的配置展开调用与 helper，并删除对应测试；未修改 RoboTwin 资产或 Thea 通用 Harness API。

## Follow-ups

- 在可见 GPU 的 `RoboTwin` conda 终端重跑 Standalone 命令；预期不会再出现 `left_embodiment_config`，并会继续进入环境 reset、WebSocket 连接和 Tool loop。

---

Doc-ID: IMPL-2026-08-23-005
Doc-Type: implementation
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户要求压缩 RoboTwin Standalone 的超长终端输出
Activated-Skills: code-agent-core

## Summary

- Standalone CLI 不再向终端输出相机 PNG 的完整 base64 data URL。
- 图片在 stdout 中显示为 `media_type`、`data_char_count` 和 `sha256` 摘要。
- `prompt_snapshot` 只保留 turn、工具、消息计数和总字符数，不再重复输出完整上下文。
- Harness 原始事件、模型视觉输入、Tool 调用和程序化 `run_episode()` 输出保持不变。

## Assumptions

- 终端主要用于观察运行进度和任务状态；完整原始事件仍可由嵌入式调用方自行持久化。

## Open Questions

- None

## Plan Summary

1. 在部署 CLI 边界增加递归的 payload-safe event view。
2. 对图片 data URL 和 base64 source 生成稳定元数据摘要。
3. 对 `prompt_snapshot` 使用专门的紧凑结构。
4. 验证原始事件未被修改并运行完整回归。

## Changes (by file/module)

- `robotwin_runtime/run.py`：新增 `_terminal_safe_value()` 和 `_terminal_event()`，CLI 打印摘要事件而非原始大 payload。
- `robotwin_runtime/tests/test_run.py`：验证图片 payload 被移除、摘要字段正确、原事件不变，以及 prompt snapshot 被压缩。

## Tests Run

- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q robotwin_runtime/tests`：`12 passed`。
- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q simulation/tests`：`8 passed`。
- `conda run -n RoboTwin env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=simulation python -m pytest -q harness/tests`：`139 passed`。
- `conda run -n RoboTwin env PYTHONPATH=simulation python -m compileall -q robotwin_runtime simulation harness`：通过。
- `conda run -n RoboTwin env PYTHONPATH=simulation python -m robotwin_runtime.run --check`：通过。
- `git diff --check`：通过。
- 大 payload 检查：`300022` 字符 data URL 被压缩为 `250` 字符终端 JSON，`BASE64_PRESENT=False`。

## Risks and Rollback Notes

- CLI stdout 现在是摘要事件，不再是可用于重建原始相机帧的完整事件；这正是本次预期行为。
- `run_episode()` 的 iterator 和 Harness 内部事件没有变化，策略和模型仍使用原始视觉数据。
- 回滚只需恢复 `run.py` 中直接打印 `event` 的逻辑并删除两项终端摘要测试。

## Follow-ups

- 用真实 RoboTwin episode 复跑，确认终端主要显示 Observation 摘要、Tool Call、动作数、evaluator 和 done 状态。

---

Doc-ID: IMPL-2026-08-23-006
Doc-Type: implementation
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: 用户要求将当前可实验的 Thea + RoboTwin 内容完整写入 README_CN
Activated-Skills: code-agent-core

## Summary

- 完全重写 `README_CN.md`，将其从通用代码地图改为当前 Thea + RoboTwin Standalone 实验手册。
- 明确默认实验为 `pick_dual_bottles:demo_clean`，并说明场景、双臂目标及 RoboTwin 真实成功条件。
- 记录 XPolicyLab server 与 Standalone runner 的双终端启动命令、模块职责、事件流、成功判据和常见错误。
- 区分环境链路通过、Tool/策略链路通过和 RoboTwin 物理任务成功，避免将 `completed=1/1` 误读为成功率 `100%`。

## Assumptions

- 当前正式 smoke test 继续使用 `aloha-agilex`、`joint -> qpos`、seed `0` 和外部启动的 XPolicyLab WebSocket server。
- RoboTwin 仍有 `./assets` 相对路径依赖，因此真实运行命令从 `Thea/RoboTwin` 目录启动。

## Open Questions

- None

## Plan Summary

1. 以当前部署代码和 RoboTwin 任务源码为依据重写中文 README。
2. 给出环境准备、启动检查、两个终端启动和多 seed 实验命令。
3. 解释 Episode、Observation、Tool、Policy bridge、Evaluator 和 Harness 如何产生最终事件。
4. 核对 README 链接、配置参数、续段行为及终端成功语义。

## Changes (by file/module)

- `README_CN.md`：替换原有全部内容，新增当前实验定义、端到端数据流、模块分工、操作命令、输出解释、图片处理方式、真实策略替换建议、故障排查和能力边界。
- `docs/implementation-report.md`：新增本次文档重写记录。

## Tests Run

- `conda run -n RoboTwin env PYTHONPATH=simulation python -m robotwin_runtime.run --check`：验证部署配置、任务配置和 policy URL，不创建 SAPIEN scene。
- `git diff --check`：检查文档补丁不存在空白错误。
- README 相对链接检查：确认部署模块、配置、RoboTwin 任务和 Simulation adapter/evaluator 目标均存在。
- 实现对照检查：确认 `evaluation.max_segments=8`、`demo_policy` 每段返回 2 个零动作，以及 `process -> 自动续段` 的 Harness 行为。

## Risks and Rollback Notes

- README 中的真实运行结果仍取决于 GPU/SAPIEN、RoboTwin 资产、Qwen API 和外部 policy server；文档验证不替代真实 episode 验证。
- `demo_policy` 只能验证协议，不能据此判断抓取策略有效。
- 回滚本次变更只需恢复旧版 `README_CN.md` 并删除本条实施记录；没有修改业务代码或资产。

## Follow-ups

- 替换为训练好的 XPolicyLab policy 后，以 evaluator 的 `success` 结果统计至少 5 个 seed，并与 RoboTwin 原生评测对比。

---

Doc-ID: IMPL-2026-08-24-001
Doc-Type: implementation
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求补齐 Thea `.venv` 的 LIBERO 环境并验证整套仿真入口
Activated-Skills: code-agent-core

## Summary

- 在 Thea 自己的 `.venv` 中补齐 LIBERO、MuJoCo、robosuite、NumPy/OpenCV/h5py/Numba 等运行依赖。
- 将上一级本地 LIBERO 和 `mimicgen_libero_adapter` 以 editable 方式接入，保留用户自定义任务与资产修改。
- 验证黑碗放盘子、红杯放盘子两个自定义 BDDL 场景均可 reset、输出双相机观测并正常关闭。
- 验证 Thea `LiberoEpisode.from_suite()` 可运行官方 `libero_object:0:0`，完成初始状态加载、视觉投影和一步动作。
- 增加 `.venv/bin/python-libero` 环境启动器，隔离 ROS `PYTHONPATH` 并复用现有 ActionCodec Torch，不注入其余 Python 包。

## Assumptions

- `/home/hhs/miniconda3/envs/actioncodec` 会继续保留；当前启动器只从该环境复用 Torch 2.7.1 及其 NVIDIA runtime。
- 上一级 `/home/hhs/workspace/projects/lucien_guo_ws/LIBERO` 是当前自定义任务的权威 checkout，不复制或重置其中的用户修改。

## Open Questions

- None

## Plan Summary

1. 清除 ROS `PYTHONPATH` 后核对 Thea `.venv` 基线和依赖一致性。
2. 安装 LIBERO/MuJoCo 运行依赖，并 editable 安装本地 LIBERO 与 MimicGen adapter。
3. 分别验证两个自定义 BDDL 场景和官方 benchmark suite 入口。
4. 增加窄范围 Torch bridge 启动器，运行 Thea simulation 回归和 `pip check`。

## Changes (by file/module)

- `.venv`：安装 `numpy 1.26.4`、`scipy 1.15.3`、`numba 0.63.1`、`mujoco 3.2.3`、`robosuite 1.4.0`、`bddl 1.0.1`、`opencv-python 4.10.0.84`、`h5py 3.15.1`、`PyOpenGL 3.1.10`、`gymnasium 0.29.1`、`gym 0.25.2`、`hydra-core 1.3.2` 等核心依赖。
- `.venv`：editable 安装 `/home/hhs/workspace/projects/lucien_guo_ws/LIBERO` 和其 `mimicgen_libero_adapter`；editable 元数据可能更新上一级 checkout 的 egg-info，但未清理或覆盖源码。
- `.venv/libero_torch_bridge`：仅链接 ActionCodec 的 `torch`、`torchgen`、`functorch` 和 `nvidia` 包，避免把 ActionCodec 的完整 `site-packages` 放入 Thea import path。
- `.venv/bin/python-libero`：清除外部 `PYTHONPATH`，设置 Torch/NVIDIA bridge、`TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`、EGL 和可写缓存目录后启动 Thea Python。
- `docs/implementation-report.md`：记录本次环境安装、验证结果、使用约束和回滚方式。

## Tests Run

- 自定义 `LIBERO_Kitchen_Bowl_On_Plate.bddl`：reset 成功，包含 `akita_black_bowl_1_pos`、`plate_1_pos`、机器人状态和两路 `(128, 128, 3)` RGB 图像；初始 `check_success() == False`，close 成功。
- 自定义 `LIBERO_Tabletop_Red_Cup_On_Plate.bddl`：reset 成功，包含红/绿 coffee mug、黑碗、盘子位置和两路 `(128, 128, 3)` RGB 图像；close 成功，确认 `green_coffee_mug` 已从 editable checkout 正确注册。
- `.venv/bin/python-libero` import smoke：Torch `2.7.1+cu126` 从窄 bridge 加载，robosuite `1.4.0` 从 Thea `.venv` 加载。
- 官方 `libero_object:0:0`：加载指令 `pick up the alphabet soup and place it in the basket`，reset 与官方 init state 成功，输出 `agentview`/`robot0_eye_in_hand`，零动作 step 返回 `terminated=False`、`task_success=False`，close 成功。
- `env -u PYTHONPATH .venv/bin/python -m pip check`：`No broken requirements found.`
- `env -u PYTHONPATH .venv/bin/python -m pytest -q simulation/tests`：`8 passed in 0.04s`。

## Risks and Rollback Notes

- 当前 CPU Torch wheel 下载速度约 `62.3 kB/s`，预计超过 40 分钟，因此未将其重复安装进 `.venv`；官方 suite 暂时通过本机 ActionCodec Torch bridge 运行。如果该 conda 环境被删除，需原生安装 Torch 后移除 bridge。
- Torch 2.7 默认 `weights_only=True`，而 LIBERO init-state 文件包含 NumPy pickle；启动器通过 `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1` 恢复兼容行为，只应加载可信的官方或本地 LIBERO 状态文件。
- robosuite 的 private macro、旧版 Gym 和缺少默认 datasets 目录均产生 warning，但不影响本次 reset、观测、step 和 close 验证。
- 回滚环境桥接可删除 `.venv/bin/python-libero` 和 `.venv/libero_torch_bridge`；业务代码和上一级 LIBERO 用户源码无需回滚。

## Follow-ups

- 日常 LIBERO 仿真使用 `.venv/bin/python-libero`，普通 Thea/Harness 测试继续使用 `env -u PYTHONPATH .venv/bin/python`。
- 若希望 `.venv` 完全脱离 ActionCodec，可在网络条件较好时安装兼容的 CPU Torch，再删除 bridge；LIBERO 旧 init-state 在 Torch 2.6+ 下仍需显式 `weights_only=False` 或当前兼容环境变量。

---

Doc-ID: IMPL-2026-08-24-002
Doc-Type: implementation
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求实现 Thea + LIBERO 固定任务的动作真值闭环
Activated-Skills: code-agent-core, parameter-sanity

## Summary

- 新增 `libero_runtime` deployment 包，从 `demo.hdf5/demo_0` 加载记录 XML、45 维初始状态和 7 维动作，并通过原生 LIBERO step 逐步回放。
- 新增 privileged simulation Scene Graph，向 Qwen 只发布稳定 bowl/plate ref、位置、7D EEF pose、holding 和 confirmed `on` 关系，不发布 RGB。
- 唯一模型动作工具为 `execute_bowl_on_plate`；合法调用每 episode 只允许一次，错误 ref 不执行动作，动作耗尽强制产生 evaluator failure。
- 新增 Standalone factory、配置和 CLI；`--check` 验证 HDF5、LIBERO 注册、XML/state reset 和动作维度，且不调用 Qwen。
- 成功证据只来自 `LiberoEpisode.step()` 后的 LIBERO `_check_success()` 以及 `SimulationTaskEvaluator`，未读取或恢复 terminal state。

## Assumptions

- 第一阶段仅支持 `put the black bowl on the plate`、`demo_0`、`akita_black_bowl_1` 和 `plate_1`。
- 数据集路径相对运行命令当前目录解析；推荐从 Thea 仓库根目录执行配置中的 `../LIBERO/...` 路径。
- Scene Graph 使用仿真真值 observation，属于闭环验证用 privileged perception。

## Open Questions

- None

## Plan Summary

1. 严格加载并验证固定 HDF5 contract，构建可重复 reset 的 native LIBERO replay env。
2. 实现 text-only Scene Graph、Observation projector 和单任务 ground-truth Tool。
3. 组装 SimulationRuntime、SimulationTaskEvaluator、Harness、Qwen 配置和 CLI。
4. 运行单元回归、真实动作回放和资源关闭验证。

## Changes (by file/module)

- `libero_runtime/episode.py`：trajectory loader、deployment-owned replay env 和 `LiberoEpisode` builder。
- `libero_runtime/scene_graph.py`：稳定 ref、位置、holding、freshness、contents 和 confirmed execution relation。
- `libero_runtime/tools.py`：`execute_bowl_on_plate` schema、单次回放和明确失败语义。
- `libero_runtime/factory.py`：text-only Observation 以及完整 Harness composition root。
- `libero_runtime/run.py`：`--check` 与多 episode Standalone runner，stdout 不含图片 base64。
- `configs/libero_standalone.yaml`：Qwen、evaluation 和固定 LIBERO dataset 配置。
- `harness/world/scene_graph.py`：允许 robot pose 使用 position+quaternion 的 7D 表示；object position 规则保持不变。
- `libero_runtime/tests/test_runtime.py`：schema、Scene Graph、Tool、evaluator、scripted loop 和真实 replay 测试。

## Tests Run

- `.venv/bin/python-libero -m libero_runtime.run --check`：通过；`demo_0 actions=(497, 7)`，LIBERO task registration/reset 成功，Qwen 未调用。
- `env -u PYTHONPATH .venv/bin/python -m pytest -q libero_runtime/tests robotwin_runtime/tests simulation/tests harness/tests`：`178 passed, 1 skipped`；其中 scripted model 固定闭环为 10/10，并覆盖无 Tool Call 与 Tool 异常的资源关闭。
- `RUN_LIBERO_INTEGRATION=1 .venv/bin/python-libero -m pytest -q libero_runtime/tests/test_runtime.py -k real_demo -s`：通过；真实逐 action replay 在第 479 步达到原生 LIBERO success。
- `DASHSCOPE_API_KEY=dummy .venv/bin/python-libero -c '...create_harness...close...'`：factory 装配出唯一公开动作工具和隐藏 evaluator，Scene Graph frame 为 `libero_world`，关闭成功，未发起模型请求。

## Risks and Rollback Notes

- 真实 replay 对 MuJoCo、robosuite、LIBERO 资产和记录 XML 的版本兼容敏感；依赖升级后若 replay 不成功，integration test 会失败，不会退化为 terminal state 成功。
- holding 阈值只用于 Scene Graph 状态摘要，不参与 evaluator success。
- 回滚可删除 `libero_runtime/` 和 `configs/libero_standalone.yaml`，并恢复 SceneGraph robot pose 的原宽度校验；不会影响 HDF5 或上一级 LIBERO checkout。

## Follow-ups

- 设置 `DASHSCOPE_API_KEY` 后运行一次 Qwen smoke，再固定 demo 做 10 次合法 Tool Call/原生 success 稳定性统计。

---

Doc-ID: IMPL-2026-08-24-003
Doc-Type: implementation
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求增加持续打开的 LIBERO 实时 GUI，等待终端任务并显示 Qwen 触发的真实动作，且不做动作限速
Activated-Skills: code-agent-core, parameter-sanity

## Summary

- 新增 `--gui` Standalone 模式：先显示记录初始场景，再等待用户从终端提交 task。
- Qwen 调用 `execute_bowl_on_plate` 后，每个真实 `episode.step(action)` 都立即触发一次 GUI render，没有 `sleep` 或 20 Hz playback throttle。
- Harness 完成后继续显示最终状态，直到用户按 GUI `q/Esc`、终端 Enter 或 `Ctrl-C`。
- GUI 仍使用 `use_camera_obs=False`，Qwen Prompt 继续保持 text-only，不包含 RGB。
- 缺少 `$DISPLAY` 时在创建 LIBERO 前明确失败，避免 Qt/OpenCV 直接中止进程。

## Assumptions

- GUI 从具有 X11/XWayland `$DISPLAY` 的本地桌面终端启动。
- 第一阶段继续只支持固定 bowl-on-plate 任务和单 episode GUI。
- OpenCV `waitKey(1)` 仅用于窗口事件处理，不属于动作播放限速。

## Open Questions

- None

## Plan Summary

1. 让 replay env 可配置 `has_renderer` 和 `render_camera`，并暴露 GUI lifecycle。
2. 每次真实 action step 后立即 render，保持动作/evaluator 语义不变。
3. CLI 增加 task 等待和 final-state keep-open loop。
4. 增加无 DISPLAY、headless、GUI forwarding 和交互生命周期测试。

## Changes (by file/module)

- `libero_runtime/episode.py`：GUI-enabled replay env、step 后 render、按键退出、窗口状态和 `$DISPLAY` preflight。
- `libero_runtime/factory.py`：传递 GUI 配置，并提供窄范围 `LiberoGroundTruthHarness` GUI 控制接口。
- `libero_runtime/run.py`：新增 `--gui`、非阻塞终端 task 输入、完成后 keep-open 和单 episode 校验。
- `configs/libero_standalone.yaml`：新增保守默认 `gui: false` 和 `render_camera: agentview`。
- `libero_runtime/tests/test_gui.py`：覆盖每 action render、headless 不 render、任务等待、keep-open、CLI forwarding 和无 DISPLAY 错误。

## Tests Run

- `env -u PYTHONPATH .venv/bin/python -m pytest -q libero_runtime/tests robotwin_runtime/tests simulation/tests harness/tests`：`185 passed, 1 skipped`。
- `RUN_LIBERO_INTEGRATION=1 .venv/bin/python-libero -m pytest -q libero_runtime/tests/test_runtime.py -k real_demo`：通过；headless 真实 replay 仍在第 479 步 success。
- `.venv/bin/python-libero -m libero_runtime.run --check`：通过，未调用 Qwen。
- `.venv/bin/python-libero -m libero_runtime.run --help`：确认 `--gui` 入口和无 playback throttling 描述。
- `compileall` 与 `git diff --check`：通过。
- GUI 真实窗口 smoke：当前自动化工具进程没有 `$DISPLAY`，因此无法代替桌面终端弹窗；已验证 preflight 会给出明确错误。

## Risks and Rollback Notes

- 动作未限速，实际显示速度由 LIBERO step、GPU render 和 OpenCV `waitKey(1)` 的自然耗时决定，可能明显快于物理 20 Hz。
- Qwen HTTP 请求期间同线程不调用 render，窗口保留最后一帧但可能短暂不响应；动作开始后逐步恢复刷新。
- 回滚可删除 `--gui` 分支和 GUI wrapper 方法，headless 默认与已有闭环不受影响。

## Follow-ups

- 在用户本地桌面终端执行一次 `--gui`，确认 `agentview` 窗口和退出按键符合预期。

---

Doc-ID: IMPL-2026-08-24-004
Doc-Type: implementation
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: 用户要求完整存档当前三层仓库状态并切换到 Thea 官方纯净版本
Activated-Skills: code-agent-core

## Summary

- 将 Thea 当前开发状态保存在 `archive/current-work-20260824`。
- 将 XPolicyLab 本地修复固化为 `dd42d0c` 并推送至个人 fork。
- 将 RoboTwin 的 XPolicyLab 指针及 fork 映射固化为 `9615cb0` 并推送至个人 fork。
- 为 Thea 补充顶层 `.gitmodules`，使嵌套存档可从个人 fork 递归恢复。
- 官方纯净开发基线确认为 `origin/main@f690e84`。

## Assumptions

- `.env`、虚拟环境、缓存、RoboTwin assets 和评估输出继续作为本地忽略文件保留，不纳入 GitHub 存档。
- “纯净版本”指代码树严格基于最新获取的官方 `origin/main`，不删除忽略文件。

## Open Questions

- None

## Plan Summary

1. 依次固化并推送 XPolicyLab、RoboTwin 和 Thea。
2. 让每一层 `.gitmodules` 指向包含下一层存档提交的个人 fork。
3. 从最新官方 `origin/main` 创建独立的纯净开发分支。
4. 校验远程哈希、子模块可恢复性和纯净工作区状态。

## Changes (by file/module)

- `RoboTwin/XPolicyLab/policy/demo_policy/model.py`：保存单环境配置缺少 `sim` 时回退到 batch size 1 的现有本地修复。
- `RoboTwin/.gitmodules`：存档分支改为引用个人 XPolicyLab fork。
- `RoboTwin/XPolicyLab`：更新到包含本地修复的存档提交。
- `.gitmodules`：新增 RoboTwin 个人 fork 和存档分支映射。
- `RoboTwin`：更新到可递归恢复的 RoboTwin 存档提交。

## Tests Run

- 三层仓库 `git diff --check`。
- 三层仓库工作区状态、gitlink 提交和远程分支哈希核对。
- GitHub 推送回执及递归子模块 URL/提交可达性检查。

## Risks and Rollback Notes

- GitHub 存档不包含被 `.gitignore` 忽略的本地数据；`.env` 不应上传，assets 如需离线保留应另行备份。
- 切换纯净分支不会删除忽略文件，因此代码提交纯净，但目录中仍保留环境与缓存。
- 可随时切回 `archive/current-work-20260824` 恢复顶层存档；嵌套分支使用相同日期命名。

## Follow-ups

- 在新的纯净开发分支上按后续需求开发，不直接改动存档分支。
