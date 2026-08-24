Doc-ID: PARAM-2026-08-22-001
Doc-Type: parameter-spec
Owner: Thea
Date: 2026-08-22
Version: v1.0
Status: proposed
Source: Thea 第二级真实 Qwen Agentic Loop 验收
Activated-Skills: parameter-sanity

# 第二级 Qwen 验收参数

| 参数 | 默认值 | 合法范围 | 选择依据 |
|---|---:|---:|---|
| `model` | `QWEN_MODEL` 或 `qwen3-max` | DashScope 中支持 Tool Calling 的模型 | 优先使用 Thea `.env` 的显式配置；无配置时使用能力完整的 Qwen 模型 |
| `max_tokens` | `1024` | 正整数 | 最终答案只需复述两个短字段，1024 留有协议和模型输出余量，同时限制成本 |
| `max_turns` | `3` | 正整数 | 正常路径严格需要两轮；第三轮仅留一次异常恢复空间，之后强制终止 |
| `failure_budget` | `2` | 正整数 | 确定性 Tool 正常不会失败；两次连续失败足以判定接入异常 |
| `runs` | `1` | 正整数 | 默认做低成本 smoke test；稳定性验证显式使用 10 |
| `temperature` | `0.0` | Provider 固定值 | 降低 Tool 选择和格式波动；由 Thea `OpenAICompatLLM` 设置 |
| `context.compaction.enabled` | `false` | 布尔值 | 两轮上下文很小；关闭压缩可直接验证原始 Tool Result 回写路径 |

## 组合约束

- `max_turns` 不应小于 2，否则模型没有第二轮机会读取 Tool Result。
- 每次正常运行预计请求模型两次；费用与 `runs` 近似线性增长。
- `QWEN_BASE_URL` 可以是 `/v1` 根地址或完整 `/chat/completions` 地址；脚本会将后者规范化为根地址。
- Tool 的 `verification_code` 每次随机生成，且不进入初始 Prompt，避免模型在未读取 Tool Result 时猜中静态答案。

## 通过标准

- 第一轮模型只调用 `inspect_object(ref="bottle_1")`。
- Tool 实现恰好执行一次，并返回成功、位置和本次随机验证码。
- 第二轮模型不再调用 Tool，最终文本包含精确位置与验证码。
- Harness 以 `completed / model_returned_no_tool_call` 在第 2 轮结束。

---

Doc-ID: PARAM-2026-08-23-001
Doc-Type: params
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: `RoboTwin/XPolicyLab/policy/demo_policy/model.py`, `RoboTwin/env_cfg/arx_x5.yml`
Activated-Skills: parameter-sanity

## Summary

- 为 RoboTwin 单环境配置定义 `demo_policy.batch_size=1` fallback。
- 完整配置仍从 `config.sim` 对应的仿真配置读取 `scene.num_envs`。
- 实际传入 `env_idx_list` 时仍以其长度为准。

## Assumptions

- 缺少 `config.sim` 表示单环境 RoboTwin 配置，而不是批量仿真配置损坏。

## Open Questions

- None

## Context

XPolicyLab `demo_policy` 的模型初始化及批量动作生成。

## Parameter Table

| name | type | default | range | unit | dependencies | notes |
|---|---|---:|---:|---|---|---|
| `batch_size` fallback | `int` | `1` | `>=1` | environments | 仅在缺少 `config.sim` 时启用 | RoboTwin 当前为单环境评测 |

## Constraint Rules

- 完整配置含 `config.sim` 时必须继续读取 `scene.num_envs`。
- 只有缺失键恰好为 `sim` 时允许 fallback；其他配置错误继续失败。
- `get_action_batch(env_idx_list)` 收到环境列表时必须优先使用 `len(env_idx_list)`。

## Preset Profiles

- safe/single：缺少 `config.sim`，`batch_size=1`。
- configured/batch：含 `config.sim`，使用 `scene.num_envs`。

## Validation Notes

- `arx_x5` 双臂动作维度仍由 `env_cfg/robot/_robot_info.json` 决定，与 batch size 无关。
- debug 闭环使用单环境模式验证服务器初始化和动作返回。

---

Doc-ID: PARAM-2026-08-23-002
Doc-Type: params
Owner: Thea
Date: 2026-08-23
Version: v1.0
Status: final
Source: `robotwin_runtime/`, `configs/robotwin_standalone.yaml`
Activated-Skills: parameter-sanity, code-agent-core

## Summary

- 给出 Standalone RoboTwin + Thea + XPolicyLab 的保守默认参数。
- `render_freq=0`、`eval_video_log=false`、`collect_data=false` 是无窗口 smoke test 的固定安全默认值。
- `joint` 是策略协议名称，部署到 `RoboTwinEpisode` 时始终映射为 `qpos`。
- `max_segments=8` 控制 Thea 在 evaluator 返回 `process` 时最多继续多少个 Tool segment。

## Assumptions

- 首个任务为双臂 `pick_dual_bottles`，任务配置为 `demo_clean`，动作维度由运行时 observation 校验。
- policy server 使用本机 `ws://127.0.0.1:18080`；远端服务器不自动清除代理。

## Open Questions

- 训练策略是否需要更高 `frequency`、视频记录或不同的 action chunk 长度，应以该 checkpoint 的官方部署配置为准。

## Context

参数分为 Thea Harness 配置、RoboTwin episode 配置和 XPolicyLab bridge/CLI 参数。表中范围是部署层校验范围，不代表具体 checkpoint 的控制频率上限。

## Parameter Table

| name | type | default | range | unit | dependencies | notes |
|---|---|---:|---|---|---|---|
| `task_name` | string | `pick_dual_bottles` | RoboTwin `envs/<task>.py` 存在 | - | `task_config` | CLI 覆盖配置 |
| `task_config` | string | `demo_clean` | `env_cfg/task_config/<name>.yml` 存在 | - | `task_name` | CLI 覆盖配置 |
| `seed` | int | `0` | 任意整数 | episode seed | `episodes` | 每个 episode 加 1 |
| `episodes` | int | `1` | `>=1` | episodes | `seed` | 统计完成数/总数 |
| `action_type` | enum | `joint` | `joint`, `qpos`, `ee` | - | adapter action type | `joint/qpos -> qpos` |
| `frequency` | int | `30` | `>=1` | Hz | policy server | 写入 `additional_info.frequency` |
| `policy_url` | URL | `ws://127.0.0.1:18080` | `ws://`/`wss://` + port | - | XPolicyLab server | localhost 会清除 HTTP proxy |
| `render_freq` | int | `0` | `0` 或正整数 | render steps | RoboTwin task config | 部署层强制为 0 |
| `eval_video_log` | bool | `false` | boolean | - | ffmpeg lifecycle | smoke test 关闭 |
| `collect_data` | bool | `false` | boolean | - | save path/assets | 部署层强制为 false |
| `eval_mode` | bool | `true` | boolean | - | `step_lim` | 需要任务 step limit |
| `max_segments` | int | `8` | `>=1` | Tool segments | `segment_tools` | Thea evaluator budget |
| `max_turns` | int | `20` | `>=1` | model turns | Harness loop | CLI 运行上限 |
| `failure_budget` | int | `3` | `>=1` | failures | Harness loop | CLI 连续失败预算 |

## Constraint Rules

- `task_name` 和 `task_config` 必须能在同一个 RoboTwin checkout 中解析。
- `action_type=joint` 或 `qpos` 时，policy action 通过 `qpos` adapter；双臂 observation 下每侧 joint 维度必须一致，否则拒绝 action。
- `action_type=ee` 时，每侧 pose 必须是 7D，gripper 必须是 scalar。
- 空 action chunk、scalar action、缺失 required action key、非法 pose/joint 维度和 policy server 断开都不能静默继续。
- `required_tools` 与 `segment_tools` 必须同时包含 `pick_object`；`max_segments` 必须为正整数。
- `render_freq=0` 不等于不需要 SAPIEN；它只关闭 viewer 更新频率，仍需安装渲染运行库和资产。

## Preset Profiles

| profile | episodes | frequency | max_segments | max_turns | 用途 |
|---|---:|---:|---:|---:|---|
| safe smoke | `1` | `30` | `8` | `20` | 首次协议、生命周期和资源关闭验证 |
| balanced eval | `5` | `30` | `8` | `20` | 固定 seed 对比策略成功率 |
| extended eval | `10+` | checkpoint 官方值 | `8` | `20` | 统计稳定性；需确认成本和 GPU/CPU 时间 |

## Validation Notes

- `python -m robotwin_runtime.run --check` 只检查配置、任务文件、任务 YAML 和 policy URL，不启动 SAPIEN 或连接 WebSocket。
- 本次验证使用 `RoboTwin` conda 环境：部署测试 `7 passed`，Simulation 测试 `8 passed`。
- 真实运行前必须先启动外部 XPolicyLab policy server，并确认 server 的 `env_cfg_type/action_type` 与 runner 参数一致。

---

Doc-ID: PARAM-2026-08-24-001
Doc-Type: params
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: `libero_runtime/`, `configs/libero_standalone.yaml`, `demo.hdf5/demo_0`
Activated-Skills: parameter-sanity

## Summary

- 固定 Thea + LIBERO 第一阶段动作真值闭环的 replay、Scene Graph 和 Harness 参数。
- holding 阈值只生成文本世界状态；任务成功始终由 LIBERO 原生 predicate 判定。

## Assumptions

- 固定任务和数据版本已经通过真实 action replay 校准。
- 不启用 RGB、VLM、motion planning 或 learned policy。

## Open Questions

- None

## Context

这些默认值服务于单任务闭环验证，不应直接外推到其他 LIBERO 任务或机器人。

## Parameter Table

| name | type | default | range | unit | dependencies | notes |
|---|---|---:|---:|---|---|---|
| `demo_id` | string | `demo_0` | 当前仅 `demo_0` | - | dataset schema | 固定 XML、初始状态和动作 |
| `initial_state_width` | int | `45` | 必须等于 `45` | scalars | recorded model | loader 强校验 |
| `action_width` | int | `7` | 必须等于 `7` | action scalars | OSC_POSE | loader 强校验 |
| `trajectory_length` | int | `497` | `>=1` | actions | `demo_0` | 当前数据实际长度 |
| `native_success_step` | int | `479` | `<=497` | actions | 当前依赖版本 | integration test 实测 |
| `holding_distance_m` | float | `0.08` | `>0` | m | bowl/eef positions | 仅 Scene Graph holding |
| `gripper_abs_opening` | float | `0.01` | `>=0` | joint position | gripper qpos | 所有 gripper qpos 绝对值均不超过该值 |
| `control_freq` | int | `20` | dataset 固定 | Hz | controller metadata | 从 HDF5 env_args 继承 |
| `horizon` | int | `1000` | dataset 固定 | steps | LIBERO env | 高于 trajectory length |
| `camera_height` | int | `128` | `>=1` | pixels | env construction | MVP 不发布图片 |
| `camera_width` | int | `128` | `>=1` | pixels | env construction | MVP 不发布图片 |
| `max_segments` | int | `1` | 必须为 `1` | tool segments | one-shot Tool | 防止重复续段 |
| `max_tokens` | int | `2048` | `>=1` | tokens | Qwen provider | 足够完成一次 Tool Call 和收尾 |

## Constraint Rules

- `object_ref` 必须是 `akita_black_bowl_1`，`target_ref` 必须是 `plate_1`。
- 合法 trajectory 必须包含 `(N, 7)` actions、至少一个 `(45,)` 初始 state 和非空 `model_file`。
- Tool 每 episode 最多进行一次合法 replay；错误 ref 必须执行 0 个动作。
- holding 判断必须同时满足距离和 gripper 两项阈值，但不得用 holding 代替 task success。
- 动作耗尽而 `_check_success()` 未满足时必须设置 `terminated=true`、`truncated=true`，使 evaluator 返回 failure。
- `max_segments=1` 与 one-shot Tool 配套；不得通过增加 segment 数从中间状态重复播放轨迹。

## Preset Profiles

| profile | images | tool count | max_segments | use case |
|---|---:|---:|---:|---|
| fixed ground-truth MVP | `0` | `1` | `1` | Harness/Qwen/LIBERO 闭环验证 |

## Validation Notes

- `--check` 验证 config、HDF5、任务注册和 reset，不调用 Qwen。
- 当前真实 replay 在第 479 个 action 达到 LIBERO 原生 success；若依赖升级后失效，应阻断集成测试。

---

Doc-ID: PARAM-2026-08-24-002
Doc-Type: params
Owner: Thea
Date: 2026-08-24
Version: v1.0
Status: final
Source: `libero_runtime/episode.py`, `libero_runtime/run.py`, `configs/libero_standalone.yaml`
Activated-Skills: parameter-sanity

## Summary

- GUI 默认关闭，保持现有 headless 自动化行为。
- `--gui` 显式启用交互等待、每 action render 和最终状态保留。
- 动作播放延迟固定为 `0`，不提供隐式 20 Hz 限速。

## Assumptions

- 本地桌面存在有效 X11/XWayland display。

## Open Questions

- None

## Context

适用于固定 LIBERO ground-truth replay 的本地观察 GUI，不改变 Qwen 输入或任务成功判据。

## Parameter Table

| name | type | default | range | unit | dependencies | notes |
|---|---|---:|---:|---|---|---|
| `gui` | bool | `false` | `true/false` | - | `$DISPLAY` | CLI `--gui` 覆盖为 true |
| `render_camera` | string | `agentview` | LIBERO model 中存在的 camera | - | `gui=true` | 本地窗口视角 |
| `episodes` in GUI mode | int | `1` | 必须为 `1` | episodes | `--gui` | MVP 避免多窗口/多 task 生命周期歧义 |
| terminal poll timeout | float | `0.03` | `>0` | seconds | waiting/keep-open loop | 只影响静态 GUI/输入轮询 |
| action playback delay | float | `0` | 固定 `0` | seconds/action | user requirement | 每 step 后立即 render，无 sleep |

## Constraint Rules

- `gui=true` 时 `$DISPLAY` 必须为非空，否则启动前失败。
- `gui=true` 时 `render_camera` 必须为非空且存在于记录模型。
- GUI 不得启用 Qwen camera Observation；`use_camera_obs` 保持 `false`。
- action loop 不得加入 `sleep`、source-control-frequency pacing 或其他人为限速。
- `--gui` 当前只允许 `--episodes 1`。

## Preset Profiles

| profile | gui | render_camera | action delay | purpose |
|---|---:|---|---:|---|
| headless default | `false` | `agentview` | `0` | 自动测试和批量运行 |
| interactive GUI | `true` | `agentview` | `0` | 本地实时观察单任务 |

## Validation Notes

- 单元测试断言 GUI 模式每个 action 恰好调用一次 render，headless 模式为 0 次。
- 源码检查确认 action replay 路径没有 `sleep` 或 control-frequency pacing。
- 自动化环境无 `$DISPLAY`，真实窗口需在用户桌面终端执行。
