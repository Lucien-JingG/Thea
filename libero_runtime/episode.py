"""Load and replay the fixed LIBERO bowl-on-plate demonstration."""

from __future__ import annotations

import json
import os
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from thea_simulation.adapters.libero import LiberoEpisode


INSTRUCTION = "put the black bowl on the plate"
OBJECT_REF = "akita_black_bowl_1"
TARGET_REF = "plate_1"
ACTION_WIDTH = 7
INITIAL_STATE_WIDTH = 45


@dataclass(frozen=True)
class GroundTruthTrajectory:
    """Immutable deployment contract extracted from one HDF5 demonstration."""

    demo_id: str
    model_xml: str
    initial_state: np.ndarray
    actions: np.ndarray
    instruction: str
    object_ref: str
    target_ref: str


def _as_text(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return str(value)


def _load_dataset_contract(
    dataset_path: Path,
    demo_id: str,
) -> tuple[GroundTruthTrajectory, dict[str, Any]]:
    try:
        import h5py
    except ImportError as exc:
        raise RuntimeError("Ground-truth replay requires h5py.") from exc

    dataset = Path(dataset_path).expanduser().resolve()
    if not dataset.is_file():
        raise FileNotFoundError(f"LIBERO dataset not found: {dataset}")
    normalized_demo_id = str(demo_id or "").strip()
    if not normalized_demo_id:
        raise ValueError("demo_id must not be empty")

    with h5py.File(dataset, "r") as data_file:
        if "data" not in data_file:
            raise ValueError("LIBERO dataset is missing the data group")
        data_group = data_file["data"]
        if "demo_0" not in data_group:
            raise ValueError("LIBERO dataset must contain data/demo_0")
        if normalized_demo_id not in data_group:
            raise ValueError(
                f"LIBERO dataset is missing data/{normalized_demo_id}"
            )
        if "env_args" not in data_group.attrs:
            raise ValueError("LIBERO dataset data group is missing env_args")
        try:
            env_meta = json.loads(_as_text(data_group.attrs["env_args"]))
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("LIBERO dataset env_args is not valid JSON") from exc
        if not isinstance(env_meta, dict):
            raise ValueError("LIBERO dataset env_args must decode to an object")

        episode = data_group[normalized_demo_id]
        if "states" not in episode:
            raise ValueError(f"data/{normalized_demo_id} is missing states")
        states = np.asarray(episode["states"][()])
        if states.ndim != 2 or states.shape[0] < 1:
            raise ValueError(
                f"data/{normalized_demo_id}/states must be a non-empty matrix"
            )
        if states.shape[1] != INITIAL_STATE_WIDTH:
            raise ValueError(
                f"data/{normalized_demo_id}/states must have width "
                f"{INITIAL_STATE_WIDTH}; received {states.shape}"
            )
        if "model_file" not in episode.attrs:
            raise ValueError(f"data/{normalized_demo_id} is missing model_file")
        model_xml = _as_text(episode.attrs["model_file"]).strip()
        if not model_xml:
            raise ValueError(f"data/{normalized_demo_id}/model_file is empty")
        if "actions" not in episode:
            raise ValueError(f"data/{normalized_demo_id} is missing actions")
        actions = np.asarray(episode["actions"][()])
        if actions.ndim != 2 or actions.shape[1] != ACTION_WIDTH:
            raise ValueError(
                f"data/{normalized_demo_id}/actions must have shape (N, "
                f"{ACTION_WIDTH}); received {actions.shape}"
            )
        if actions.shape[0] < 1:
            raise ValueError(f"data/{normalized_demo_id}/actions must not be empty")

    libero_meta = env_meta.get("libero")
    if not isinstance(libero_meta, dict):
        raise ValueError("env_args.libero must be an object")
    instruction = str(libero_meta.get("language_instruction") or "").strip()
    bddl_content = str(libero_meta.get("bddl_file_content") or "")
    if instruction != INSTRUCTION:
        raise ValueError(
            f"Expected LIBERO instruction {INSTRUCTION!r}; received {instruction!r}"
        )
    if f"(:language {INSTRUCTION})" not in bddl_content:
        raise ValueError(
            "LIBERO BDDL language instruction does not match the fixed task"
        )
    for required_ref in (OBJECT_REF, TARGET_REF):
        if required_ref not in bddl_content:
            raise ValueError(
                f"LIBERO BDDL does not declare required ref {required_ref!r}"
            )

    initial_state = np.array(states[0], copy=True)
    copied_actions = np.array(actions, copy=True)
    initial_state.setflags(write=False)
    copied_actions.setflags(write=False)
    return (
        GroundTruthTrajectory(
            demo_id=normalized_demo_id,
            model_xml=model_xml,
            initial_state=initial_state,
            actions=copied_actions,
            instruction=instruction,
            object_ref=OBJECT_REF,
            target_ref=TARGET_REF,
        ),
        env_meta,
    )


def load_ground_truth_trajectory(
    dataset_path: Path,
    demo_id: str,
) -> GroundTruthTrajectory:
    """Load and strictly validate the fixed ground-truth trajectory."""
    trajectory, _ = _load_dataset_contract(dataset_path, demo_id)
    return trajectory


class GroundTruthReplayEnv:
    """Deployment-owned native LIBERO environment reset to demonstration state."""

    def __init__(
        self,
        env: Any,
        *,
        model_xml: str,
        initial_state: np.ndarray,
        temporary_bddl_path: str | None,
        gui_enabled: bool = False,
    ) -> None:
        self._env = env
        self._model_xml = model_xml
        self._initial_state = initial_state
        self._temporary_bddl_path = temporary_bddl_path
        self._gui_enabled = bool(gui_enabled)
        self._gui_close_requested = False
        self._closed = False

    @property
    def gui_enabled(self) -> bool:
        return self._gui_enabled

    def seed(self, seed: int) -> None:
        self._require_open()
        self._env.seed(int(seed))

    def reset(self) -> dict[str, Any]:
        self._require_open()
        from mimicgen_libero_adapter.xml_compat import (
            prepare_model_xml_for_replay,
        )

        self._env.reset()
        model_xml, _ = prepare_model_xml_for_replay(self._model_xml, self._env)
        self._env.reset_from_xml_string(model_xml)
        self._env.sim.reset()
        self._env.sim.set_state_from_flattened(self._initial_state)
        self._env.sim.forward()
        self._env._check_success()
        self._env._post_process()
        self._env._update_observables(force=True)
        observation = dict(self._env._get_observations(force_update=True))
        if self._gui_enabled:
            self._install_gui_key_callback()
            self.render()
        return observation

    def step(self, action: Any) -> tuple[Any, Any, Any, Any]:
        self._require_open()
        transition = self._env.step(action)
        if self._gui_enabled:
            self.render()
        return transition

    def render(self) -> bool:
        """Render one current frame without changing simulation state."""
        self._require_open()
        if not self._gui_enabled or self._gui_close_requested:
            return False
        try:
            self._env.render()
        except Exception as exc:
            raise RuntimeError(
                "LIBERO GUI rendering failed. Run from a desktop session with "
                "a valid DISPLAY, or omit --gui for headless execution."
            ) from exc
        return self.gui_is_open()

    def gui_is_open(self) -> bool:
        if not self._gui_enabled or self._closed or self._gui_close_requested:
            return False
        try:
            import cv2

            visible = cv2.getWindowProperty(
                "offscreen render",
                cv2.WND_PROP_VISIBLE,
            )
        except Exception:
            # OpenCV raises until the first imshow on some window backends.
            return True
        return visible >= 1

    def check_success(self) -> bool:
        self._require_open()
        return bool(self._env._check_success())

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._env.close()
        finally:
            if self._temporary_bddl_path:
                Path(self._temporary_bddl_path).unlink(missing_ok=True)

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError("LIBERO replay environment is closed")

    def _install_gui_key_callback(self) -> None:
        viewer = getattr(self._env, "viewer", None)
        register = getattr(viewer, "add_keypress_callback", None)
        if not callable(register):
            return

        def handle_key(key: int) -> None:
            if int(key) in {27, ord("q"), ord("Q")}:
                self._gui_close_requested = True

        register(handle_key)


class GroundTruthLiberoEpisode(LiberoEpisode):
    """LIBERO episode with deployment-local GUI control methods."""

    @property
    def gui_enabled(self) -> bool:
        return bool(self._env.gui_enabled)

    def render_gui(self) -> bool:
        return bool(self._env.render())

    def gui_is_open(self) -> bool:
        return bool(self._env.gui_is_open())


def _create_replay_env(
    trajectory: GroundTruthTrajectory,
    env_meta: dict[str, Any],
    *,
    camera_height: int,
    camera_width: int,
    gui_enabled: bool,
    render_camera: str,
) -> GroundTruthReplayEnv:
    if gui_enabled and not os.environ.get("DISPLAY", "").strip():
        raise RuntimeError(
            "LIBERO GUI requires an X11 display. Run from a desktop terminal "
            "with DISPLAY set, or omit --gui for headless execution."
        )
    try:
        from libero.libero.envs import TASK_MAPPING
        from mimicgen_libero_adapter.metadata import (
            get_libero_metadata,
            resolve_bddl_file,
        )
    except ImportError as exc:
        raise RuntimeError(
            "LIBERO replay dependencies are unavailable. Run this deployment "
            "with .venv/bin/python-libero."
        ) from exc

    metadata = get_libero_metadata(env_meta)
    bddl_path, temporary_path = resolve_bddl_file(env_meta)
    env_kwargs = deepcopy(env_meta.get("env_kwargs", {}))
    env_kwargs["bddl_file_name"] = bddl_path
    env_kwargs.update(
        has_renderer=bool(gui_enabled),
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        reward_shaping=False,
        render_camera=render_camera,
        camera_heights=int(camera_height),
        camera_widths=int(camera_width),
    )
    problem_name = str(metadata.get("problem_name") or "").strip()
    try:
        env_cls = TASK_MAPPING[problem_name]
    except KeyError as exc:
        if temporary_path:
            Path(temporary_path).unlink(missing_ok=True)
        raise KeyError(
            f"LIBERO problem {problem_name!r} is not registered in TASK_MAPPING"
        ) from exc
    try:
        env = env_cls(**env_kwargs)
    except Exception:
        if temporary_path:
            Path(temporary_path).unlink(missing_ok=True)
        raise
    return GroundTruthReplayEnv(
        env,
        model_xml=trajectory.model_xml,
        initial_state=trajectory.initial_state,
        temporary_bddl_path=temporary_path,
        gui_enabled=gui_enabled,
    )


def build_ground_truth_episode(
    dataset_path: Path,
    demo_id: str,
    *,
    camera_height: int = 128,
    camera_width: int = 128,
    gui_enabled: bool = False,
    render_camera: str = "agentview",
) -> tuple[GroundTruthLiberoEpisode, GroundTruthTrajectory]:
    """Build one resettable ``LiberoEpisode`` from the recorded XML and state."""
    if camera_height < 1 or camera_width < 1:
        raise ValueError("camera dimensions must be positive")
    normalized_render_camera = str(render_camera or "").strip()
    if gui_enabled and not normalized_render_camera:
        raise ValueError("render_camera must not be empty when GUI is enabled")
    trajectory, env_meta = _load_dataset_contract(dataset_path, demo_id)
    replay_env = _create_replay_env(
        trajectory,
        env_meta,
        camera_height=camera_height,
        camera_width=camera_width,
        gui_enabled=gui_enabled,
        render_camera=normalized_render_camera or "agentview",
    )
    return (
        GroundTruthLiberoEpisode(
            replay_env,
            task_id=f"libero-ground-truth:{trajectory.demo_id}",
            instruction=trajectory.instruction,
        ),
        trajectory,
    )


__all__ = [
    "ACTION_WIDTH",
    "GroundTruthReplayEnv",
    "GroundTruthLiberoEpisode",
    "GroundTruthTrajectory",
    "INITIAL_STATE_WIDTH",
    "INSTRUCTION",
    "OBJECT_REF",
    "TARGET_REF",
    "build_ground_truth_episode",
    "load_ground_truth_trajectory",
]
