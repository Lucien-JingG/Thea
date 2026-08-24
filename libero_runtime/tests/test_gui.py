from __future__ import annotations

from argparse import Namespace

import numpy as np
import pytest

from libero_runtime import episode as episode_module
from libero_runtime.episode import GroundTruthReplayEnv
from libero_runtime import run as run_module


class _RawReplayEnv:
    def __init__(self) -> None:
        self.step_calls = 0
        self.render_calls = 0

    def step(self, action):
        del action
        self.step_calls += 1
        return {"frame": self.step_calls}, 0.0, False, {}

    def render(self) -> None:
        self.render_calls += 1

    def close(self) -> None:
        return None


def test_gui_replay_renders_every_action_without_sleep(monkeypatch) -> None:
    raw_env = _RawReplayEnv()
    replay = GroundTruthReplayEnv(
        raw_env,
        model_xml="<mujoco/>",
        initial_state=np.zeros(45),
        temporary_bddl_path=None,
        gui_enabled=True,
    )
    monkeypatch.setattr(replay, "gui_is_open", lambda: True)

    transition = replay.step(np.zeros(7))

    assert transition[0] == {"frame": 1}
    assert raw_env.step_calls == 1
    assert raw_env.render_calls == 1


def test_headless_replay_does_not_render_actions() -> None:
    raw_env = _RawReplayEnv()
    replay = GroundTruthReplayEnv(
        raw_env,
        model_xml="<mujoco/>",
        initial_state=np.zeros(45),
        temporary_bddl_path=None,
        gui_enabled=False,
    )

    replay.step(np.zeros(7))

    assert raw_env.step_calls == 1
    assert raw_env.render_calls == 0


class _GuiHarness:
    def __init__(self) -> None:
        self.render_calls = 0
        self.open = True

    def gui_is_open(self) -> bool:
        return self.open

    def render_gui(self) -> bool:
        self.render_calls += 1
        return self.open


def test_gui_waits_for_nonempty_terminal_task(monkeypatch) -> None:
    values = iter(
        [
            run_module._NO_TERMINAL_INPUT,
            "",
            "put the black bowl on the plate",
        ]
    )
    monkeypatch.setattr(
        run_module,
        "_poll_terminal_line",
        lambda _timeout: next(values),
    )
    harness = _GuiHarness()

    task = run_module._wait_for_gui_task(harness)

    assert task == "put the black bowl on the plate"
    assert harness.render_calls == 3


def test_gui_final_state_stays_open_until_terminal_input(monkeypatch) -> None:
    values = iter([run_module._NO_TERMINAL_INPUT, ""])
    monkeypatch.setattr(
        run_module,
        "_poll_terminal_line",
        lambda _timeout: next(values),
    )
    harness = _GuiHarness()

    run_module._keep_gui_open(harness)

    assert harness.render_calls == 2


def test_gui_cli_is_explicit_and_single_episode() -> None:
    args = run_module.build_parser().parse_args(["--gui"])

    assert args.gui is True
    assert args.episodes == 1


def test_gui_environment_fails_cleanly_without_display(monkeypatch) -> None:
    monkeypatch.delenv("DISPLAY", raising=False)

    with pytest.raises(RuntimeError, match="requires an X11 display"):
        episode_module._create_replay_env(
            episode_module.GroundTruthTrajectory(
                demo_id="demo_0",
                model_xml="<mujoco/>",
                initial_state=np.zeros(45),
                actions=np.zeros((1, 7)),
                instruction=episode_module.INSTRUCTION,
                object_ref=episode_module.OBJECT_REF,
                target_ref=episode_module.TARGET_REF,
            ),
            {},
            camera_height=128,
            camera_width=128,
            gui_enabled=True,
            render_camera="agentview",
        )


def test_run_forwards_gui_to_factory(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeHarness:
        def gui_is_open(self) -> bool:
            return True

        def render_gui(self) -> bool:
            return True

        def run_stream(self, instruction, **options):
            captured["instruction"] = instruction
            captured["options"] = options
            yield {"type": "done", "task_status": "completed"}

        def close(self) -> None:
            captured["closed"] = True

    monkeypatch.setattr(
        run_module,
        "_load_config",
        lambda _path: {
            "servers": [],
            "libero": {"seed": 0},
        },
    )
    monkeypatch.setattr(
        run_module,
        "_wait_for_gui_task",
        lambda _harness: "put the black bowl on the plate",
    )
    monkeypatch.setattr(run_module, "_keep_gui_open", lambda _harness: None)

    import libero_runtime.factory as factory_module

    def create_harness(config):
        captured["gui"] = config["libero"]["gui"]
        return FakeHarness()

    monkeypatch.setattr(factory_module, "create_harness", create_harness)
    args = Namespace(
        env=run_module.DEFAULT_ENV,
        config=run_module.DEFAULT_CONFIG,
        check=False,
        episodes=1,
        gui=True,
        max_turns=4,
        failure_budget=3,
    )

    assert run_module.run(args) == 0
    assert captured["gui"] is True
    assert captured["instruction"] == "put the black bowl on the plate"
    assert captured["closed"] is True
