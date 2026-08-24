#!/usr/bin/env python3
"""Validate a real Qwen -> Thea -> Tool -> Qwen agentic loop."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from harness import BuiltinTool, Harness, ToolRegistry


TOOL_NAME = "inspect_object"
OBJECT_REF = "bottle_1"
OBJECT_LOCATION = "storage_bin_B"
DEFAULT_MODEL = "qwen3-max"
DEFAULT_MAX_TOKENS = 1024
DEFAULT_MAX_TURNS = 3
DEFAULT_FAILURE_BUDGET = 2
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV_PATH = REPOSITORY_ROOT / ".env"

INSTRUCTION = """Run the level-2 model/tool integration check.

Requirements:
1. You must call inspect_object exactly once with ref set to bottle_1.
2. Treat the tool result as the only source of the object's location and
   verification_code. Do not guess either value.
3. After the tool succeeds, do not call another tool.
4. Finish with a concise answer that contains the exact location and exact
   verification_code returned by the tool.
"""


@dataclass(frozen=True)
class ValidationReport:
    """Machine-checkable result for one real or fake model run."""

    events: tuple[dict[str, Any], ...]
    failures: tuple[str, ...]
    final_text: str

    @property
    def passed(self) -> bool:
        return not self.failures


def normalize_openai_base_url(value: str | None) -> str | None:
    """Convert an optional Chat Completions URL to the SDK's API root URL."""
    url = str(value or "").strip().rstrip("/")
    if not url:
        return None
    suffix = "/chat/completions"
    if url.lower().endswith(suffix):
        url = url[: -len(suffix)].rstrip("/")
    return url


def build_runtime_config(
    *,
    model: str,
    base_url: str | None,
    max_tokens: int,
) -> dict[str, Any]:
    """Build the smallest real-provider Harness configuration."""
    llm: dict[str, Any] = {
        "provider": "qwen",
        "api_key_env": "DASHSCOPE_API_KEY",
        "model": model,
        "max_tokens": max_tokens,
    }
    if base_url:
        llm["base_url"] = base_url
    return {
        "servers": [],
        "llm": llm,
        "context": {"compaction": {"enabled": False}},
    }


def build_inspection_registry(
    verification_code: str,
) -> tuple[ToolRegistry, list[dict[str, str]]]:
    """Create the deterministic tool and a private execution tracker."""
    invocations: list[dict[str, str]] = []

    def inspect_object(ref: str) -> dict[str, Any]:
        invocations.append({"ref": ref})
        if ref != OBJECT_REF:
            return {
                "success": False,
                "reason": f"Unknown object ref: {ref}",
            }
        return {
            "success": True,
            "ref": ref,
            "location": OBJECT_LOCATION,
            "verification_code": verification_code,
        }

    registry = ToolRegistry()
    registry.register(
        BuiltinTool(
            name=TOOL_NAME,
            description=(
                "Inspect one known object and return its authoritative current "
                "location and verification code."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "ref": {
                        "type": "string",
                        "enum": [OBJECT_REF],
                        "description": "Stable object reference to inspect.",
                    }
                },
                "required": ["ref"],
                "additionalProperties": False,
            },
            fn=inspect_object,
        )
    )
    return registry, invocations


def assess_events(
    events: list[dict[str, Any]],
    *,
    verification_code: str,
    invocations: list[dict[str, str]],
) -> ValidationReport:
    """Check every boundary required by the level-2 acceptance contract."""
    failures: list[str] = []
    listed = [event for event in events if event.get("type") == "tools_listed"]
    model_responses = [
        event for event in events if event.get("type") == "model_response"
    ]
    tool_calls = [
        event
        for event in events
        if event.get("type") == "tool_call"
        and not event.get("post_execution_hook")
    ]
    tool_results = [
        event
        for event in events
        if event.get("type") == "tool_result"
        and not event.get("post_execution_hook")
    ]
    done_events = [event for event in events if event.get("type") == "done"]
    error_events = [
        event
        for event in events
        if event.get("type") in {"harness_error", "model_error"}
    ]

    if len(listed) != 1 or TOOL_NAME not in listed[0].get("names", []):
        failures.append("The model-visible tool list did not include inspect_object.")
    if len(model_responses) != 2:
        failures.append(
            f"Expected exactly 2 model responses, got {len(model_responses)}."
        )
    elif [event.get("tool_call_count") for event in model_responses] != [1, 0]:
        failures.append("Expected model tool-call counts [1, 0] across two turns.")
    if len(tool_calls) != 1:
        failures.append(f"Expected exactly 1 Tool Call, got {len(tool_calls)}.")
    elif (
        tool_calls[0].get("name") != TOOL_NAME
        or tool_calls[0].get("arguments") != {"ref": OBJECT_REF}
    ):
        failures.append("The Tool Call name or arguments were incorrect.")
    if invocations != [{"ref": OBJECT_REF}]:
        failures.append(
            "The deterministic tool implementation did not execute exactly once."
        )
    if len(tool_results) != 1:
        failures.append(f"Expected exactly 1 Tool Result, got {len(tool_results)}.")
    else:
        result = tool_results[0].get("result")
        if not isinstance(result, dict) or result.get("success") is not True:
            failures.append("The Tool Result was not successful.")
        elif (
            result.get("location") != OBJECT_LOCATION
            or result.get("verification_code") != verification_code
        ):
            failures.append("The Tool Result payload changed before publication.")
    if len(done_events) != 1 or not events or events[-1].get("type") != "done":
        failures.append("The stream did not end with exactly one done event.")

    done = done_events[0] if len(done_events) == 1 else {}
    final_text = str(done.get("final_text") or "")
    if done.get("task_status") != "completed":
        failures.append("The final task_status was not completed.")
    if done.get("termination_reason") != "model_returned_no_tool_call":
        failures.append(
            "The loop did not terminate because the second model response had no tool."
        )
    if done.get("turns") != 2:
        failures.append(f"Expected completion on turn 2, got {done.get('turns')!r}.")
    if OBJECT_LOCATION not in final_text:
        failures.append("The final model answer did not contain the tool location.")
    if verification_code not in final_text:
        failures.append(
            "The final model answer did not contain the hidden verification code."
        )
    if error_events:
        failures.append("The run emitted a model_error or harness_error event.")

    return ValidationReport(tuple(events), tuple(failures), final_text)


def run_validation_once(
    config: dict[str, Any],
    *,
    max_turns: int = DEFAULT_MAX_TURNS,
    failure_budget: int = DEFAULT_FAILURE_BUDGET,
    verification_code: str | None = None,
    model: Any | None = None,
) -> ValidationReport:
    """Execute and assess one complete agentic loop."""
    code = verification_code or secrets.token_hex(12)
    registry, invocations = build_inspection_registry(code)
    instance = Harness(config, model=model, registry=registry)
    try:
        events = list(
            instance.run_stream(
                INSTRUCTION,
                max_turns=max_turns,
                failure_budget=failure_budget,
            )
        )
    finally:
        instance.close()
    return assess_events(
        events,
        verification_code=code,
        invocations=invocations,
    )


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be a positive integer")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate a real Qwen Tool Calling loop through Thea."
    )
    parser.add_argument(
        "--env",
        default=str(DEFAULT_ENV_PATH),
        help=(
            "dotenv file containing DASHSCOPE_API_KEY "
            "(default: the .env in the Thea repository root)"
        ),
    )
    parser.add_argument(
        "--model",
        default=None,
        help=f"Qwen model override (default: QWEN_MODEL or {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="API root override (default: QWEN_BASE_URL or Thea's DashScope root)",
    )
    parser.add_argument(
        "--max-tokens", type=_positive_int, default=DEFAULT_MAX_TOKENS
    )
    parser.add_argument("--max-turns", type=_positive_int, default=DEFAULT_MAX_TURNS)
    parser.add_argument(
        "--failure-budget", type=_positive_int, default=DEFAULT_FAILURE_BUDGET
    )
    parser.add_argument("--runs", type=_positive_int, default=1)
    return parser


def print_event_summary(events: tuple[dict[str, Any], ...]) -> None:
    """Print useful control-flow evidence without dumping credentials."""
    for event in events:
        event_type = event.get("type")
        if event_type == "tools_listed":
            print(f"  tools_listed names={event.get('names')}")
        elif event_type == "model_response":
            print(
                "  model_response "
                f"turn={event.get('turn')} "
                f"tool_call_count={event.get('tool_call_count')} "
                f"stop_reason={event.get('stop_reason')!r}"
            )
        elif event_type == "tool_call":
            arguments = json.dumps(event.get("arguments"), ensure_ascii=False)
            print(
                f"  tool_call turn={event.get('turn')} "
                f"name={event.get('name')} arguments={arguments}"
            )
        elif event_type == "tool_result":
            print(
                f"  tool_result turn={event.get('turn')} "
                f"name={event.get('name')} success={event.get('success')}"
            )
        elif event_type in {"model_error", "harness_error"}:
            print(f"  {event_type} turn={event.get('turn')}")
        elif event_type == "done":
            print(
                "  done "
                f"status={event.get('task_status')} "
                f"reason={event.get('termination_reason')} "
                f"turns={event.get('turns')}"
            )


def _redact_api_key(text: object) -> str:
    rendered = str(text)
    key = os.environ.get("DASHSCOPE_API_KEY", "")
    return rendered.replace(key, "<redacted>") if key else rendered


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    env_path = Path(args.env).expanduser().resolve(strict=False)
    if not env_path.is_file():
        print(f"error: dotenv file not found: {env_path}", file=sys.stderr)
        return 2
    load_dotenv(env_path, override=False)
    if not os.environ.get("DASHSCOPE_API_KEY", "").strip():
        print("error: DASHSCOPE_API_KEY is not set", file=sys.stderr)
        return 2

    model = str(args.model or os.environ.get("QWEN_MODEL") or DEFAULT_MODEL).strip()
    base_url = normalize_openai_base_url(
        args.base_url or os.environ.get("QWEN_BASE_URL")
    )
    config = build_runtime_config(
        model=model,
        base_url=base_url,
        max_tokens=args.max_tokens,
    )
    print(
        "Level-2 Qwen validation: "
        f"model={model}, runs={args.runs}, max_turns={args.max_turns}"
    )

    passed = 0
    for run_number in range(1, args.runs + 1):
        print(f"\nRun {run_number}/{args.runs}")
        try:
            report = run_validation_once(
                config,
                max_turns=args.max_turns,
                failure_budget=args.failure_budget,
            )
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            print(f"  FAIL: {_redact_api_key(exc)}", file=sys.stderr)
            continue
        print_event_summary(report.events)
        print(f"  final_text={report.final_text!r}")
        if report.passed:
            passed += 1
            print("  PASS")
        else:
            print("  FAIL")
            for failure in report.failures:
                print(f"    - {failure}")

    print(f"\nSummary: {passed}/{args.runs} passed")
    return 0 if passed == args.runs else 1


if __name__ == "__main__":
    raise SystemExit(main())
