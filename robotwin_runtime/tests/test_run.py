from __future__ import annotations

import json

from robotwin_runtime.run import _load_config, _terminal_event


def test_qwen_environment_overrides_portable_config(tmp_path, monkeypatch) -> None:
    config_path = tmp_path / "runtime.yml"
    config_path.write_text(
        "llm:\n  provider: qwen\n  model: configured-model\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("QWEN_MODEL", "env-model")
    monkeypatch.setenv("QWEN_BASE_URL", "http://127.0.0.1:9999/v1")

    config = _load_config(config_path)

    assert config["llm"]["model"] == "env-model"
    assert config["llm"]["base_url"] == "http://127.0.0.1:9999/v1"


def test_terminal_event_replaces_image_data_with_metadata() -> None:
    image_url = "data:image/png;base64,aGVsbG8="
    event = {
        "type": "observation",
        "turn": 1,
        "visual_outputs": [
            {
                "type": "image_url",
                "image_url": {"url": image_url},
                "view": "head_camera",
            }
        ],
    }

    terminal_event = _terminal_event(event)
    rendered = json.dumps(terminal_event)

    assert image_url not in rendered
    assert event["visual_outputs"][0]["image_url"]["url"] == image_url
    image_summary = terminal_event["visual_outputs"][0]["image_url"]["url"]
    assert image_summary["type"] == "image_data_url"
    assert image_summary["media_type"] == "image/png"
    assert image_summary["data_char_count"] == 8
    assert len(image_summary["sha256"]) == 64


def test_terminal_event_compacts_prompt_snapshot() -> None:
    event = {
        "type": "prompt_snapshot",
        "schema_version": 7,
        "turn": 2,
        "section_count": 3,
        "provider_system_content": "do not print this resident prompt",
        "tools": {"count": 1, "names": ["pick_object"]},
        "accumulated_messages": {"count": 2, "recent": []},
        "transient_tool_result_messages": {"count": 1, "recent": []},
        "observation_messages": {"count": 1, "recent": []},
        "prompt_payload": {"messages": ["do not print this payload"]},
        "total_chars": 283417,
    }

    terminal_event = _terminal_event(event)

    assert terminal_event == {
        "type": "prompt_snapshot",
        "schema_version": 7,
        "turn": 2,
        "section_count": 3,
        "tools": {"count": 1, "names": ["pick_object"]},
        "message_counts": {
            "accumulated": 2,
            "tool_results": 1,
            "observations": 1,
        },
        "total_chars": 283417,
    }
