# External Integrations

**Analysis Date:** 2026-08-24

## Model Providers

- Anthropic is supported through the optional `anthropic` dependency and `harness/models/anthropic_adapter.py`.
- OpenAI-compatible providers are supported through `harness/models/openai_adapter.py` and `harness/models/providers.py`.
- The current RoboTwin deployment selects Qwen through DashScope in `configs/robotwin_standalone.yaml`.
- Credentials are read from environment variables documented in `.env.example`; secret values belong only in the gitignored `.env`.

## Tool and Capability Servers

- MCP servers are operator-configured under `servers` and managed by `harness/mcp/client.py`.
- The Harness imports remote MCP definitions into the same `ToolRegistry` used by local Python tools.
- Runtime YAML and MCP process configuration are trusted deployment inputs; they are not sandboxed by the Harness.

## Robot and Simulator Integrations

- RoboTwin 2.0 is embedded as the nested `RoboTwin/` checkout. `robotwin_runtime/episode.py` imports task classes dynamically from `RoboTwin/envs/` and owns episode setup/cleanup through the adapter.
- `thea-simulation` defines benchmark-neutral episode, observation, action-tool, and evaluator boundaries in `simulation/thea_simulation/runtime.py`.
- LIBERO has a parallel adapter in `simulation/thea_simulation/adapters/libero.py`; it is not used by the current RoboTwin standalone flow.
- XPolicyLab is an external low-level policy service. `robotwin_runtime/xpolicylab.py` sends `vision`, `state`, `instruction`, `env_idx`, and `frequency` over WebSocket and converts returned joint/end-effector chunks to RoboTwin actions.
- The default endpoint is `ws://127.0.0.1:18080`; local traffic is explicitly removed from inherited HTTP proxy settings in `robotwin_runtime/run.py`.

## Feishu/Lark Channel

- `lark/` provides optional terminal-to-chat deployment through Lark WebSocket or webhook transport.
- App identity and authorization use `LARK_APP_ID`, `LARK_APP_SECRET`, and an explicit allowed-open-id configuration.
- Channel-specific tools include session-aware `query_user` and `notify_user`; they still execute through the same Harness tool boundary.
- Local and remote image delivery is allowlisted and validated in `lark/image_transport.py` and covered by `lark/tests/test_security.py`.

## Persistence and Observability

- There is no database in the core repository.
- Durable memory is file-backed when configured through `harness/memory/store.py`; standalone defaults can use null memory.
- Structured task events and run logs are emitted locally; the RoboTwin runner writes JSON Lines to stdout and hashes image payloads instead of printing base64 data.
- No external error-tracking or analytics service is configured.

## CI/CD and Documentation

- GitHub Actions runs tests, linting, formatting, builds, install smoke checks, and documentation publishing through `.github/workflows/`.
- Documentation publishing targets the project GitHub Pages repository and uses the GitHub secret `THEA_DOCS_DEPLOY_TOKEN` when available.

## Current Experiment Contract

1. Start an XPolicyLab WebSocket policy server from `RoboTwin/XPolicyLab/`.
2. Start `robotwin_runtime.run` with matching task, action type, host, and port.
3. The runner calls DashScope/Qwen for the high-level tool decision.
4. Only a selected `pick_object` tool call reaches XPolicyLab and the RoboTwin simulator.
5. RoboTwin's native `check_success()` is the source of truth for completion.

---

*Integration audit: 2026-08-24*
*Update when adding or removing providers, robot backends, or channels.*
