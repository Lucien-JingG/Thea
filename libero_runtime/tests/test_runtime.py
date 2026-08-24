from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from harness import Harness, ToolRegistry
from harness.context import ModelResponse, ToolCall
from harness.evaluation.contract import EvaluationRequest
from thea_simulation import (
    SimulationRuntime,
    SimulationTaskEvaluator,
    SimulationTransition,
)

from libero_runtime.episode import (
    GroundTruthTrajectory,
    INSTRUCTION,
    OBJECT_REF,
    TARGET_REF,
    build_ground_truth_episode,
    load_ground_truth_trajectory,
)
from libero_runtime.factory import project_text_only_observation
from libero_runtime.scene_graph import LiberoGroundTruthSceneGraph
from libero_runtime.tools import build_execute_bowl_on_plate_tool


def _env_args() -> dict[str, Any]:
    return {
        "env_kwargs": {},
        "mimicgen_env_type": "libero",
        "libero": {
            "problem_name": "libero_kitchen_tabletop_manipulation",
            "language_instruction": INSTRUCTION,
            "bddl_file_content": (
                f"(:language {INSTRUCTION})\n"
                f"(:objects {OBJECT_REF} - bowl {TARGET_REF} - plate)"
            ),
        },
    }


def _write_dataset(
    path: Path,
    *,
    actions: np.ndarray | None = None,
    include_states: bool = True,
    include_model: bool = True,
) -> None:
    h5py = pytest.importorskip("h5py")
    with h5py.File(path, "w") as data_file:
        data = data_file.create_group("data")
        data.attrs["env_args"] = json.dumps(_env_args())
        demo = data.create_group("demo_0")
        if include_states:
            demo.create_dataset("states", data=np.zeros((2, 45)))
        demo.create_dataset(
            "actions",
            data=np.zeros((2, 7)) if actions is None else actions,
        )
        if include_model:
            demo.attrs["model_file"] = "<mujoco/>"


def test_loader_validates_and_loads_fixed_contract(tmp_path: Path) -> None:
    dataset = tmp_path / "demo.hdf5"
    _write_dataset(dataset)

    trajectory = load_ground_truth_trajectory(dataset, "demo_0")

    assert trajectory.demo_id == "demo_0"
    assert trajectory.initial_state.shape == (45,)
    assert trajectory.actions.shape == (2, 7)
    assert trajectory.instruction == INSTRUCTION
    assert trajectory.object_ref == OBJECT_REF
    assert trajectory.target_ref == TARGET_REF
    assert not trajectory.actions.flags.writeable


@pytest.mark.parametrize(
    ("options", "match"),
    [
        ({"include_states": False}, "missing states"),
        ({"include_model": False}, "missing model_file"),
        ({"actions": np.zeros((2, 6))}, r"shape \(N, 7\)"),
    ],
)
def test_loader_rejects_invalid_episode_schema(
    tmp_path: Path,
    options: dict[str, Any],
    match: str,
) -> None:
    dataset = tmp_path / "demo.hdf5"
    _write_dataset(dataset, **options)
    with pytest.raises(ValueError, match=match):
        load_ground_truth_trajectory(dataset, "demo_0")


def _observation(*, holding: bool = False) -> dict[str, np.ndarray]:
    bowl = np.array([0.0, 0.0, 0.1])
    return {
        f"{OBJECT_REF}_pos": bowl,
        f"{TARGET_REF}_pos": np.array([0.2, 0.1, 0.05]),
        "robot0_eef_pos": bowl + (np.array([0.01, 0.0, 0.0]) if holding else 0.3),
        "robot0_eef_quat": np.array([0.0, 0.0, 0.0, 1.0]),
        "robot0_gripper_qpos": np.array([0.005, -0.005]) if holding else np.array([0.02, -0.02]),
    }


class _SceneEpisode:
    def __init__(self, observation: dict[str, np.ndarray]) -> None:
        self.observation = observation

    def observe(self) -> dict[str, np.ndarray]:
        return self.observation


def test_scene_graph_has_stable_refs_positions_and_confirmed_relation() -> None:
    episode = _SceneEpisode(_observation())
    graph = LiberoGroundTruthSceneGraph(episode)
    graph.refresh_from_perception()
    initial = graph.brief()

    assert [item.ref for item in initial.objects] == [OBJECT_REF, TARGET_REF]
    assert initial.objects[0].coarse_position == (0.0, 0.0, 0.1)
    assert initial.robot is not None and initial.robot.holding == ()
    assert len(initial.robot.pose or ()) == 7
    assert initial.coordinate_frame == "libero_world"
    assert initial.freshness == 1

    episode.observation = _observation(holding=True)
    graph.refresh_from_perception()
    assert graph.brief().robot.holding == (OBJECT_REF,)
    update = graph.apply_confirmed_execution(
        tool_name="execute_bowl_on_plate",
        arguments={"object_ref": OBJECT_REF, "target_ref": TARGET_REF},
        result={"task_success": True},
        evaluator_verdict={"status": "success"},
    )
    assert update and update["relation"] == "on"
    assert graph.brief().objects[1].contents == (OBJECT_REF,)


class _FakeEpisode:
    benchmark = "libero"
    task_id = "libero-ground-truth:demo_0"
    instruction = INSTRUCTION

    def __init__(self, success_at: int | None = 1) -> None:
        self.success_at = success_at
        self.steps = 0
        self.closed = False
        self.last_transition: SimulationTransition | None = None
        self.observation = _observation()

    def reset(self, *, seed: int | None = None):
        del seed
        self.steps = 0
        self.last_transition = None
        return self.observation

    def observe(self):
        return self.observation

    def step(self, action):
        del action
        self.steps += 1
        success = self.success_at is not None and self.steps >= self.success_at
        self.last_transition = SimulationTransition(
            observation=self.observation,
            task_success=success,
        )
        return self.last_transition

    def close(self):
        self.closed = True


def _trajectory(action_count: int = 2) -> GroundTruthTrajectory:
    return GroundTruthTrajectory(
        demo_id="demo_0",
        model_xml="<mujoco/>",
        initial_state=np.zeros(45),
        actions=np.zeros((action_count, 7)),
        instruction=INSTRUCTION,
        object_ref=OBJECT_REF,
        target_ref=TARGET_REF,
    )


def test_tool_rejects_refs_without_actions_and_replays_only_once() -> None:
    episode = _FakeEpisode(success_at=1)
    tool = build_execute_bowl_on_plate_tool(_trajectory())

    invalid = tool.executor(
        episode,
        {"object_ref": "wrong", "target_ref": TARGET_REF},
    )
    assert invalid["kind"] == "invalid_task_refs"
    assert invalid["actions_executed"] == 0
    assert episode.steps == 0

    success = tool.executor(
        episode,
        {"object_ref": OBJECT_REF, "target_ref": TARGET_REF},
    )
    assert success["task_success"] is True
    assert success["actions_executed"] == 1
    repeated = tool.executor(
        episode,
        {"object_ref": OBJECT_REF, "target_ref": TARGET_REF},
    )
    assert repeated["kind"] == "ground_truth_replay_already_used"
    assert repeated["actions_executed"] == 0


def test_exhausted_trajectory_is_evaluator_failure() -> None:
    episode = _FakeEpisode(success_at=None)
    tool = build_execute_bowl_on_plate_tool(_trajectory(action_count=2))
    runtime = SimulationRuntime(
        episode,
        observation_projector=project_text_only_observation,
        tools=(tool,),
    )
    runtime.reset()
    registry = ToolRegistry()
    runtime.register_tools(registry)
    result = registry.call_tool(
        tool.name,
        {"object_ref": OBJECT_REF, "target_ref": TARGET_REF},
    )
    evidence = runtime.capture(result["run_id"])
    verdict = SimulationTaskEvaluator().evaluate(
        EvaluationRequest(
            post_condition=tool.post_condition,
            post_execution_observation=evidence,
        )
    )
    assert result["kind"] == "ground_truth_replay_failed"
    assert result["terminated"] is True and result["truncated"] is True
    assert verdict.status == "failure"
    runtime.close()


@pytest.mark.parametrize("_run_index", range(10))
def test_scripted_model_closes_text_only_success_loop(_run_index: int) -> None:
    del _run_index
    episode = _FakeEpisode(success_at=1)
    trajectory = _trajectory()
    tool = build_execute_bowl_on_plate_tool(trajectory)
    runtime = SimulationRuntime(
        episode,
        observation_projector=project_text_only_observation,
        tools=(tool,),
    )
    runtime.reset()
    registry = ToolRegistry()
    runtime.register_tools(registry)
    scene_graph = LiberoGroundTruthSceneGraph(episode)

    class ScriptedModel:
        def __init__(self) -> None:
            self.calls = 0

        def call(self, context, tools=None):
            self.calls += 1
            assert "image_url" not in json.dumps(context.messages_for_model())
            if self.calls == 1:
                assert [item["name"] for item in tools or []] == [tool.name]
                return ModelResponse(
                    tool_calls=[
                        ToolCall(
                            "replay-1",
                            tool.name,
                            {"object_ref": OBJECT_REF, "target_ref": TARGET_REF},
                        )
                    ]
                )
            return ModelResponse(text="Done.")

    harness = Harness(
        {
            "servers": [],
            "context": {"compaction": {"enabled": False}},
            "evaluation": {
                "required_tools": [tool.name],
                "segment_tools": [tool.name],
                "max_segments": 1,
            },
        },
        model=ScriptedModel(),
        registry=registry,
        scene_graph=scene_graph,
        observation_provider=runtime.observation_provider,
        evaluator=SimulationTaskEvaluator(),
        post_execution_observation_provider=runtime,
        owned_resources=(runtime,),
    )
    events = list(harness.run_stream(INSTRUCTION))
    harness.close()
    assert any(
        event.get("type") == "tool_call" and event.get("name") == tool.name
        for event in events
    )
    assert any(
        event.get("type") == "tool_result"
        and event.get("name") == "evaluate_run"
        and event["result"]["evaluation"]["status"] == "success"
        for event in events
    )
    assert events[-1]["type"] == "done"
    assert events[-1]["task_status"] == "completed"
    assert episode.closed


def test_resource_closes_when_model_returns_no_tool_call() -> None:
    episode = _FakeEpisode()
    runtime = SimulationRuntime(
        episode,
        observation_projector=project_text_only_observation,
        tools=(build_execute_bowl_on_plate_tool(_trajectory()),),
    )
    runtime.reset()
    registry = ToolRegistry()
    runtime.register_tools(registry)

    class FinalModel:
        def call(self, context, tools=None):
            del context, tools
            return ModelResponse(text="No action selected.")

    harness = Harness(
        {"servers": [], "context": {"compaction": {"enabled": False}}},
        model=FinalModel(),
        registry=registry,
        scene_graph=LiberoGroundTruthSceneGraph(episode),
        observation_provider=runtime.observation_provider,
        owned_resources=(runtime,),
    )
    list(harness.run_stream(INSTRUCTION))
    harness.close()
    assert episode.closed


def test_resource_closes_after_tool_exception() -> None:
    class RaisingEpisode(_FakeEpisode):
        def step(self, action):
            del action
            raise RuntimeError("simulator fault")

    episode = RaisingEpisode()
    runtime = SimulationRuntime(
        episode,
        observation_projector=project_text_only_observation,
        tools=(build_execute_bowl_on_plate_tool(_trajectory()),),
    )
    runtime.reset()
    registry = ToolRegistry()
    runtime.register_tools(registry)

    class ToolModel:
        def call(self, context, tools=None):
            del context, tools
            return ModelResponse(
                tool_calls=[
                    ToolCall(
                        "replay-error",
                        "execute_bowl_on_plate",
                        {"object_ref": OBJECT_REF, "target_ref": TARGET_REF},
                    )
                ]
            )

    harness = Harness(
        {
            "servers": [],
            "context": {"compaction": {"enabled": False}},
            "evaluation": {"required_tools": [], "segment_tools": []},
        },
        model=ToolModel(),
        registry=registry,
        scene_graph=LiberoGroundTruthSceneGraph(episode),
        observation_provider=runtime.observation_provider,
        owned_resources=(runtime,),
    )
    list(harness.run_stream(INSTRUCTION, max_turns=1))
    harness.close()
    assert episode.closed


@pytest.mark.skipif(
    os.environ.get("RUN_LIBERO_INTEGRATION") != "1",
    reason="set RUN_LIBERO_INTEGRATION=1 under python-libero",
)
def test_real_demo_reaches_native_libero_success() -> None:
    dataset = Path(
        "../LIBERO/mimic_logs/mimicgen-20260729-204355/generation/"
        "libero_bowl_on_plate_smoke/demo.hdf5"
    )
    episode, trajectory = build_ground_truth_episode(dataset, "demo_0")
    try:
        episode.reset(seed=0)
        transition = None
        actions_executed = 0
        for action in trajectory.actions:
            transition = episode.step(action)
            actions_executed += 1
            if transition.task_success:
                break
        assert transition is not None and transition.task_success
        assert actions_executed == 479
        assert trajectory.actions.shape == (497, 7)
    finally:
        episode.close()
