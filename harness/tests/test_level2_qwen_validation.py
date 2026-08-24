from __future__ import annotations

from harness import ModelResponse, ToolCall

from scripts.validate_level2_qwen import (
    OBJECT_LOCATION,
    OBJECT_REF,
    TOOL_NAME,
    normalize_openai_base_url,
    run_validation_once,
)


def test_normalize_openai_base_url_accepts_full_endpoint_style() -> None:
    root = "https://example.invalid/compatible-mode/v1"

    assert normalize_openai_base_url(root) == root
    assert normalize_openai_base_url(root + "/") == root
    assert normalize_openai_base_url(root + "/chat/completions") == root
    assert normalize_openai_base_url(None) is None


def test_level2_acceptance_logic_passes_a_two_turn_harness_loop() -> None:
    verification_code = "offline-test-code"

    class TwoTurnModel:
        def __init__(self) -> None:
            self.turn = 0

        def call(self, context, tools=None):
            del context
            self.turn += 1
            if self.turn == 1:
                assert [tool["name"] for tool in tools or []] == [TOOL_NAME]
                return ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="call-1",
                            name=TOOL_NAME,
                            arguments={"ref": OBJECT_REF},
                        )
                    ]
                )
            return ModelResponse(
                text=(
                    f"location={OBJECT_LOCATION}; "
                    f"verification_code={verification_code}"
                )
            )

    report = run_validation_once(
        {
            "servers": [],
            "context": {"compaction": {"enabled": False}},
        },
        verification_code=verification_code,
        model=TwoTurnModel(),
    )

    assert report.passed, report.failures
    assert report.events[-1]["termination_reason"] == (
        "model_returned_no_tool_call"
    )
