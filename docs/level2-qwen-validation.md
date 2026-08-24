# Thea 第二级真实 Qwen 接入

本级验证的目标不是运行物理仿真，而是证明以下闭环确实使用了真实模型：

```text
Qwen 第一次决策
  -> Thea 暴露 inspect_object Tool Schema
  -> Qwen 生成 Tool Call
  -> Thea 校验并执行确定性 Tool
  -> Tool Result 回写模型上下文
  -> Qwen 第二次决策读取结果并停止调用 Tool
  -> 脚本自动验收
```

所有命令都从 Thea 仓库根目录执行。当前 shell 带有 ROS 的
`PYTHONPATH`，所以命令统一使用 `env -u PYTHONPATH` 隔离它。

本流程仅使用 Thea 仓库中的 `.venv`、`.env`、Harness 和验证脚本，不读取、
导入或启动任何其他工作区。

## 第 1 步：准备 Thea 自己的模型配置

从本仓库模板创建本地配置：

```bash
cp .env.example .env
```

然后编辑 Thea 根目录的 `.env`，至少填写以下三项：

```dotenv
DASHSCOPE_API_KEY=你的 DashScope API Key
QWEN_MODEL=qwen3-max
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

这一步把模型凭据和 Provider 参数归 Thea 自己管理。`.gitignore` 已忽略 `.env`
和 `.env.*`，但保留无凭据的 `.env.example` 作为配置契约。

## 第 2 步：安装模型 Provider

```bash
env -u PYTHONPATH .venv/bin/python -m pip install -e './harness[openai]'
```

这一步安装 `openai` SDK。Thea 的 `qwen` Provider 使用该 SDK 请求
DashScope 的 OpenAI-compatible Chat Completions 接口。安装它不会调用模型，
也不会消耗 Token。

确认 SDK 可导入：

```bash
env -u PYTHONPATH .venv/bin/python -c \
  "import openai; print('openai', openai.__version__)"
```

## 第 3 步：离线检查验收逻辑

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -q \
  harness/tests/test_level2_qwen_validation.py
```

这一步使用脚本模型，不访问网络。它检查新增脚本能正确识别两轮决策、
一次 Tool Call、一次 Tool Result，以及 `model_returned_no_tool_call` 终止状态。
先跑它是为了把“验收脚本自身有错误”和“真实 API 接入有错误”分开。

预期结果是 `2 passed`。

## 第 4 步：使用 Thea 的配置跑一次

```bash
env -u PYTHONPATH .venv/bin/python scripts/validate_level2_qwen.py --runs 1
```

脚本默认读取由自身文件位置确定的 Thea 根目录 `.env`，不依赖启动时的当前目录，
也不搜索其他仓库。它读取 `DASHSCOPE_API_KEY`、`QWEN_MODEL` 和
`QWEN_BASE_URL`，只检查 Key 是否存在，不打印 Key。若配置的是完整
`.../chat/completions` URL，脚本会自动转换成 OpenAI SDK 所需的 `/v1` API
根地址。

每次运行都会在 Tool 内生成一个随机 `verification_code`。第一次模型请求中没有
该值；只有 Thea 真正执行 Tool 并把 Tool Result 写回上下文后，第二次模型请求
才能看到它。因此最终回答包含该随机值，是“结果确实回写”的可验证证据。

成功时事件摘要应具备以下形状：

```text
tools_listed ... inspect_object
model_response turn=1 tool_call_count=1
tool_call ... inspect_object ... bottle_1
tool_result ... success=True
model_response turn=2 tool_call_count=0
done status=completed reason=model_returned_no_tool_call turns=2
PASS
Summary: 1/1 passed
```

## 第 5 步：做稳定性复现

单次通过后再运行：

```bash
env -u PYTHONPATH .venv/bin/python scripts/validate_level2_qwen.py --runs 10
```

每次通常产生两次模型 API 请求。`10/10 passed` 才说明 Tool Calling 和结果回写
在当前模型上具有基本稳定性；若只是 `1/1`，只能称为 smoke test。

## 参数覆盖

模型名和 API 根地址优先使用命令行，其次使用 Thea `.env` 中的环境变量：

```bash
env -u PYTHONPATH .venv/bin/python scripts/validate_level2_qwen.py \
  --model qwen3-max \
  --max-tokens 1024 \
  --max-turns 3 \
  --failure-budget 2 \
  --runs 1
```

退出码为 `0` 表示全部验收通过，`1` 表示闭环运行了但断言失败，`2` 表示
`.env` 或 Key 等启动条件不满足。
