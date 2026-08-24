# Testing Patterns

**Analysis Date:** 2026-08-24

## Test Framework

- Pytest is the only repository-level test runner and uses plain Python `assert` statements plus `pytest.raises`/fixtures.
- Each public package defines its own `testpaths` in its `pyproject.toml`.
- Ruff lint and format checks are independent CI gates alongside tests.

## Run Commands

```bash
cd harness && python -m pytest -q
cd simulation && python -m pytest -q
cd lark && python -m pytest -q
python -m pytest -q robotwin_runtime/tests
python -m pytest -q robotwin_runtime/tests/test_xpolicylab.py
```

## Organization

```text
harness/tests/             # Core contracts and public boundaries
simulation/tests/          # Benchmark-neutral adapter/runtime behavior
lark/tests/                # Channel, security, routing, and lifecycle behavior
robotwin_runtime/tests/    # Concrete episode, CLI, bridge, and action conversion
```

- Files use `test_<subject>.py`; test functions describe the observable behavior.
- There are currently 23 test modules and about 184 `test_` functions across these four suites.
- Tests are generally functional/contract-oriented rather than organized into `unittest.TestCase` classes.

## Common Patterns

- Small fake classes implement public protocols directly, keeping tests provider- and simulator-independent.
- `monkeypatch` replaces environment variables, imports, clients, and deployment factories at boundaries.
- `tmp_path` creates isolated configuration, memory, and filesystem fixtures.
- Error contracts use `pytest.raises(..., match=...)` and verify fail-closed behavior.
- Event-stream tests consume `Harness.run_stream()` and assert ordered tool, evaluator, consolidation, and `done` events.
- Action conversion tests use NumPy-shaped observations/actions without starting a real simulator.

## What Is Mocked

- Model providers, network clients, MCP sessions, Lark clients, policy WebSockets, simulator task objects, and filesystem state are faked at public boundaries.
- Core context, tool registry, evaluator, and execution pipeline code is usually exercised for real.
- Heavy SAPIEN scenes, downloaded assets, GPUs, and real provider calls are intentionally excluded from ordinary unit CI.

## CI Coverage

- `.github/workflows/ci.yml` runs Harness, simulation, and Lark suites on Python 3.10, 3.11, 3.12, and 3.13.
- A release-smoke job builds and installs all three wheels, runs `pip check`, verifies imports, and checks CLI launchability.
- RoboTwin standalone tests under `robotwin_runtime/tests/` are not currently a dedicated GitHub Actions job.
- No line/branch coverage threshold or coverage report command is configured.

## Test Types

- Unit/contract tests dominate and validate schema, lifecycle, error, and conversion behavior.
- Package-level integration tests combine real Harness components with fake external dependencies.
- The current manual RoboTwin two-terminal run is the effective E2E test for SAPIEN, Qwen, XPolicyLab, and task success.
- `scripts/validate_level2_qwen.py` and `harness/tests/test_level2_qwen_validation.py` cover an opt-in real Qwen validation path.

## Adding Tests

- Put tests in the owning package's `tests/` directory.
- Prefer the smallest fake that implements the relevant public protocol.
- Assert structured results/events rather than private call sequences unless the protocol order itself is the contract.
- For physical integrations, test protocol conversion and cleanup without hardware, then document a separate E2E validation command.

---

*Testing analysis: 2026-08-24*
*Update when CI, suites, or coverage policy changes.*
