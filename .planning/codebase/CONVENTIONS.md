# Coding Conventions

**Analysis Date:** 2026-08-24

## Naming Patterns

- Python files, functions, parameters, and variables use `snake_case`.
- Public classes, dataclasses, and protocols use `PascalCase`, with descriptive suffixes such as `Protocol`, `Provider`, `Runtime`, `Outcome`, and `Error`.
- Internal helpers and state use a leading underscore; module constants use `UPPER_SNAKE_CASE`.
- Tests use `test_<behavior>.py` and `test_<expected_behavior>()` names.

## Code Style

- Target Python is 3.10; use modern annotations, `from __future__ import annotations`, built-in generics, unions with `|`, and `dataclass` where state has a clear contract.
- Ruff is authoritative for linting, import sorting, modernization, and formatting.
- Maximum formatter width is 88; lint rule `E501` is ignored so long prose/schema lines can remain readable.
- Prefer double-quoted strings, four-space indentation, trailing commas in multiline structures, and explicit return types on public functions.

## Import Organization

1. Standard library imports.
2. Third-party packages.
3. Project package imports.
4. Local deployment imports when needed.

- Separate groups with blank lines and let Ruff sort within groups.
- Use `TYPE_CHECKING` for imports that would create heavyweight runtime dependencies.
- Keep the core dependency direction inward: `harness` must not import `lark`, `thea_simulation`, RoboTwin, or robot SDKs.

## API and Module Design

- Define external seams with `typing.Protocol` and small method surfaces in `harness/protocols.py` or the owning package.
- Compose concrete dependencies in factory/composition-root modules instead of branching on providers inside the agentic loop.
- Package `__init__.py` files explicitly re-export supported public symbols through `__all__`.
- Keep heavyweight simulator imports deferred so Harness-only installation remains usable.
- Use immutable `@dataclass(frozen=True, slots=True)` value objects for transitions, evidence, and verdicts where mutation is not part of the contract.

## Error Handling

- Raise `TypeError`, `ValueError`, `KeyError`, or a narrow custom error for invalid configuration, protocol shape, and invariant violations.
- Catch errors at process/task/deployment boundaries and convert them into structured events or tool results.
- Preserve exception type names in diagnostics but do not expose secret values or binary payloads.
- Cleanup must be idempotent; owned resources close in reverse order, and `finally` protects simulator/policy shutdown.
- Expected physical outcomes use normalized result dictionaries and evaluator exit codes rather than exceptions.

## Tool and Event Contracts

- Tool definitions require name, description, JSON input schema, and normalized result mapping.
- Execute at most one model-selected tool per turn; rejected extra calls receive explicit unexecuted results.
- Every fully consumed task stream ends with exactly one `done` event.
- Physical action tools attach a `run_id`; evaluator evidence is keyed by that identifier.
- Binary images remain in model context but terminal/log views replace them with metadata and hashes.

## Comments and Documentation

- Module and public API docstrings explain ownership and boundary semantics.
- Comments primarily document rationale, lifecycle, or compatibility constraints.
- Use real repository paths in architecture/deployment documentation.
- Keep secrets out of docs; name environment variables without copying values.

## Change Placement

- Provider-neutral logic belongs in `harness/`.
- Benchmark normalization belongs in `simulation/`.
- RoboTwin/XPolicyLab policy and asset assumptions belong in `robotwin_runtime/` or the nested `RoboTwin/` checkout.
- Interaction-channel assumptions belong in `lark/`.
- Match each behavior change with a focused package-local pytest.

---

*Convention analysis: 2026-08-24*
*Update when public patterns or lint rules change.*
