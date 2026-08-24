"""Command-line standalone runner for Thea + RoboTwin."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections.abc import Iterator
from copy import deepcopy
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from dotenv import load_dotenv

from robotwin_runtime.episode import resolve_robotwin_root


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPOSITORY_ROOT / "configs" / "robotwin_standalone.yaml"
DEFAULT_ENV = REPOSITORY_ROOT / ".env"


def _json_default(value: Any) -> Any:
    if isinstance(value, bytes):
        return f"<bytes:{len(value)}>"
    if hasattr(value, "shape"):
        return {"shape": tuple(value.shape), "dtype": str(getattr(value, "dtype", ""))}
    if isinstance(value, Path):
        return str(value)
    return str(value)


def _terminal_safe_value(value: Any) -> Any:
    """Replace binary image payloads with stable metadata for stdout."""
    if isinstance(value, str):
        prefix, separator, data = value.partition(",")
        if (
            separator == ","
            and prefix.startswith("data:image/")
            and ";base64" in prefix
        ):
            return {
                "type": "image_data_url",
                "media_type": prefix.removeprefix("data:").split(";", 1)[0],
                "data_char_count": len(data),
                "sha256": hashlib.sha256(data.encode("utf-8")).hexdigest(),
            }
        return value
    if isinstance(value, bytes):
        return {
            "type": "bytes",
            "byte_count": len(value),
            "sha256": hashlib.sha256(value).hexdigest(),
        }
    if isinstance(value, tuple):
        return [_terminal_safe_value(item) for item in value]
    if isinstance(value, list):
        return [_terminal_safe_value(item) for item in value]
    if isinstance(value, dict):
        is_base64_source = value.get("type") == "base64" and isinstance(
            value.get("data"), str
        )
        safe: dict[str, Any] = {}
        for key, item in value.items():
            if is_base64_source and key == "data":
                safe[key] = {
                    "type": "base64_payload",
                    "char_count": len(item),
                    "sha256": hashlib.sha256(item.encode("utf-8")).hexdigest(),
                }
            else:
                safe[str(key)] = _terminal_safe_value(item)
        return safe
    return value


def _terminal_event(event: dict[str, Any]) -> dict[str, Any]:
    """Return a concise event view without changing the Harness event."""
    if event.get("type") != "prompt_snapshot":
        return _terminal_safe_value(event)

    def message_count(field: str) -> int:
        value = event.get(field)
        return int(value.get("count", 0)) if isinstance(value, dict) else 0

    return {
        "type": "prompt_snapshot",
        "schema_version": event.get("schema_version"),
        "turn": event.get("turn"),
        "section_count": event.get("section_count", 0),
        "tools": _terminal_safe_value(event.get("tools", {})),
        "message_counts": {
            "accumulated": message_count("accumulated_messages"),
            "tool_results": message_count("transient_tool_result_messages"),
            "observations": message_count("observation_messages"),
        },
        "total_chars": event.get("total_chars", 0),
    }


def _load_config(path: Path) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("The Standalone runner requires PyYAML.") from exc
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Harness config not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in Harness config {path}: {exc}") from exc
    config = {} if payload is None else payload
    if not isinstance(config, dict):
        raise TypeError("Thea runtime config must be a mapping")
    config.setdefault("servers", [])
    config.setdefault("llm", {})
    llm = config["llm"]
    if (
        isinstance(llm, dict)
        and str(llm.get("provider", "")).strip().lower() == "qwen"
    ):
        # Keep deployment config portable while allowing the repository-local
        # .env to select a checkpoint-compatible Qwen model or endpoint.
        if os.environ.get("QWEN_MODEL", "").strip():
            llm["model"] = os.environ["QWEN_MODEL"].strip()
        if (
            os.environ.get("QWEN_BASE_URL", "").strip()
            and not llm.get("base_url")
        ):
            llm["base_url"] = os.environ["QWEN_BASE_URL"].strip()
    return config


def _validate_policy_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"ws", "wss"} or not parsed.hostname or parsed.port is None:
        raise ValueError("policy URL must look like ws://host:port or wss://host:port")


def _prepare_policy_network(url: str) -> None:
    """Keep local WebSocket traffic out of inherited HTTP proxy settings."""
    hostname = urlparse(url).hostname
    if hostname not in {"localhost", "127.0.0.1", "::1"}:
        return
    for name in (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    ):
        os.environ.pop(name, None)
    os.environ["NO_PROXY"] = "localhost,127.0.0.1,::1"
    os.environ["no_proxy"] = "localhost,127.0.0.1,::1"


def check_startup(
    *,
    config_path: Path,
    root_dir: str | None,
    task_name: str,
    task_config: str,
    policy_url: str,
) -> None:
    config = _load_config(config_path)
    root = resolve_robotwin_root(root_dir)
    task_path = root / "envs" / f"{task_name}.py"
    if not task_path.is_file():
        raise FileNotFoundError(f"RoboTwin task file not found: {task_path}")
    config_path_task = root / "env_cfg" / "task_config" / task_config
    if config_path_task.suffix == "":
        config_path_task = config_path_task.with_suffix(".yml")
    if not config_path_task.is_file():
        raise FileNotFoundError(f"RoboTwin task config not found: {config_path_task}")
    _validate_policy_url(policy_url)
    if not isinstance(config.get("evaluation"), dict):
        raise ValueError("Thea config must contain an evaluation mapping")
    print(f"[CHECK] Thea config: {config_path}")
    print(f"[CHECK] RoboTwin root: {root}")
    print(f"[CHECK] Task: {task_name}:{task_config}")
    print(f"[CHECK] Policy server: {policy_url}")
    print("[CHECK] No SAPIEN scene or WebSocket connection was created.")


def run_episode(
    task_name: str,
    task_config: str,
    seed: int,
    instruction: str,
    policy_url: str,
) -> Iterator[dict[str, Any]]:
    """Run one configured Standalone episode and yield Harness events.

    This small embedding API intentionally mirrors the CLI defaults. Callers
    that need custom budgets or multiple seeds should use :func:`run` through
    ``build_parser`` or construct a Harness with ``create_harness``.
    """
    load_dotenv(DEFAULT_ENV, override=False)
    _validate_policy_url(policy_url)
    _prepare_policy_network(policy_url)
    config = _load_config(DEFAULT_CONFIG)
    robotwin = dict(config.get("robotwin", {}))
    robotwin.update(
        {
            "task_name": str(task_name),
            "task_config": str(task_config),
            "seed": int(seed),
            "episode_id": 0,
            "instruction": str(instruction or task_name),
            "policy_url": str(policy_url),
            "action_type": "joint",
        }
    )
    config["robotwin"] = robotwin

    from robotwin_runtime.factory import create_harness

    harness = None
    try:
        harness = create_harness(config)
        yield from harness.run_stream(
            robotwin["instruction"],
            max_turns=20,
            failure_budget=3,
        )
    finally:
        if harness is not None:
            harness.close()


def run(args: argparse.Namespace) -> int:
    load_dotenv(args.env, override=False)
    config = _load_config(args.config)
    if args.check:
        check_startup(
            config_path=args.config,
            root_dir=args.root_dir,
            task_name=args.task_name,
            task_config=args.task_config,
            policy_url=args.policy_url,
        )
        return 0

    from robotwin_runtime.factory import create_harness

    _validate_policy_url(args.policy_url)
    _prepare_policy_network(args.policy_url)
    statuses: list[str] = []
    for episode_index in range(args.episodes):
        episode_config = deepcopy(config)
        robotwin = dict(episode_config.get("robotwin", {}))
        robotwin.update(
            {
                "task_name": args.task_name,
                "task_config": args.task_config,
                "seed": args.seed + episode_index,
                "episode_id": episode_index,
                "instruction": args.instruction or args.task_name,
                "policy_url": args.policy_url,
                "action_type": args.action_type,
                "frequency": args.frequency,
            }
        )
        if args.root_dir:
            robotwin["root_dir"] = args.root_dir
        episode_config["robotwin"] = robotwin

        harness = None
        events: list[dict[str, Any]] = []
        try:
            harness = create_harness(episode_config)
            for event in harness.run_stream(
                robotwin["instruction"],
                max_turns=args.max_turns,
                failure_budget=args.failure_budget,
            ):
                events.append(event)
                print(
                    json.dumps(
                        _terminal_event(event),
                        ensure_ascii=False,
                        default=_json_default,
                    )
                )
        finally:
            if harness is not None:
                harness.close()

        done_events = [event for event in events if event.get("type") == "done"]
        status = str(done_events[-1].get("task_status", "aborted")) if done_events else "aborted"
        statuses.append(status)
        print(f"[EPISODE {episode_index}] task_status={status}")

    completed = sum(status == "completed" for status in statuses)
    print(f"[SUMMARY] completed={completed}/{len(statuses)} statuses={statuses}")
    return 0 if completed == len(statuses) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--root-dir", default=os.environ.get("ROBOTWIN_ROOT"))
    parser.add_argument("--task-name", default="pick_dual_bottles")
    parser.add_argument("--task-config", default="demo_clean")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--instruction", default="")
    parser.add_argument("--policy-url", default="ws://127.0.0.1:18080")
    parser.add_argument("--action-type", choices=("joint", "qpos", "ee"), default="joint")
    parser.add_argument("--frequency", type=int, default=30)
    parser.add_argument("--max-turns", type=int, default=20)
    parser.add_argument("--failure-budget", type=int, default=3)
    parser.add_argument("--check", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.episodes < 1:
        raise SystemExit("--episodes must be positive")
    if args.frequency < 1:
        raise SystemExit("--frequency must be positive")
    if args.max_turns < 1 or args.failure_budget < 1:
        raise SystemExit("--max-turns and --failure-budget must be positive")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
