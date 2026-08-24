# Technology Stack

**Analysis Date:** 2026-08-24

## Languages

- Python 3.10+ is the primary language for the Harness, channel, simulation adapters, and RoboTwin deployment bridge.
- Bash drives installation, launch, data collection, and RoboTwin/XPolicyLab evaluation scripts.
- YAML and JSON define Harness configuration, RoboTwin scenes, embodiment metadata, and policy protocol settings.

## Runtime and Packaging

- The repository contains three independently installable setuptools packages: `harness/pyproject.toml`, `simulation/pyproject.toml`, and `lark/pyproject.toml`.
- `thea-harness` is provider-neutral and is the inward dependency; `thea-simulation` and `thea-lark` depend on it.
- The local RoboTwin experiment adds the repository package `robotwin_runtime/` and the nested external checkout `RoboTwin/`.
- No lockfile is committed; dependency compatibility is expressed as bounded ranges in each `pyproject.toml`.

## Core Frameworks and Libraries

- `anyio` and `mcp` support tool-server integration in `harness/mcp/`.
- Anthropic and OpenAI-compatible optional clients back the model boundary in `harness/models/`; Qwen uses the OpenAI-compatible DashScope endpoint.
- `PyYAML` and `python-dotenv` load deployment configuration and secrets.
- `FastAPI`, `uvicorn`, `httpx`, `lark-oapi`, and `cryptography` implement the optional Feishu/Lark channel.
- SAPIEN and RoboTwin provide the simulator and benchmark task implementation, but remain deployment-owned rather than Harness dependencies.
- XPolicyLab communicates through a WebSocket policy protocol and returns continuous robot action chunks.

## Development Tooling

- `pytest>=7,<10` is used across all maintained packages.
- `ruff>=0.12,<1` enforces Python 3.10 syntax, import sorting, lint rules `E,F,I,UP,B`, and an 88-column formatter.
- GitHub Actions tests Python 3.10 through 3.13 and builds wheels for the three public packages.
- Sphinx/MyST builds the documentation under `docs/`.

## Configuration

- `harness/config.example.yaml` is the portable Harness reference configuration.
- `configs/robotwin_standalone.yaml` selects Qwen, context budgets, evaluator rules, task, seed, action type, and policy URL for the current experiment.
- `.env` is gitignored and holds provider credentials; `.env.example` documents variable names such as `DASHSCOPE_API_KEY`, `QWEN_MODEL`, and `QWEN_BASE_URL`.
- RoboTwin scene and robot configuration lives under `RoboTwin/env_cfg/`.

## Platform Requirements

- Harness-only use is portable across Python 3.10+ environments.
- The current RoboTwin path requires Linux, a compatible GPU/render stack, SAPIEN, downloaded RoboTwin assets, and a RoboTwin/XPolicyLab environment.
- The standalone experiment uses two processes: an XPolicyLab policy server and `python -m robotwin_runtime.run`.

---

*Stack analysis: 2026-08-24*
*Update after major dependency or deployment changes.*
