"""Construction of real RoboTwin task episodes.

RoboTwin itself remains an optional deployment dependency.  This module only
imports its SAPIEN-backed task classes inside :func:`build_episode`, which
keeps ``--check`` and the unit tests usable without a renderer.
"""

from __future__ import annotations

import importlib
import os
import sys
from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from thea_simulation import RoboTwinEpisode


def resolve_robotwin_root(root_dir: str | os.PathLike[str] | None = None) -> Path:
    """Resolve and validate the checkout that contains the RoboTwin package."""
    selected = root_dir or os.environ.get("ROBOTWIN_ROOT")
    root = (
        Path(selected).expanduser()
        if selected
        else Path(__file__).resolve().parents[1] / "RoboTwin"
    )
    root = root.resolve()
    if not (root / "envs").is_dir():
        raise FileNotFoundError(
            f"RoboTwin root does not contain envs/: {root}. "
            "Pass --root-dir or set ROBOTWIN_ROOT."
        )
    return root


def load_task_config(
    task_config: str | os.PathLike[str],
    *,
    root_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Load one RoboTwin task YAML and apply safe evaluation defaults."""
    root = resolve_robotwin_root(root_dir)
    requested = Path(task_config).expanduser()
    path = (
        requested
        if requested.is_file()
        else root / "env_cfg" / "task_config" / requested
    )
    if path.suffix == "":
        path = path.with_suffix(".yml")
    if not path.is_file():
        raise FileNotFoundError(f"RoboTwin task config not found: {path}")

    config = dict(_load_yaml_mapping(path, description="RoboTwin task config"))
    _expand_embodiment_config(config, root=root)
    _expand_camera_config(config, root=root)

    data_type = config.setdefault("data_type", {})
    if not isinstance(data_type, dict):
        raise TypeError("RoboTwin task config data_type must be a mapping")
    data_type["rgb"] = True
    data_type["qpos"] = True
    data_type["endpose"] = True

    # Thea owns control/evaluation; native data collection and viewer output
    # are disabled by default so a standalone run is headless and bounded.
    config["render_freq"] = 0
    config["eval_video_log"] = False
    config["eval_video_save_dir"] = None
    config["collect_data"] = False
    config["save_data"] = False
    config["eval_mode"] = True
    return config


def _load_yaml_mapping(path: Path, *, description: str) -> Mapping[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"{description} not found: {path}")
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise TypeError(f"{description} must be a mapping: {path}")
    return payload


def _expand_embodiment_config(config: dict[str, Any], *, root: Path) -> None:
    """Expand RoboTwin's embodiment shorthand into setup_demo kwargs."""
    embodiment = config.get("embodiment")
    if not isinstance(embodiment, list) or len(embodiment) not in {1, 3}:
        raise ValueError(
            "RoboTwin task config embodiment must contain one robot name or "
            "[left_robot, right_robot, distance]"
        )

    catalog_path = root / "env_cfg" / "task_config" / "_embodiment_config.yml"
    catalog = _load_yaml_mapping(
        catalog_path,
        description="RoboTwin embodiment catalog",
    )

    def load_robot(robot_name: Any) -> tuple[Path, dict[str, Any]]:
        name = str(robot_name).strip()
        entry = catalog.get(name)
        if not isinstance(entry, Mapping):
            raise KeyError(
                f"RoboTwin embodiment {name!r} is not defined in {catalog_path}"
            )
        configured_path = entry.get("file_path")
        if not configured_path:
            raise ValueError(f"RoboTwin embodiment {name!r} has no file_path")
        robot_path = Path(str(configured_path)).expanduser()
        if not robot_path.is_absolute():
            robot_path = root / robot_path
        robot_path = robot_path.resolve()
        robot_config = dict(
            _load_yaml_mapping(
                robot_path / "config.yml",
                description=f"RoboTwin embodiment config for {name!r}",
            )
        )
        return robot_path, robot_config

    left_path, left_config = load_robot(embodiment[0])
    if len(embodiment) == 1:
        right_path, right_config = left_path, deepcopy(left_config)
        config["dual_arm_embodied"] = True
        config.pop("embodiment_dis", None)
    else:
        right_path, right_config = load_robot(embodiment[1])
        config["dual_arm_embodied"] = False
        config["embodiment_dis"] = embodiment[2]

    config["left_robot_file"] = str(left_path)
    config["right_robot_file"] = str(right_path)
    config["left_embodiment_config"] = left_config
    config["right_embodiment_config"] = right_config


def _expand_camera_config(config: dict[str, Any], *, root: Path) -> None:
    camera = config.get("camera")
    if not isinstance(camera, Mapping):
        raise TypeError("RoboTwin task config camera must be a mapping")
    camera_type = str(camera.get("head_camera_type") or "").strip()
    catalog_path = root / "env_cfg" / "task_config" / "_camera_config.yml"
    catalog = _load_yaml_mapping(
        catalog_path,
        description="RoboTwin camera catalog",
    )
    camera_config = catalog.get(camera_type)
    if not isinstance(camera_config, Mapping):
        raise KeyError(
            f"RoboTwin camera {camera_type!r} is not defined in {catalog_path}"
        )
    try:
        config["head_camera_h"] = int(camera_config["h"])
        config["head_camera_w"] = int(camera_config["w"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            f"RoboTwin camera {camera_type!r} must define integer h and w"
        ) from exc


def _prepare_import_paths(root: Path) -> None:
    for candidate in (
        root,
        root / "scripts",
        root / "description" / "utils",
    ):
        value = str(candidate)
        if value not in sys.path:
            sys.path.insert(0, value)


def _create_task_env(task_name: str, root: Path) -> Any:
    _prepare_import_paths(root)
    module = importlib.import_module(f"envs.{task_name}")
    try:
        task_class = getattr(module, task_name)
        return task_class()
    except AttributeError as exc:
        raise ImportError(
            f"RoboTwin task module envs.{task_name} has no class {task_name!r}."
        ) from exc


def build_episode(
    *,
    task_name: str = "pick_dual_bottles",
    task_config: str | os.PathLike[str] = "demo_clean",
    seed: int = 0,
    instruction: str | None = None,
    episode_id: int = 0,
    action_type: str = "qpos",
    root_dir: str | os.PathLike[str] | None = None,
) -> RoboTwinEpisode:
    """Build one configured :class:`RoboTwinEpisode`.

    ``setup_demo`` is deferred until ``episode.reset`` so the Harness owns the
    episode lifecycle and tests can create the adapter before allocating a
    simulator scene.
    """
    from thea_simulation import RoboTwinEpisode

    root = resolve_robotwin_root(root_dir)
    config = load_task_config(task_config, root_dir=root)
    config["task_name"] = task_name
    task_env = _create_task_env(task_name, root)
    task_instruction = str(instruction or task_name).strip()
    config_name = Path(str(task_config)).stem

    def setup(active_env: Any, reset_seed: int | None) -> Mapping[str, Any]:
        effective_seed = seed if reset_seed is None else int(reset_seed)
        setup_config = dict(config)
        for reserved in ("now_ep_num", "seed", "is_test"):
            setup_config.pop(reserved, None)
        active_env.setup_demo(
            now_ep_num=int(episode_id),
            seed=effective_seed,
            is_test=True,
            **setup_config,
        )
        return active_env.get_obs()

    return RoboTwinEpisode(
        task_env,
        task_id=f"{task_name}:{config_name}:{seed}",
        instruction=task_instruction,
        setup=setup,
        action_type=action_type,
    )


__all__ = ["build_episode", "load_task_config", "resolve_robotwin_root"]
