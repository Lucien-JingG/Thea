"""Composition root for the standalone Thea + LIBERO replay deployment."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

from harness import Harness, ToolRegistry
from harness.world.observation import Observation
from thea_simulation import SimulationRuntime, SimulationTaskEvaluator

from libero_runtime.episode import (
    GroundTruthLiberoEpisode,
    build_ground_truth_episode,
)
from libero_runtime.scene_graph import LiberoGroundTruthSceneGraph
from libero_runtime.tools import build_execute_bowl_on_plate_tool


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class LiberoGroundTruthHarness(Harness):
    """Harness with narrow deployment-local GUI controls for the CLI."""

    def __init__(
        self,
        *args: Any,
        gui_episode: GroundTruthLiberoEpisode,
        **kwargs: Any,
    ) -> None:
        self._gui_episode = gui_episode
        super().__init__(*args, **kwargs)

    @property
    def gui_enabled(self) -> bool:
        return self._gui_episode.gui_enabled

    def render_gui(self) -> bool:
        return self._gui_episode.render_gui()

    def gui_is_open(self) -> bool:
        return self._gui_episode.gui_is_open()


def _libero_config(config: dict[str, Any]) -> dict[str, Any]:
    value = config.get("libero", {})
    if not isinstance(value, dict):
        raise TypeError("config.libero must be a mapping")
    return value


def project_text_only_observation(
    raw_observation: dict[str, Any],
    turn: int,
) -> Observation:
    """Publish observation freshness without exposing RGB or raw state arrays."""
    return Observation(
        visuals=(),
        captured_at=turn,
        provenance="libero_ground_truth",
        summary=(
            "Current LIBERO simulator state is available through the text-only "
            "Scene Graph Brief."
        ),
    )


def create_harness(
    config: dict[str, Any],
    session_context: object | None = None,
) -> Harness:
    """Create and reset the fixed task-scoped LIBERO Harness."""
    del session_context
    runtime_config = deepcopy(config)
    libero = _libero_config(runtime_config)
    dataset_path = Path(str(libero.get("dataset_path") or "")).expanduser()
    if not dataset_path.is_absolute():
        dataset_path = REPOSITORY_ROOT / dataset_path
    demo_id = str(libero.get("demo_id", "demo_0"))
    camera_height = int(libero.get("camera_height", 128))
    camera_width = int(libero.get("camera_width", 128))
    gui_enabled = bool(libero.get("gui", False))
    render_camera = str(libero.get("render_camera", "agentview"))

    episode, trajectory = build_ground_truth_episode(
        dataset_path,
        demo_id,
        camera_height=camera_height,
        camera_width=camera_width,
        gui_enabled=gui_enabled,
        render_camera=render_camera,
    )
    if str(libero.get("object_ref", trajectory.object_ref)) != trajectory.object_ref:
        episode.close()
        raise ValueError("config.libero.object_ref does not match the dataset")
    if str(libero.get("target_ref", trajectory.target_ref)) != trajectory.target_ref:
        episode.close()
        raise ValueError("config.libero.target_ref does not match the dataset")

    scene_graph = LiberoGroundTruthSceneGraph(
        episode,
        object_ref=trajectory.object_ref,
        target_ref=trajectory.target_ref,
    )
    tool = build_execute_bowl_on_plate_tool(trajectory)
    runtime = SimulationRuntime(
        episode,
        observation_projector=project_text_only_observation,
        tools=(tool,),
    )
    try:
        runtime.reset(seed=int(libero.get("seed", 0)))
        registry = ToolRegistry()
        runtime.register_tools(registry)
        return LiberoGroundTruthHarness(
            runtime_config,
            gui_episode=episode,
            model=None,
            registry=registry,
            scene_graph=scene_graph,
            observation_provider=runtime.observation_provider,
            evaluator=SimulationTaskEvaluator(),
            post_execution_observation_provider=runtime,
            owned_resources=(runtime,),
        )
    except Exception:
        runtime.close()
        raise


__all__ = [
    "LiberoGroundTruthHarness",
    "create_harness",
    "project_text_only_observation",
]
