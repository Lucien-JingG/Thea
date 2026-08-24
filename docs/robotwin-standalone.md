# RoboTwin Standalone 接入

本文说明如何在当前仓库中启动不依赖 Feishu/Lark 的 Thea + RoboTwin + XPolicyLab 闭环。

## 运行边界

运行链路是：

```text
Qwen -> Thea Harness -> pick_object(target)
     -> SimulationRuntime -> XPolicyLab WebSocket
     -> RoboTwinEpisode -> RoboTwin/SAPIEN
```

`robotwin_runtime/episode.py` 负责真实任务环境，`xpolicylab.py` 负责观测和动作协议，`factory.py` 注册 Tool，`run.py` 负责 Standalone CLI。通用 `harness/` 和 `simulation/` API 不需要修改。

## 1. 准备 RoboTwin 环境

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea
conda activate RoboTwin
python -m pip install -e './harness[openai]'
python -m pip install -e './simulation'
```

如果不安装 editable 包，也可以从仓库根目录运行时使用 `PYTHONPATH=simulation`。RoboTwin 本身仍需按其官方文档安装 SAPIEN、OpenCV、任务依赖和资产；`RoboTwin/` 目录必须包含 `envs/`、`env_cfg/task_config/` 和 `assets/`。

可先做不创建仿真场景的检查：

```bash
PYTHONPATH=simulation python -m robotwin_runtime.run --check
```

检查通过只说明 Thea 配置、任务文件、任务 YAML 和 policy URL 可解析，不代表 policy server 已启动，也不代表 SAPIEN 资产完整。

## 2. 启动 XPolicyLab policy server

保持第一个终端运行 server：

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

看到 `[Model] Model successfully initialized` 后不要关闭该终端。训练策略替换时，只需把 `policy_name/ckpt_setting` 等参数换成其官方部署命令，Standalone runner 的 WebSocket 协议保持不变。

## 3. 启动 Thea Standalone runner

在第二个终端运行：

```bash
cd /home/hhs/workspace/projects/lucien_guo_ws/Thea
conda activate RoboTwin
PYTHONPATH=simulation \
python -m robotwin_runtime.run \
  --task-name pick_dual_bottles \
  --task-config demo_clean \
  --seed 0 \
  --instruction "Pick up both bottles." \
  --policy-url ws://127.0.0.1:18080 \
  --action-type joint
```

runner 会读取 `configs/robotwin_standalone.yaml` 和仓库根目录 `.env`。Qwen provider 使用 `DASHSCOPE_API_KEY`，模型名可由 `QWEN_MODEL` 覆盖。输出为 JSON Lines 事件流，包含 `pick_object` Tool 调用、`run_id`、`actions_executed`、evaluator 的 `process/success/failure` 和最终 `done` 状态。

需要在 Python 中嵌入单 episode 时，可直接使用同一默认配置：

```python
from robotwin_runtime import run_episode

for event in run_episode(
    "pick_dual_bottles",
    "demo_clean",
    0,
    "Pick up both bottles.",
    "ws://127.0.0.1:18080",
):
    print(event)
```

若要连续运行多个 seed：

```bash
PYTHONPATH=simulation python -m robotwin_runtime.run \
  --episodes 5 \
  --seed 0 \
  --task-name pick_dual_bottles \
  --task-config demo_clean \
  --policy-url ws://127.0.0.1:18080 \
  --action-type joint
```

## 是否需要显示环境

默认不需要桌面窗口。部署层会把 RoboTwin task config 强制设置为：

```text
render_freq=0
eval_video_log=false
collect_data=false
eval_mode=true
```

这会关闭 viewer 更新、视频和轨迹写盘，但 SAPIEN、渲染后端、模型资产仍必须安装。若宿主机的 SAPIEN 构建必须使用 EGL/GLX，按 RoboTwin 官方安装方式配置对应运行库；`render_freq=0` 不会替代这些底层依赖。

## 首次验收标准

使用 `demo_policy` 时，零动作导致任务失败是正常的。首轮只验收以下边界：

1. policy server 能完成 `prepare_case -> reset -> update_obs -> get_action -> trial_end`。
2. Thea 模型能看到并调用 `pick_object(target)`。
3. 双臂 action 能转换为 RoboTwin 扁平 `qpos`，错误维度会被拒绝。
4. evaluator 能返回 `process` 或 `failure`，并在 `max_segments=8` 内结束。
5. Harness.close() 能关闭 WebSocket client 和 RoboTwin `close_env()`。

真正训练好的策略接入后，再固定至少 5 个 seed 记录成功率，并和 RoboTwin 原生 XPolicyLab 评测结果比较。

## 常见问题

- `InvalidProxyStatus: HTTP 502`：不要让本机 WebSocket 经过 HTTP proxy。runner 对 `127.0.0.1/localhost/::1` 会自动清除大小写两套 proxy 变量；手动启动其它客户端时可使用 `env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY ...`。
- `KeyError: 'sim'`：这是旧版 `demo_policy.get_batch_size()` 对 RoboTwin 单环境 profile 的假设冲突。当前仓库的 `RoboTwin/XPolicyLab/policy/demo_policy/model.py` 已对缺少 `config.sim` 的单环境 profile 使用 `batch_size=1`。
- `ModuleNotFoundError: thea_simulation`：在当前仓库根目录执行 `python -m pip install -e './simulation'`，或临时设置 `PYTHONPATH=simulation`。
- `Episode ... No valid instructions found`：`demo_clean` 没有生成语言描述时，runner 会回退到 `task_name`/CLI instruction；这不影响协议 smoke test。
