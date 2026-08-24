# Codebase Concerns

**Analysis Date:** 2026-08-24

## Highest-Risk Gaps

**A completed Harness task is not necessarily a successful robot task:**
- `harness/runtime/agentic_loop.py` treats a normal model response with no tool call as task completion.
- In the current RoboTwin experiment this can produce `task_status=completed` without executing an action; callers must inspect `termination_reason`, evaluator events, and `task_success`.
- Keep benchmark success metrics separate from Harness stream completion, or tighten the deployment's terminal success policy.

**The default policy cannot complete the benchmark:**
- The documented `demo_policy` returns dimensionally valid zero actions and is only an infrastructure smoke test.
- Real `pick_dual_bottles` success requires a trained, checkpoint-compatible XPolicyLab policy.
- Make checkpoint identity, action type, embodiment, camera contract, and task seed part of every evaluation record.

**Real E2E execution is outside CI:**
- GitHub Actions does not provision SAPIEN, RoboTwin assets, GPU rendering, a Qwen credential, or an XPolicyLab server.
- `robotwin_runtime/tests/` also lacks a dedicated CI job.
- Add a lightweight job for the pure bridge tests and a separately scheduled hardware/GPU smoke test for the full chain.

## Fragile Integration Areas

**Working-directory-dependent RoboTwin assets:**
- Current documentation requires launching from `Thea/RoboTwin` because parts of RoboTwin resolve `./assets/...` relative to the process directory.
- Launching from the repository root can fail despite valid configuration.
- Prefer absolute root propagation inside RoboTwin or enforce/validate the working directory in the launcher.

**Nested 16 GB repository and separate Git history:**
- `RoboTwin/` contains its own `.git` and large assets/data, while the outer repository currently sees it as untracked content.
- Changes can be committed to the wrong repository or omitted from handoff.
- Define whether RoboTwin is a submodule, vendored checkout, or external prerequisite and document version pinning.

**Cross-system action contract:**
- `robotwin_runtime/xpolicylab.py` must align joint dimensions, gripper dimensions, action type, camera keys, RGB order, frequency, and embodiment metadata.
- A mismatch can fail at runtime or drive the wrong control representation.
- Preserve the dimension checks and XPolicyLab RGB/path rules in `RoboTwin/XPolicyLab/AGENTS.md`; add fixtures for every supported embodiment/action type.

**Relative configuration composition:**
- RoboTwin task YAML expands robot and camera catalogs dynamically in `robotwin_runtime/episode.py`.
- Upstream config schema changes can break setup without changes to Thea.
- Pin a RoboTwin revision and run `--check` plus a reset/observation smoke test after upgrades.

## Model and Perception Risks

**Vision transport is proven more strongly than vision understanding:**
- Four PNG camera views can reach Qwen, but current experiment notes report cases where the model did not recognize visible bottles.
- `vision_success=true` proves encoding/transport, not grounding quality.
- Maintain a small labeled visual validation set and score target identification/tool selection separately from policy execution.

**High-level capability surface is currently narrow:**
- `robotwin_runtime/factory.py` publishes only `pick_object(target)` for the default experiment.
- New tasks need meaningful named skills/tools or a task-conditioned policy capable of the whole task behind one tool.
- Avoid presenting arbitrary task instructions when the registered tools cannot express them.

## Safety and Security

**Harness safety is not a hardware safety controller:**
- Prompt rules and pre-execution hooks do not replace collision avoidance, actuator limits, workspace fences, authorization, or emergency stops.
- The physical robot port template still contains explicit `NotImplementedError` boundaries.
- A real deployment must implement and independently validate those controls below the model/tool layer.

**Trusted runtime configuration can start external processes/services:**
- MCP and deployment YAML are operator-trusted inputs.
- Restrict who can edit production config, keep secrets in environment-specific secret storage, and avoid loading unreviewed MCP servers.

**Channel exposure requires strict authorization:**
- Lark supports physical tools and images; configuration mistakes could expose capabilities or local files.
- Existing tests fail closed for missing auth and image allowlists; retain those defaults and add deployment-specific access reviews.

## Performance and Scaling

- Each physical turn can encode four PNG views and send them to a remote multimodal model; latency and token/image costs are not currently benchmarked.
- An action segment makes at least one WebSocket observation/action round trip and may execute many simulator steps; up to eight segments can repeat automatically.
- Harness instances serialize active tasks with a lock. Concurrency is achieved with separate Harness/simulator/policy instances, which is GPU- and memory-intensive.
- Measure model latency, policy latency, simulator step rate, segment count, and success rate separately before scaling evaluations.

## Test Coverage Priorities

1. Add `robotwin_runtime/tests/` to CI without importing heavy simulator dependencies.
2. Add an integration test proving `process -> process -> success` segment continuation and evidence correlation for the concrete factory.
3. Add a failure test for wrong working directory/assets and actionable diagnostics.
4. Add recorded observation/action fixtures from a trained policy, including invalid dimension and empty chunk cases.
5. Add an evaluator-level metric that cannot count `model_returned_no_tool_call` as benchmark success.

---

*Concerns audit: 2026-08-24*
*Update as deployment gaps and E2E validation mature.*
