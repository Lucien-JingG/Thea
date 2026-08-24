"""Privileged, text-only scene graph backed by LIBERO observations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from harness.world.scene_graph import (
    SceneGraphBrief,
    SceneGraphObjectBrief,
    SceneGraphRobotBrief,
)

from libero_runtime.episode import OBJECT_REF, TARGET_REF


HOLDING_DISTANCE_M = 0.08
GRIPPER_ABS_OPENING = 0.01


class LiberoGroundTruthSceneGraph:
    """Expose stable task refs without publishing any camera evidence."""

    def __init__(
        self,
        episode: Any,
        *,
        object_ref: str = OBJECT_REF,
        target_ref: str = TARGET_REF,
        holding_distance_m: float = HOLDING_DISTANCE_M,
        gripper_abs_opening: float = GRIPPER_ABS_OPENING,
    ) -> None:
        self._episode = episode
        self.object_ref = str(object_ref)
        self.target_ref = str(target_ref)
        self.holding_distance_m = float(holding_distance_m)
        self.gripper_abs_opening = float(gripper_abs_opening)
        self._refresh_counter = 0
        self._observation: Mapping[str, Any] | None = None
        self._confirmed_on = False

    def refresh_from_perception(self) -> None:
        observation = self._episode.observe()
        if not isinstance(observation, Mapping):
            raise TypeError("LIBERO scene graph requires a mapping observation")
        self._observation = observation
        self._refresh_counter += 1

    def brief(self) -> SceneGraphBrief:
        if self._observation is None:
            self.refresh_from_perception()
        assert self._observation is not None
        observation = self._observation
        freshness = self._refresh_counter
        holding = (self.object_ref,) if self._is_holding(observation) else ()
        contents = (self.object_ref,) if self._confirmed_on else ()
        robot_pose = tuple(
            np.concatenate(
                (
                    self._vector(observation, "robot0_eef_pos", 3),
                    self._vector(observation, "robot0_eef_quat", 4),
                )
            ).tolist()
        )
        return SceneGraphBrief(
            objects=(
                SceneGraphObjectBrief(
                    ref=self.object_ref,
                    coarse_position=tuple(
                        self._vector(
                            observation,
                            f"{self.object_ref}_pos",
                            3,
                        ).tolist()
                    ),
                    confidence=1.0,
                    freshness=freshness,
                ),
                SceneGraphObjectBrief(
                    ref=self.target_ref,
                    coarse_position=tuple(
                        self._vector(
                            observation,
                            f"{self.target_ref}_pos",
                            3,
                        ).tolist()
                    ),
                    confidence=1.0,
                    freshness=freshness,
                    contents=contents,
                ),
            ),
            robot=SceneGraphRobotBrief(pose=robot_pose, holding=holding),
            freshness=freshness,
            provenance="libero_ground_truth",
            coordinate_frame="libero_world",
            updated_at=freshness,
        )

    def apply_confirmed_execution(
        self,
        *,
        tool_name: str,
        arguments: dict[str, Any],
        result: dict[str, Any],
        evaluator_verdict: dict[str, Any],
    ) -> dict[str, Any] | None:
        if (
            tool_name == "execute_bowl_on_plate"
            and evaluator_verdict.get("status") == "success"
            and bool(result.get("task_success"))
            and arguments.get("object_ref") == self.object_ref
            and arguments.get("target_ref") == self.target_ref
        ):
            self._confirmed_on = True
            return {
                "success": True,
                "relation": "on",
                "object_ref": self.object_ref,
                "target_ref": self.target_ref,
                "provenance": "confirmed_execution",
            }
        return None

    def _is_holding(self, observation: Mapping[str, Any]) -> bool:
        bowl = self._vector(observation, f"{self.object_ref}_pos", 3)
        eef = self._vector(observation, "robot0_eef_pos", 3)
        gripper = np.asarray(observation.get("robot0_gripper_qpos"), dtype=float)
        if gripper.ndim != 1 or gripper.size < 1:
            raise ValueError("LIBERO observation robot0_gripper_qpos must be a vector")
        return bool(
            np.linalg.norm(bowl - eef) <= self.holding_distance_m
            and np.max(np.abs(gripper)) <= self.gripper_abs_opening
        )

    @staticmethod
    def _vector(
        observation: Mapping[str, Any],
        key: str,
        width: int,
    ) -> np.ndarray:
        if key not in observation:
            raise ValueError(f"LIBERO observation is missing {key}")
        value = np.asarray(observation[key], dtype=float)
        if value.shape != (width,):
            raise ValueError(
                f"LIBERO observation {key} must have shape ({width},); "
                f"received {value.shape}"
            )
        return value


__all__ = [
    "GRIPPER_ABS_OPENING",
    "HOLDING_DISTANCE_M",
    "LiberoGroundTruthSceneGraph",
]
