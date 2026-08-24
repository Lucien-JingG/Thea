# Codebase Structure

**Analysis Date:** 2026-08-24

## Directory Layout

```text
Thea/
├── harness/             # Provider-neutral embodied-agent orchestration core
│   ├── runtime/         # Task loop, execution pipeline, hooks, action segments
│   ├── context/         # Prompt layers, observations, snapshots, compaction
│   ├── tools/           # Tool schemas, registry, execution evidence
│   ├── evaluation/      # Hidden post-execution evaluator contract
│   ├── world/           # Observation, safety, embodiment, scene graph
│   ├── memory/          # Task notes and durable memory contracts
│   ├── models/          # Provider adapters and normalized responses
│   └── tests/           # Harness contract tests
├── simulation/          # Optional benchmark-neutral simulation package
├── lark/                # Optional Feishu/Lark interaction channel
├── robotwin_runtime/    # Concrete Thea + RoboTwin + XPolicyLab deployment
├── RoboTwin/            # Nested benchmark, assets, tasks, and XPolicyLab checkout
├── configs/             # Experiment configuration
├── examples/            # Physical robot port template
├── scripts/             # Validation utilities
├── docs/                # Public documentation and local experiment reports
├── install.sh           # Package/environment installer
└── run.sh               # Public launcher
```

## Directory Purposes

**`harness/`:**
- Source of truth for agent orchestration and public provider contracts.
- Important files are `harness/runtime/core.py`, `harness/runtime/agentic_loop.py`, `harness/protocols.py`, and `harness/__init__.py`.
- New provider-neutral behavior belongs here only when it is not RoboTwin-, Lark-, or hardware-specific.

**`simulation/`:**
- Normalizes benchmark episodes, observation projection, action tools, and evaluator evidence.
- Add a benchmark adapter under `simulation/thea_simulation/adapters/` and matching tests under `simulation/tests/`.

**`robotwin_runtime/`:**
- Holds the current deployment composition, episode loader, XPolicyLab protocol conversion, and CLI.
- `factory.py` is the integration seam; `episode.py` owns RoboTwin setup; `xpolicylab.py` owns policy RPC/action conversion; `run.py` owns CLI lifecycle.

**`RoboTwin/`:**
- Large external/nested codebase containing assets, benchmark tasks, robot configuration, data scripts, and XPolicyLab.
- Task success logic lives in `RoboTwin/envs/<task_name>.py`.
- XPolicyLab-specific changes must also follow `RoboTwin/XPolicyLab/AGENTS.md`.

**`lark/`:**
- Isolates authorization, message routing, sessions, streaming presentation, and image transport for Feishu/Lark.
- It should compose a Harness factory rather than add channel logic to the core.

**`docs/`:**
- Sphinx/MyST documentation plus current feasibility, implementation, validation, and standalone experiment notes.

## Key File Locations

**Entry Points:**
- `run.sh` — portable launcher.
- `harness/cli.py` — Harness terminal mode.
- `lark/server.py` — channel server.
- `robotwin_runtime/run.py` — standalone RoboTwin experiment.

**Configuration:**
- `.env.example` — environment variable names, never secret values.
- `harness/config.example.yaml` — portable core configuration.
- `configs/robotwin_standalone.yaml` — current experiment defaults.
- `RoboTwin/env_cfg/` — robot, camera, task, and evaluation configuration.

**Current Robot Flow:**
- `robotwin_runtime/factory.py` — wires every concrete boundary.
- `simulation/thea_simulation/runtime.py` — tool/evidence/evaluator bridge.
- `simulation/thea_simulation/adapters/robotwin.py` — camera and episode normalization.
- `robotwin_runtime/xpolicylab.py` — WebSocket protocol and action conversion.
- `RoboTwin/envs/pick_dual_bottles.py` — default task and success condition.

## Naming Conventions

- Python modules and functions use `snake_case`; classes and protocol types use `PascalCase`; constants use `UPPER_SNAKE_CASE`.
- Tests are named `test_<subject>.py` inside package-local `tests/` directories.
- Package `__init__.py` files define deliberate public import surfaces.
- YAML experiment names use descriptive `snake_case` identifiers such as `robotwin_standalone.yaml` and `demo_clean.yml`.

## Where to Add New Code

- New generic model, tool, context, memory, safety, or evaluator behavior: matching `harness/` subpackage plus `harness/tests/`.
- New simulator benchmark: `simulation/thea_simulation/adapters/` plus `simulation/tests/`.
- New concrete robot deployment: a separate deployment package following `examples/port-template/`; avoid importing robot SDKs into `harness/`.
- New RoboTwin task wiring: `RoboTwin/envs/`, `RoboTwin/env_cfg/`, then compose the tool/policy in `robotwin_runtime/factory.py`.
- New channel behavior: `lark/` plus `lark/tests/`.

## Special Directories

- `.venv/`, `.pytest_cache/`, package `*.egg-info/`, and generated documentation builds are local artifacts, not architecture.
- `RoboTwin/` is approximately 16 GB because it includes assets/data and contains its own `.git`; treat it as a nested dependency with separate history.
- `.planning/codebase/` contains this generated codebase map.

---

*Structure analysis: 2026-08-24*
*Update when package or deployment boundaries move.*
