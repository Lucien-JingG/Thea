from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from robotwin_runtime import episode as episode_module


class _FakeTask:
    def __init__(self) -> None:
        self.setup_calls: list[dict[str, Any]] = []
        self.closed = False

    def setup_demo(self, **kwargs: Any) -> None:
        self.setup_calls.append(dict(kwargs))

    def get_obs(self) -> dict[str, Any]:
        return {"observation": {}, "joint_action": {}, "endpose": {}}

    def close_env(self) -> None:
        self.closed = True


def test_build_episode_setup_forwards_seed_and_episode_once(monkeypatch) -> None:
    task = _FakeTask()
    monkeypatch.setattr(episode_module, "_create_task_env", lambda *_: task)

    episode = episode_module.build_episode(
        task_name="pick_dual_bottles",
        task_config="demo_clean",
        seed=3,
        episode_id=4,
        root_dir="RoboTwin",
    )
    episode.reset(seed=7)

    assert len(task.setup_calls) == 1
    call = task.setup_calls[0]
    assert call["now_ep_num"] == 4
    assert call["seed"] == 7
    assert call["is_test"] is True
    assert call["task_name"] == "pick_dual_bottles"
    assert call["render_freq"] == 0
    assert call["eval_video_save_dir"] is None
    assert call["save_data"] is False
    assert call["dual_arm_embodied"] is True
    assert Path(call["left_robot_file"]).is_absolute()
    assert call["left_robot_file"] == call["right_robot_file"]
    assert call["left_embodiment_config"]["arm_joints_name"]
    assert call["right_embodiment_config"]["arm_joints_name"]
    assert call["head_camera_h"] == 240
    assert call["head_camera_w"] == 320
    assert call["data_type"]["rgb"] is True
    assert call["data_type"]["qpos"] is True
    assert call["data_type"]["endpose"] is True
    episode.close()
    assert task.closed is True


def _write_minimal_robotwin_root(
    tmp_path: Path,
    *,
    embodiment: str,
    catalog: str,
) -> Path:
    root = tmp_path / "RoboTwin"
    (root / "envs").mkdir(parents=True)
    config_dir = root / "env_cfg" / "task_config"
    config_dir.mkdir(parents=True)
    (config_dir / "test.yml").write_text(
        f"embodiment: {embodiment}\ncamera:\n  head_camera_type: D435\n",
        encoding="utf-8",
    )
    (config_dir / "_embodiment_config.yml").write_text(
        catalog,
        encoding="utf-8",
    )
    (config_dir / "_camera_config.yml").write_text(
        "D435:\n  h: 240\n  w: 320\n",
        encoding="utf-8",
    )
    return root


def test_load_task_config_rejects_unknown_embodiment(tmp_path: Path) -> None:
    root = _write_minimal_robotwin_root(
        tmp_path,
        embodiment="[missing-robot]",
        catalog="known-robot:\n  file_path: assets/known-robot\n",
    )

    with pytest.raises(KeyError, match="missing-robot.*not defined"):
        episode_module.load_task_config("test", root_dir=root)


def test_load_task_config_expands_two_independent_robots(tmp_path: Path) -> None:
    root = _write_minimal_robotwin_root(
        tmp_path,
        embodiment="[left-robot, right-robot, 0.42]",
        catalog=(
            "left-robot:\n  file_path: assets/left-robot\n"
            "right-robot:\n  file_path: assets/right-robot\n"
        ),
    )
    for name in ("left-robot", "right-robot"):
        robot_dir = root / "assets" / name
        robot_dir.mkdir(parents=True)
        (robot_dir / "config.yml").write_text(
            f"arm_joints_name: [[{name}-joint], [{name}-joint]]\n",
            encoding="utf-8",
        )

    config = episode_module.load_task_config("test", root_dir=root)

    assert config["dual_arm_embodied"] is False
    assert config["embodiment_dis"] == 0.42
    assert config["left_robot_file"] == str(
        (root / "assets" / "left-robot").resolve()
    )
    assert config["right_robot_file"] == str(
        (root / "assets" / "right-robot").resolve()
    )
    assert config["left_embodiment_config"]["arm_joints_name"]
    assert config["right_embodiment_config"]["arm_joints_name"]
