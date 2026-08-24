# Thea + RoboTwin 当前实验说明

本文只说明当前仓库已经接好的 Thea + RoboTwin Standalone 实验。它不依赖
Feishu/Lark，使用两个终端分别启动 XPolicyLab 策略服务和 Thea 仿真客户端。

当前链路是：

```text
自然语言指令
  -> Thea Harness + Qwen
  -> pick_object(target) Tool
  -> XPolicyLab WebSocket policy server
  -> 双臂 joint action chunk
  -> RoboTwin qpos action
  -> SAPIEN 仿真
  -> RoboTwin 成功条件
  -> Thea evaluator 的 process / success / failure
```

## 1. 当前启动的是什么任务

默认任务配置为：

```text
task_name:   pick_dual_bottles
task_config: demo_clean
seed:        0
embodiment:  aloha-agilex
action_type: joint -> qpos
```

场景是一张干净桌面、两只随机放置的瓶子和一台双臂机器人。任务要求左臂处理
左侧瓶子、右臂处理右侧瓶子，同时抓取、抬起，并把两只瓶子放到各自目标位置。

RoboTwin 的真实成功条件位于
[`RoboTwin/envs/pick_dual_bottles.py`](RoboTwin/envs/pick_dual_bottles.py)：

- 两只瓶子的水平位置都进入对应目标点约 `0.1 m` 的容差范围；
- 两只瓶子的高度都高于 `0.89 m`；
- 只有 `check_success()` 返回 `True`，Thea evaluator 才会报告 `success`。

`demo_clean` 使用 D435 头部和腕部相机，关闭背景、光照、桌高等随机化。部署层还
会关闭 viewer 更新、视频录制和数据采集。因此默认没有桌面窗口，但仍需要 GPU、
SAPIEN、RoboTwin 资产和正常的渲染运行库。

## 2. 当前实验能验证什么

| 层级 | 验证内容 | 通过标志 |
|---|---|---|
| 环境链路 | RoboTwin 初始化、四路相机、Qwen 请求、资源关闭 | `[CONNECTED]`、`n_images=4`、`vision_success=true` |
| Tool/策略链路 | Qwen 调用 `pick_object`，XPolicyLab 接收观测并返回动作 | `tool_call`、`actions_executed > 0`、evaluator 事件 |
| 真实任务 | 策略完成双瓶抓取和放置 | `task_success=true` 或 evaluator `status=success` |

当前自带的 `demo_policy` 只返回维度正确的两步零动作，用于验证 WebSocket、观测和
动作协议，不会完成抓取。因此：

- `demo_policy` 可以用于基础设施 smoke test；
- `demo_policy` 最终得到任务 `failure` 是正常结果；
- 真实任务成功需要换成训练好的 XPolicyLab policy/checkpoint。

## 3. 每个模块如何工作

### 3.1 Standalone runner

[`robotwin_runtime/run.py`](robotwin_runtime/run.py) 是命令行入口：

1. 读取仓库根目录 `.env`；
2. 读取 [`configs/robotwin_standalone.yaml`](configs/robotwin_standalone.yaml)；
3. 合并 CLI 中的任务、seed、instruction 和 policy URL；
4. 创建 Harness 并输出 JSON Lines 事件；
5. 结束时关闭 Harness、仿真环境和 WebSocket client；
6. 多 episode 运行时汇总 Harness 的完成状态。

终端会隐藏相机 PNG 的完整 base64，只显示 `media_type`、字符数和 `sha256`。这个
压缩只影响终端展示，不影响模型实际收到的图片。

### 3.2 RoboTwin episode

[`robotwin_runtime/episode.py`](robotwin_runtime/episode.py) 负责真实环境：

1. 读取 `RoboTwin/env_cfg/task_config/demo_clean.yml`；
2. 展开 `aloha-agilex` 的机械臂 URDF 和 embodiment config；
3. 展开 D435 相机尺寸；
4. 开启 `rgb`、`qpos` 和 `endpose` 观测；
5. 调用 `setup_demo(now_ep_num, seed, is_test=True, ...)`；
6. 用 `RoboTwinEpisode` 包装 `get_obs()`、`take_action()`、`check_success()` 和
   `close_env()`。

XPolicyLab 协议中的 `joint` 在执行侧映射为 RoboTwin 的 `qpos`。

### 3.3 Observation 与 Qwen

[`simulation/thea_simulation/adapters/robotwin.py`](simulation/thea_simulation/adapters/robotwin.py)
从 RoboTwin 原始观测提取：

- `front_camera`；
- `head_camera`；
- `left_camera`；
- `right_camera`。

每帧编码为 PNG，并作为视觉 Observation 发送给模型。Qwen 同时看到用户指令、
`pick_object(target)` schema、四路相机图、Scene Graph Brief 和任务上下文。

模型需要决定是否调用：

```text
pick_object(target: string)
```

如果模型只返回文字而没有 Tool Call，Harness 会以
`termination_reason=model_returned_no_tool_call` 结束，不会执行任何机器人动作。

### 3.4 XPolicyLab bridge

[`robotwin_runtime/xpolicylab.py`](robotwin_runtime/xpolicylab.py) 负责：

```text
prepare_case -> reset -> update_obs -> get_action -> trial_end -> close
```

只有 `pick_object` 被调用后，bridge 才会：

1. 读取最新 RoboTwin observation；
2. 转换成 XPolicyLab `v1.0` 的 `vision/state/instruction/env_idx/frequency`；
3. 调用 `update_obs` 和 `get_action`；
4. 将左右臂关节和夹爪动作拼成 RoboTwin 扁平 `qpos`；
5. 逐步调用 `episode.step(action)`；
6. 成功、截断、空动作、错误维度或连接失败时停止。

### 3.5 Tool、evaluator 与自动续段

[`robotwin_runtime/factory.py`](robotwin_runtime/factory.py) 组装 Episode、Policy、Tool、
SimulationRuntime 和 Harness。

一次 `pick_object` 是一个 action segment。执行后，
[`SimulationTaskEvaluator`](simulation/thea_simulation/runtime.py) 根据 RoboTwin 状态返回：

- `process`：动作已执行，episode 仍可继续；
- `success`：RoboTwin `check_success()` 已通过；
- `failure`：episode 已终止或达到步数上限，但成功条件未通过。

配置将 `pick_object` 同时列入 `required_tools` 和 `segment_tools`。evaluator 返回
`process` 时，Harness 会自动执行下一个 segment，最多 `8` 段，不要求 Qwen 每段
重新生成 Tool Call。每个 segment 都有唯一 `run_id`，用于关联动作、执行后观测和
evaluator 证据。

## 4. 一次性环境准备

当前工作区路径是：

```text
/home/hhs/workspace/projects/lucien_guo_ws/Thea
```

RoboTwin、资产和 `RoboTwin` conda 环境需要已经安装。将 Thea 包安装到同一环境：

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea
conda activate RoboTwin

python -m pip install -e './harness[openai]'
python -m pip install -e './simulation'
```

仓库根目录 `.env` 至少需要：

```text
DASHSCOPE_API_KEY=你的 DashScope API Key
QWEN_MODEL=qwen3-max
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

不要提交包含真实 API Key 的 `.env`。

## 5. 启动前检查

该命令只检查配置、任务文件、RoboTwin 根目录和 policy URL，不创建 SAPIEN scene，
也不连接 policy server：

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea
conda activate RoboTwin

PYTHONPATH=/home/hhs/workspace/projects/lucien_guo_ws/Thea:/home/hhs/workspace/projects/lucien_guo_ws/Thea/simulation \
python -m robotwin_runtime.run --check
```

正常输出最后一行：

```text
[CHECK] No SAPIEN scene or WebSocket connection was created.
```

## 6. 正式启动：两个终端

### 终端 1：XPolicyLab demo policy server

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea/RoboTwin
conda activate RoboTwin

bash XPolicyLab/policy/demo_policy/setup_eval_policy_server.sh \
  RoboTwin \
  pick_dual_bottles \
  smoke \
  arx_x5 \
  joint \
  0 \
  0 \
  RoboTwin \
  18080 \
  localhost
```

参数依次是：

```text
bench_name task_name ckpt_name env_cfg_type action_type seed
policy_gpu_id policy_conda_env policy_server_port policy_server_host
```

看到以下内容后保持终端 1 运行：

```text
[SERVER] policy=demo_policy, task=pick_dual_bottles, policy_server_port=18080
[Model] Model successfully initialized with action type: joint
```

### 终端 2：Thea + RoboTwin Standalone

必须从 `Thea/RoboTwin` 目录启动。RoboTwin 仍有部分代码依赖 `./assets/...` 相对
路径；从仓库根目录启动会找不到资产，不要移动资产来解决这个问题。

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea/RoboTwin
conda activate RoboTwin

PYTHONPATH=/home/hhs/workspace/projects/lucien_guo_ws/Thea:/home/hhs/workspace/projects/lucien_guo_ws/Thea/simulation \
python -m robotwin_runtime.run \
  --task-name pick_dual_bottles \
  --task-config demo_clean \
  --seed 0 \
  --instruction "Pick up both bottles." \
  --policy-url ws://127.0.0.1:18080 \
  --action-type joint
```

runner 会自动避免让 `127.0.0.1` WebSocket 流量经过 HTTP proxy。两个终端的端口
必须一致。

## 7. 当前可以运行的实验

### 7.1 四路视觉 Observation smoke test

使用第 6 节默认命令。若出现：

```json
{"type":"observation","vision_success":true,"n_images":4}
```

说明 RoboTwin 已生成四路相机图并交给 Thea。当前 CLI 只显示图像摘要，不保存或
打开 PNG；模型内部仍收到原始图片。

当前实测的 `qwen3-max` 曾在画面存在瓶子的情况下回答“没有看到瓶子”，所以目前
只能确认视觉数据链路存在，不能确认该模型已经正确理解图像。

### 7.2 强指令测试 Tool/策略协议

为了优先验证 Tool Call，可使用更明确的 instruction：

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea/RoboTwin
conda activate RoboTwin

PYTHONPATH=/home/hhs/workspace/projects/lucien_guo_ws/Thea:/home/hhs/workspace/projects/lucien_guo_ws/Thea/simulation \
python -m robotwin_runtime.run \
  --task-name pick_dual_bottles \
  --task-config demo_clean \
  --seed 0 \
  --instruction 'Use the pick_object tool with target "both bottles" to complete the task.' \
  --policy-url ws://127.0.0.1:18080 \
  --action-type joint
```

协议链路触发后应看到：

```text
tool_call: pick_object
XPolicyLab server: Received observation
XPolicyLab server: Generated action
tool_result: actions_executed > 0, run_id=...
evaluator: process / failure / success
```

`demo_policy` 返回零值动作。即使 `actions_executed > 0`，机械臂也不会完成抓取，
因此该实验只证明动作协议和 evaluator 被触发。

### 7.3 连续运行多个 seed

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea/RoboTwin
conda activate RoboTwin

PYTHONPATH=/home/hhs/workspace/projects/lucien_guo_ws/Thea:/home/hhs/workspace/projects/lucien_guo_ws/Thea/simulation \
python -m robotwin_runtime.run \
  --episodes 5 \
  --seed 0 \
  --task-name pick_dual_bottles \
  --task-config demo_clean \
  --instruction 'Use the pick_object tool with target "both bottles" to complete the task.' \
  --policy-url ws://127.0.0.1:18080 \
  --action-type joint
```

这会依次使用 seed `0..4`。`[SUMMARY] completed=...` 统计的是 Harness 正常结束的
episode 数，不是 RoboTwin 成功率；真实成功仍以 evaluator `success` 为准。

## 8. 如何阅读终端输出

| 输出 | 含义 |
|---|---|
| `[CONNECTED] websocket policy server connected` | Thea 已连接 XPolicyLab server |
| `user_message` | 本 episode 的自然语言指令 |
| `tools_listed` | 模型可见的 Tool，正常包含 `pick_object` |
| `observation` | 当前 RoboTwin Observation 摘要 |
| `status=partial` | 有视觉但无底盘 clearance；对当前桌面任务不是错误 |
| `vision_success=true, n_images=4` | 四路相机已成功提供给模型 |
| `prompt_snapshot` | 模型上下文结构摘要，不含终端可见的原始 PNG |
| `model_response.tool_call_count=0` | 模型没有调用 Tool，机器人不会动作 |
| `tool_call name=pick_object` | 模型已选择执行策略 |
| `tool_result.actions_executed` | 本 segment 实际执行的 action 数 |
| `tool_result.run_id` | 动作结果和 evaluator evidence 的关联 ID |
| `evaluation.status=process` | 尚未成功，将自动执行下一 segment |
| `evaluation.status=success` | RoboTwin 真实成功条件已通过 |
| `evaluation.status=failure` | episode 已结束但任务未成功 |
| `done.task_status=completed` | Harness 正常结束，不等于机器人任务成功 |
| `[SUMMARY] completed=1/1` | runner 完成一个 episode，不等于成功率 `100%` |

例如：

```text
tool_call_count=0
termination_reason=model_returned_no_tool_call
task_status=completed
```

表示环境、相机、模型请求和清理流程跑通，但 `pick_object` 未调用，XPolicyLab 未执行
本次 Tool 动作，RoboTwin 任务也没有成功。

## 9. Camera 图片目前如何处理

RoboTwin 实际生成四张 PNG。Thea 将原图编码为 data URL 发给模型，终端只输出：

```json
{
  "type": "image_data_url",
  "media_type": "image/png",
  "data_char_count": 65856,
  "sha256": "..."
}
```

当前 runner 尚未提供图片落盘或实时预览参数，所以不能从终端直接打开新运行中的
相机图片。`render_freq=0` 也不会打开 SAPIEN viewer。后续可以增加
`--save-observations DIR`，但它不是当前已经完成的功能。

## 10. 如何换成真实策略

Standalone runner 只依赖 XPolicyLab WebSocket 协议。替换策略时，按对应 policy
目录的 README 启动真实 server，并保证：

- `task_name=pick_dual_bottles`；
- policy 的 `env_cfg_type` 与训练配置一致；
- server 与 runner 的 action type 兼容；
- server 与 runner 使用相同端口；
- checkpoint 与 embodiment/action 维度兼容。

换成真实策略后，建议固定至少 `5` 个 seed，同时记录每个 seed 的 `run_id`、每段
`actions_executed`、evaluator 最终状态和 RoboTwin 原生 XPolicyLab 评测结果。

## 11. 常见问题

### `RequestsDependencyWarning`

这是当前环境中 `requests` 依赖版本警告，不是任务停止原因。

### `Warp DeprecationWarning`

这是 Warp API 弃用警告，不影响当前运行。

### `InvalidProxyStatus: HTTP 502`

localhost WebSocket 被代理接管。当前 runner 会清理本地 policy URL 的代理变量；
其他客户端需要设置 `NO_PROXY=localhost,127.0.0.1`。

### `assets/objects/.../list.json` 不存在

通常是启动目录错误。真实 episode 应从以下目录启动：

```text
/home/hhs/workspace/projects/lucien_guo_ws/Thea/RoboTwin
```

不要移动 RoboTwin 资产目录。

### `KeyError: left_embodiment_config`

部署层已经按 RoboTwin 官方逻辑展开 embodiment config。若仍出现该错误，检查是否在
执行当前工作区的 `robotwin_runtime/episode.py`，以及 `PYTHONPATH` 是否正确。

### `model_returned_no_tool_call`

模型只返回文字，没有调用 `pick_object`。这不代表 WebSocket 或 SAPIEN 失败，但也
不代表任务成功。先使用第 7.2 节的强指令测试 Tool 链路，再独立验证模型的视觉和
Tool Calling 能力。

## 12. 当前明确不包含的能力

当前接入不提供：

- 新策略训练流程；
- 可完成任务的默认 checkpoint；
- camera PNG 自动保存或实时预览；
- Scene Graph 的物体检测后端；
- `qwen3-max` 视觉理解正确性的保证；
- 真实机器人控制；
- Feishu/Lark 交互入口；
- `demo_policy` 的任务成功能力。

当前最可靠的用途是逐层验证：

```text
RoboTwin 环境
  -> 四路视觉 Observation
  -> Thea/Qwen Tool 决策
  -> XPolicyLab 动作协议
  -> RoboTwin 执行与 evaluator
```

conda activate RoboTwin
cd ~/workspace/projects/lucien_guo_ws/Thea

echo "$DISPLAY"
echo "$DASHSCOPE_API_KEY"

.venv/bin/python-libero -m libero_runtime.run --gui

Task> put the black bowl on the plate