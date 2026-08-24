"""Command-line runner for the fixed Thea + LIBERO ground-truth replay."""

from __future__ import annotations

import argparse
import json
import os
import select
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from libero_runtime.episode import (
    ACTION_WIDTH,
    build_ground_truth_episode,
    load_ground_truth_trajectory,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPOSITORY_ROOT / "configs" / "libero_standalone.yaml"
DEFAULT_ENV = REPOSITORY_ROOT / ".env"
_NO_TERMINAL_INPUT = object()
_TERMINAL_EOF = object()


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
    if isinstance(llm, dict) and str(llm.get("provider", "")).lower() == "qwen":
        if os.environ.get("QWEN_MODEL", "").strip():
            llm["model"] = os.environ["QWEN_MODEL"].strip()
        if os.environ.get("QWEN_BASE_URL", "").strip() and not llm.get("base_url"):
            llm["base_url"] = os.environ["QWEN_BASE_URL"].strip()
    libero = config.get("libero")
    if isinstance(libero, dict) and libero.get("dataset_path"):
        dataset_path = Path(str(libero["dataset_path"])).expanduser()
        if not dataset_path.is_absolute():
            libero["dataset_path"] = str((REPOSITORY_ROOT / dataset_path).resolve())
    return config


def _libero_config(config: dict[str, Any]) -> dict[str, Any]:
    value = config.get("libero")
    if not isinstance(value, dict):
        raise ValueError("Thea config must contain a libero mapping")
    return value


def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "shape"):
        return {"shape": tuple(value.shape), "dtype": str(value.dtype)}
    return str(value)


def _terminal_event(event: dict[str, Any]) -> dict[str, Any]:
    """Keep stdout concise and guarantee that no image payload is emitted."""
    if event.get("type") == "prompt_snapshot":
        return {
            "type": "prompt_snapshot",
            "turn": event.get("turn"),
            "section_count": event.get("section_count", 0),
            "tools": event.get("tools", {}),
            "total_chars": event.get("total_chars", 0),
        }
    return event


def _poll_terminal_line(timeout_seconds: float) -> object | str:
    """Return a complete terminal line without blocking GUI refresh."""
    ready, _, _ = select.select([sys.stdin], [], [], timeout_seconds)
    if not ready:
        return _NO_TERMINAL_INPUT
    line = sys.stdin.readline()
    if line == "":
        return _TERMINAL_EOF
    return line.strip()


def _wait_for_gui_task(harness: Any) -> str | None:
    """Keep the initial scene visible until a non-empty task is submitted."""
    print("[GUI] Initial LIBERO scene is ready.")
    print("[GUI] Enter a task in this terminal; press q/Esc in the GUI to exit.")
    print("Task> ", end="", flush=True)
    while harness.gui_is_open():
        if not harness.render_gui():
            return None
        value = _poll_terminal_line(0.03)
        if value is _NO_TERMINAL_INPUT:
            continue
        if value is _TERMINAL_EOF:
            return None
        assert isinstance(value, str)
        if value:
            print(f"[GUI] Submitted task: {value}")
            return value
        print("Task> ", end="", flush=True)
    return None


def _keep_gui_open(harness: Any) -> None:
    """Keep rendering the final state until the operator explicitly exits."""
    print(
        "[GUI] Task run finished. Press q/Esc in the GUI, Enter in this "
        "terminal, or Ctrl-C to close."
    )
    while harness.gui_is_open():
        if not harness.render_gui():
            return
        value = _poll_terminal_line(0.03)
        if value is not _NO_TERMINAL_INPUT:
            return


def check_startup(config_path: Path) -> None:
    """Validate config, dataset schema, task registration, and action width."""
    config = _load_config(config_path)
    libero = _libero_config(config)
    dataset_path = Path(str(libero.get("dataset_path") or ""))
    demo_id = str(libero.get("demo_id", "demo_0"))
    trajectory = load_ground_truth_trajectory(dataset_path, demo_id)
    episode, _ = build_ground_truth_episode(
        dataset_path,
        demo_id,
        camera_height=int(libero.get("camera_height", 128)),
        camera_width=int(libero.get("camera_width", 128)),
    )
    try:
        episode.reset(seed=int(libero.get("seed", 0)))
    finally:
        episode.close()
    if trajectory.actions.shape[1] != ACTION_WIDTH:
        raise ValueError("LIBERO action width validation failed")
    evaluation = config.get("evaluation")
    if not isinstance(evaluation, dict):
        raise ValueError("Thea config must contain an evaluation mapping")
    print(f"[CHECK] Thea config: {config_path.resolve()}")
    print(f"[CHECK] Dataset: {dataset_path.resolve()}")
    print(
        f"[CHECK] Demo: {trajectory.demo_id} actions={trajectory.actions.shape} "
        f"instruction={trajectory.instruction!r}"
    )
    print("[CHECK] LIBERO task registration and reset succeeded.")
    print("[CHECK] Qwen was not called.")


def run(args: argparse.Namespace) -> int:
    load_dotenv(args.env, override=False)
    config = _load_config(args.config)
    if args.check:
        check_startup(args.config)
        return 0

    from libero_runtime.factory import create_harness

    statuses: list[str] = []
    for episode_index in range(args.episodes):
        episode_config = deepcopy(config)
        libero = dict(_libero_config(episode_config))
        libero["seed"] = int(libero.get("seed", 0)) + episode_index
        libero["gui"] = bool(args.gui)
        episode_config["libero"] = libero
        harness = None
        events: list[dict[str, Any]] = []
        try:
            harness = create_harness(episode_config)
            if args.gui:
                instruction = _wait_for_gui_task(harness)
                if instruction is None:
                    print("[GUI] Closed before a task was submitted.")
                    return 0
            else:
                instruction = str(
                    libero.get("instruction") or "put the black bowl on the plate"
                )
            for event in harness.run_stream(
                instruction,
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
            if args.gui:
                _keep_gui_open(harness)
        finally:
            if harness is not None:
                harness.close()

        done = [event for event in events if event.get("type") == "done"]
        status = str(done[-1].get("task_status", "aborted")) if done else "aborted"
        statuses.append(status)
        tool_results = [
            event
            for event in events
            if event.get("type") == "tool_result"
            and event.get("name") == "execute_bowl_on_plate"
        ]
        evaluator_results = [
            event
            for event in events
            if event.get("type") == "tool_result"
            and event.get("name") == "evaluate_run"
        ]
        if tool_results:
            result = tool_results[-1].get("result", {})
            print(
                f"[EPISODE {episode_index}] actions_executed="
                f"{result.get('actions_executed')} task_success="
                f"{result.get('task_success')}"
            )
        if evaluator_results:
            evaluation = evaluator_results[-1].get("result", {}).get("evaluation", {})
            print(
                f"[EPISODE {episode_index}] evaluator_verdict="
                f"{evaluation.get('status')}"
            )
        print(f"[EPISODE {episode_index}] task_status={status}")

    completed = sum(status == "completed" for status in statuses)
    print(f"[SUMMARY] completed={completed}/{len(statuses)} statuses={statuses}")
    return 0 if completed == len(statuses) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--max-turns", type=int, default=4)
    parser.add_argument("--failure-budget", type=int, default=3)
    parser.add_argument(
        "--gui",
        action="store_true",
        help=(
            "Open the live LIBERO viewer, wait for a terminal task, render "
            "every action without playback throttling, and keep the final "
            "scene open until explicitly closed."
        ),
    )
    parser.add_argument("--check", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.episodes < 1:
        raise SystemExit("--episodes must be positive")
    if args.max_turns < 1 or args.failure_budget < 1:
        raise SystemExit("--max-turns and --failure-budget must be positive")
    if args.gui and args.episodes != 1:
        raise SystemExit("--gui currently requires --episodes 1")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
