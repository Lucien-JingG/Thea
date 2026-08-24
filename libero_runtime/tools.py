"""The single model-visible action for the fixed LIBERO task."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from thea_simulation import SimulationToolSpec

from libero_runtime.episode import GroundTruthTrajectory


TOOL_NAME = "execute_bowl_on_plate"


def build_execute_bowl_on_plate_tool(
    trajectory: GroundTruthTrajectory,
) -> SimulationToolSpec:
    """Return a one-shot tool that executes every action through episode.step()."""
    replay_started = False

    def execute(episode: Any, arguments: Mapping[str, Any]) -> Mapping[str, Any]:
        nonlocal replay_started
        if (
            arguments.get("object_ref") != trajectory.object_ref
            or arguments.get("target_ref") != trajectory.target_ref
        ):
            return {
                "success": False,
                "kind": "invalid_task_refs",
                "reason": "Tool arguments do not match the fixed LIBERO task refs.",
                "demo_id": trajectory.demo_id,
                "actions_executed": 0,
                "task_success": False,
                "terminated": False,
                "truncated": False,
            }
        if replay_started:
            return {
                "success": False,
                "kind": "ground_truth_replay_already_used",
                "reason": "This episode permits only one valid trajectory replay.",
                "demo_id": trajectory.demo_id,
                "actions_executed": 0,
                "task_success": False,
                "terminated": True,
                "truncated": True,
            }

        replay_started = True
        count = 0
        last_transition = None
        for action in trajectory.actions:
            last_transition = episode.step(action)
            count += 1
            if (
                last_transition.task_success
                or last_transition.terminated
                or last_transition.truncated
            ):
                break
        task_success = bool(last_transition and last_transition.task_success)
        terminated = bool(last_transition and last_transition.terminated)
        truncated = bool(last_transition and last_transition.truncated)
        if task_success:
            return {
                "success": True,
                "kind": "ground_truth_replay_succeeded",
                "observation": (
                    f"LIBERO reported task success after {count} recorded actions."
                ),
                "demo_id": trajectory.demo_id,
                "actions_executed": count,
                "task_success": True,
                "terminated": terminated,
                "truncated": truncated,
            }
        return {
            "success": False,
            "kind": "ground_truth_replay_failed",
            "reason": (
                "The recorded action trajectory ended before LIBERO reported "
                "task success."
            ),
            "demo_id": trajectory.demo_id,
            "actions_executed": count,
            "task_success": False,
            "terminated": True,
            "truncated": True,
        }

    return SimulationToolSpec(
        name=TOOL_NAME,
        description=(
            "Execute the fixed recorded LIBERO trajectory that puts the black "
            "bowl on the plate. Use only refs from the Scene Graph Brief."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "object_ref": {
                    "type": "string",
                    "enum": [trajectory.object_ref],
                },
                "target_ref": {
                    "type": "string",
                    "enum": [trajectory.target_ref],
                },
            },
            "required": ["object_ref", "target_ref"],
            "additionalProperties": False,
        },
        executor=execute,
        post_condition=(
            "LIBERO reports that akita_black_bowl_1 is on plate_1 through its "
            "native task success predicate."
        ),
    )


__all__ = ["TOOL_NAME", "build_execute_bowl_on_plate_tool"]
