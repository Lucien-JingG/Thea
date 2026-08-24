# Architecture

**Analysis Date:** 2026-08-24

## Pattern Overview

**Overall:** Provider-neutral hexagonal orchestration core with deployment adapters and an event-streaming agentic loop.

**Key Characteristics:**

- The Harness owns orchestration, not robot drivers or learned control policies.
- Public `Protocol` boundaries invert dependencies for models, memory, observation, scene graphs, evaluators, and resources.
- Each turn refreshes physical evidence, requests one model decision, executes at most one selected tool, and publishes evaluation evidence.
- Physical completion is evaluator-driven rather than inferred from model prose.
- Simulation and Lark depend inward on Harness; Harness does not import either package.

## Conceptual Layers

**Interaction Layer:**
- `harness/terminal/` and `lark/` accept instructions, stream events, support replanning/cancellation, and present results.
- `robotwin_runtime/run.py` is the experiment-specific terminal entry point.

**Agentic Orchestration Layer:**
- `harness/runtime/core.py` composes dependencies and resource lifetimes.
- `harness/runtime/agentic_loop.py` controls task/turn budgets, model decisions, one-tool-per-turn execution, cancellation, and final outcomes.
- `harness/runtime/execution.py` and `harness/runtime/action_segments.py` apply pre/post hooks, evaluation, and resumable action segments.

**Context and Knowledge Layer:**
- `harness/context/` separates resident, refreshed, accumulated, observation, and transient tool-result context.
- `harness/skills/`, `harness/memory/`, and `harness/world/scene_graph.py` provide task procedures, experience, and ref-addressable world state.
- Context compaction limits history without discarding current physical evidence.

**Capability and Safety Layer:**
- `harness/tools/` validates model arguments, executes Python or MCP tools, and normalizes results.
- `harness/world/safety.py` and `harness/runtime/hooks.py` enforce deterministic checks before physical execution.
- `harness/evaluation/` runs a hidden evaluator after configured tools and publishes `process`, `success`, or `failure` verdicts.

**Deployment Adapter Layer:**
- `simulation/thea_simulation/runtime.py` maps named tools to benchmark policies/action chunks and retains run-scoped evidence.
- `simulation/thea_simulation/adapters/robotwin.py` converts RoboTwin observations and steps into benchmark-neutral contracts.
- `robotwin_runtime/` builds the concrete episode and connects XPolicyLab as the low-level action policy.

**Robot/Policy Layer:**
- `RoboTwin/envs/` owns scene setup, dynamics, stepping, and task-native success checks.
- `RoboTwin/XPolicyLab/` owns learned policy adapters and the WebSocket inference server.

## Task-to-Action Data Flow

1. `robotwin_runtime/run.py` loads `.env` and `configs/robotwin_standalone.yaml` and builds one Harness.
2. `robotwin_runtime/factory.py` creates a RoboTwin episode, XPolicyLab client, model-visible `pick_object` tool, observation provider, and evaluator.
3. `Harness.run_stream()` adds the instruction, refreshes current observation/context, and sends Qwen the tool schema plus four camera views.
4. If Qwen returns `pick_object(target=...)`, the Harness validates it and executes only that first selected call.
5. `XPolicyLabActionPolicy.actions()` converts the latest RoboTwin observation to XPolicyLab v1.0 and requests an action chunk.
6. Returned arm and gripper actions are flattened into RoboTwin `qpos` (or mapped to end-effector actions) and stepped through SAPIEN.
7. `SimulationRuntime` stores execution evidence under a unique `run_id`.
8. `SimulationTaskEvaluator` maps RoboTwin state to `success`, `failure`, or `process`.
9. For a `process` verdict, configured segment execution repeats up to `evaluation.max_segments`; otherwise control returns to the model or task terminates.
10. The runner emits structured events and closes policy/simulator resources in reverse ownership order.

## Key Abstractions

- `Harness`: dependency composition root and session/task lifecycle owner.
- `ModelProtocol`: provider-independent model decision boundary.
- `ToolRegistry`: single catalog for local, MCP, skill, and hidden evaluator tools.
- `ObservationProvider`: refreshes per-turn multimodal physical evidence.
- `SimulationEpisode`: benchmark-independent reset/observe/step/close contract.
- `SimulationToolSpec`: model-visible named capability backed by a policy/action chunk.
- `EvaluatorProtocol`: deterministic post-condition judgment boundary.
- `RuntimeResource`: explicit cleanup contract for simulator and policy clients.

## Entry Points

- `run.sh`: public terminal, channel, simulation, and robot launcher.
- `harness/cli.py`: Harness-only CLI entry point (`thea-cli`).
- `lark/server.py`: Feishu/Lark service entry point (`thea-lark`).
- `robotwin_runtime/run.py`: current Thea + RoboTwin standalone experiment.
- `robotwin_runtime/factory.py`: importable concrete deployment factory.

## Error Handling and Safety

- Configuration and schema errors fail before execution where possible.
- Provider failures, abnormal stop reasons, empty action chunks, dimension mismatches, cancellation, and exhausted budgets become structured task outcomes.
- Policy exceptions are converted into terminal tool results in `robotwin_runtime/factory.py`.
- Safety hooks sit below the model, but emergency stops, actuator limits, and collision avoidance remain deployment/hardware responsibilities.
- The nested RoboTwin implementation is still sensitive to working directory and asset paths.

---

*Architecture analysis: 2026-08-24*
*Update when the agentic loop or deployment boundaries change.*
