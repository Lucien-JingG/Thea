"""XPolicyLab WebSocket bridge used as a RoboTwin primitive policy."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np


CAMERA_NAME_MAP = {
    "head_camera": "cam_head",
    "left_camera": "cam_left_wrist",
    "right_camera": "cam_right_wrist",
}


class XPolicyLabPolicyError(RuntimeError):
    """Raised when the XPolicyLab policy cannot produce a valid action."""


def _first_present(action: Mapping[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        if key in action:
            return action[key]
    return None


def _current_joint_arm(
    observation: Mapping[str, Any] | None,
    side: str,
) -> np.ndarray | None:
    if observation is None:
        return None
    joint_action = observation.get("joint_action", {})
    if not isinstance(joint_action, Mapping):
        return None
    value = joint_action.get(f"{side}_arm")
    return None if value is None else np.asarray(value, dtype=np.float32).reshape(-1)


def _current_arm_dim(
    observation: Mapping[str, Any] | None,
    side: str,
    *,
    action_type: str,
) -> int | None:
    if action_type == "qpos":
        value = _current_joint_arm(observation, side)
    else:
        value = _current_ee_pose(observation, side)
    return None if value is None else int(value.size)


def _current_gripper(
    observation: Mapping[str, Any] | None,
    side: str,
) -> float | None:
    if observation is None:
        return None
    joint_action = observation.get("joint_action", {})
    endpose = observation.get("endpose", {})
    if isinstance(joint_action, Mapping) and f"{side}_gripper" in joint_action:
        return float(np.asarray(joint_action[f"{side}_gripper"]).reshape(-1)[0])
    if isinstance(endpose, Mapping) and f"{side}_gripper" in endpose:
        return float(np.asarray(endpose[f"{side}_gripper"]).reshape(-1)[0])
    return None


def _current_ee_pose(
    observation: Mapping[str, Any] | None,
    side: str,
) -> np.ndarray | None:
    if observation is None:
        return None
    endpose = observation.get("endpose", {})
    if not isinstance(endpose, Mapping):
        return None
    value = endpose.get(f"{side}_endpose")
    return None if value is None else np.asarray(value, dtype=np.float32).reshape(-1)


def _action_array(
    action: Mapping[str, Any],
    keys: tuple[str, ...],
    *,
    fallback: np.ndarray | None,
    name: str,
    expected_dim: int | None = None,
) -> np.ndarray:
    value = _first_present(action, keys)
    if value is None:
        if fallback is None:
            raise XPolicyLabPolicyError(
                f"Missing {name}; tried keys: {', '.join(keys)}"
            )
        result = fallback
    else:
        try:
            result = np.asarray(value, dtype=np.float32).reshape(-1)
        except (TypeError, ValueError) as exc:
            raise XPolicyLabPolicyError(f"{name} is not a numeric vector") from exc
    if expected_dim is not None and result.size != expected_dim:
        raise XPolicyLabPolicyError(
            f"{name} must have dimension {expected_dim}, got {result.size}"
        )
    return result


def _action_gripper(
    action: Mapping[str, Any],
    keys: tuple[str, ...],
    *,
    fallback: float | None,
    name: str,
) -> float:
    value = _first_present(action, keys)
    if value is None:
        if fallback is None:
            raise XPolicyLabPolicyError(
                f"Missing {name}; tried keys: {', '.join(keys)}"
            )
        return float(fallback)
    try:
        values = np.asarray(value, dtype=np.float32).reshape(-1)
    except (TypeError, ValueError) as exc:
        raise XPolicyLabPolicyError(f"{name} is not a numeric scalar") from exc
    if values.size != 1:
        raise XPolicyLabPolicyError(f"{name} must be scalar, got {values.size} values")
    return float(values[0])


def normalize_robotwin_action_type(action_type: str) -> str:
    normalized = str(action_type).strip().lower()
    if normalized in {"joint", "qpos"}:
        return "qpos"
    if normalized in {"ee", "endpose"}:
        return "ee"
    raise ValueError("action_type must be joint/qpos or ee/endpose")


def xpolicylab_action_to_robotwin(
    action: Any,
    *,
    action_type: str,
    current_observation: Mapping[str, Any] | None = None,
) -> tuple[np.ndarray, str]:
    """Normalize one XPolicyLab action to RoboTwin's flat action vector."""
    robotwin_action_type = normalize_robotwin_action_type(action_type)
    if not isinstance(action, Mapping):
        try:
            result = np.asarray(action, dtype=np.float32).reshape(-1)
        except (TypeError, ValueError) as exc:
            raise XPolicyLabPolicyError("Policy returned a non-numeric action") from exc
        if result.size == 0:
            raise XPolicyLabPolicyError("Policy returned an empty action")
        return result, robotwin_action_type

    robotwin_action_type = normalize_robotwin_action_type(
        str(action.get("action_type", action_type))
    )
    if robotwin_action_type == "qpos":
        left_dim = _current_arm_dim(
            current_observation, "left", action_type=robotwin_action_type
        )
        right_dim = _current_arm_dim(
            current_observation, "right", action_type=robotwin_action_type
        )
        left_arm = _action_array(
            action,
            ("left_arm_joint_state", "left_arm_joint", "left_joint_state", "arm_joint_state", "joint_state"),
            fallback=_current_joint_arm(current_observation, "left"),
            name="left arm joint action",
            expected_dim=left_dim,
        )
        right_arm = _action_array(
            action,
            ("right_arm_joint_state", "right_arm_joint", "right_joint_state"),
            fallback=_current_joint_arm(current_observation, "right"),
            name="right arm joint action",
            expected_dim=right_dim,
        )
        left_gripper = _action_gripper(
            action,
            ("left_ee_joint_state", "left_gripper", "left_gripper_pos", "ee_joint_state"),
            fallback=_current_gripper(current_observation, "left"),
            name="left gripper action",
        )
        right_gripper = _action_gripper(
            action,
            ("right_ee_joint_state", "right_gripper", "right_gripper_pos"),
            fallback=_current_gripper(current_observation, "right"),
            name="right gripper action",
        )
    else:
        left_arm = _action_array(
            action,
            ("left_ee_pose", "left_endpose", "ee_pose"),
            fallback=_current_ee_pose(current_observation, "left"),
            name="left ee action",
            expected_dim=7,
        )
        right_arm = _action_array(
            action,
            ("right_ee_pose", "right_endpose"),
            fallback=_current_ee_pose(current_observation, "right"),
            name="right ee action",
            expected_dim=7,
        )
        left_gripper = _action_gripper(
            action,
            ("left_ee_joint_state", "left_gripper", "left_gripper_pos", "ee_joint_state"),
            fallback=_current_gripper(current_observation, "left"),
            name="left gripper action",
        )
        right_gripper = _action_gripper(
            action,
            ("right_ee_joint_state", "right_gripper", "right_gripper_pos"),
            fallback=_current_gripper(current_observation, "right"),
            name="right gripper action",
        )

    flat = np.concatenate(
        [
            left_arm.astype(np.float32),
            np.asarray([left_gripper], dtype=np.float32),
            right_arm.astype(np.float32),
            np.asarray([right_gripper], dtype=np.float32),
        ]
    )
    if flat.size == 0:
        raise XPolicyLabPolicyError("Policy returned an empty action")
    return flat, robotwin_action_type


def normalize_action_chunk(actions: Any) -> list[Any]:
    if actions is None:
        return []
    if isinstance(actions, Mapping) and "actions" in actions:
        return normalize_action_chunk(actions["actions"])
    if isinstance(actions, Mapping):
        return [actions]
    if isinstance(actions, np.ndarray):
        if actions.ndim == 0:
            raise XPolicyLabPolicyError("Scalar actions are not supported")
        return [actions] if actions.ndim == 1 else [row for row in actions]
    if isinstance(actions, Sequence) and not isinstance(actions, (str, bytes, bytearray)):
        if len(actions) == 0:
            return []
        try:
            array = np.asarray(actions)
        except (TypeError, ValueError) as exc:
            raise XPolicyLabPolicyError("Policy returned malformed action sequence") from exc
        if array.dtype != object and array.ndim == 1:
            return [array]
        return list(actions)
    raise XPolicyLabPolicyError(
        f"Unsupported policy action response type: {type(actions).__name__}"
    )


def _convert_camera(camera: Mapping[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if "rgb" in camera:
        color = np.asarray(camera["rgb"])
        result["color"] = color
        result["shape"] = tuple(color.shape[:2])
    if "depth" in camera:
        result["depth"] = np.asarray(camera["depth"])
    for source, target in (
        ("intrinsic_cv", "intrinsic_matrix"),
        ("intrinsic_matrix", "intrinsic_matrix"),
        ("extrinsic_cv", "extrinsics_matrix"),
        ("extrinsics_matrix", "extrinsics_matrix"),
    ):
        if source in camera:
            result[target] = np.asarray(camera[source], dtype=np.float32)
    if "shape" in camera:
        result["shape"] = tuple(camera["shape"])
    return result


def robotwin_obs_to_xpolicylab(
    observation: Mapping[str, Any],
    *,
    instruction: str,
    env_idx: int = 0,
    frequency: int = 30,
    task_env: Any | None = None,
) -> dict[str, Any]:
    """Build the XPolicyLab v1.0 observation payload."""
    source = observation.get("observation", {})
    vision: dict[str, Any] = {}
    if isinstance(source, Mapping):
        for robotwin_name, xpolicylab_name in CAMERA_NAME_MAP.items():
            camera = source.get(robotwin_name)
            if isinstance(camera, Mapping):
                vision[xpolicylab_name] = _convert_camera(camera)
    if "third_view_rgb" in observation:
        color = np.asarray(observation["third_view_rgb"])
        vision["cam_third_view"] = {
            "color": color,
            "shape": tuple(color.shape[:2]),
        }

    state: dict[str, Any] = {}
    joint_action = observation.get("joint_action", {})
    endpose = observation.get("endpose", {})
    if isinstance(joint_action, Mapping):
        for side in ("left", "right"):
            arm = joint_action.get(f"{side}_arm")
            gripper = joint_action.get(f"{side}_gripper")
            if arm is not None:
                state[f"{side}_arm_joint_state"] = np.asarray(arm, dtype=np.float32)
            if gripper is not None:
                state[f"{side}_ee_joint_state"] = np.asarray([gripper], dtype=np.float32)
    if isinstance(endpose, Mapping):
        for side in ("left", "right"):
            pose = endpose.get(f"{side}_endpose")
            gripper = endpose.get(f"{side}_gripper")
            if f"{side}_ee_joint_state" not in state and gripper is not None:
                state[f"{side}_ee_joint_state"] = np.asarray([gripper], dtype=np.float32)
            if pose is not None:
                state[f"{side}_ee_pose"] = np.asarray(pose, dtype=np.float32)
    if task_env is not None and hasattr(task_env, "robot"):
        robot = task_env.robot
        for side, method_name in (
            ("left", "get_left_tcp_pose"),
            ("right", "get_right_tcp_pose"),
        ):
            method = getattr(robot, method_name, None)
            if callable(method):
                state[f"{side}_tcp_pose"] = np.asarray(method(), dtype=np.float32)

    instruction_text = str(instruction or "")
    return {
        "data_format_version": "v1.0",
        "instruction": instruction_text,
        "instructions": [instruction_text] if instruction_text else [],
        "env_idx": int(env_idx),
        "vision": vision,
        "state": state,
        "additional_info": {"frequency": int(frequency)},
    }


class XPolicyLabActionPolicy:
    """Stateful single-environment XPolicyLab policy client."""

    def __init__(
        self,
        *,
        policy_url: str,
        task_name: str,
        action_type: str = "joint",
        frequency: int = 30,
        evaluation_id: str = "thea-robotwin",
        trial_id: str = "thea-robotwin-trial",
        action_case_id: str = "thea-robotwin-case",
        client: Any | None = None,
    ) -> None:
        if not str(policy_url).strip():
            raise ValueError("policy_url must not be empty")
        if int(frequency) < 1:
            raise ValueError("frequency must be positive")
        self.policy_url = str(policy_url).strip()
        self.task_name = str(task_name).strip()
        self.action_type = str(action_type).strip().lower()
        normalize_robotwin_action_type(self.action_type)
        self.frequency = int(frequency)
        self._client = client
        self._evaluation_id = evaluation_id
        self._trial_id = trial_id
        self._action_case_id = action_case_id
        self._started = False
        self._trial_ended = False
        self._seed: int | None = None
        self._instruction = ""
        self.last_success = False

    @property
    def client(self) -> Any:
        if self._client is None:
            try:
                from client_server.ws.model_client import WsModelClient
            except ImportError as exc:
                raise ImportError(
                    "XPolicyLab WebSocket client is unavailable. Run this in "
                    "the RoboTwin environment or inject a client for tests."
                ) from exc
            self._client = WsModelClient(
                url=self.policy_url,
                evaluation_id=self._evaluation_id,
                trial_id=self._trial_id,
                action_case_id=self._action_case_id,
            )
        return self._client

    def start_episode(self, *, seed: int, instruction: str) -> None:
        if self._started:
            raise RuntimeError("XPolicyLab policy episode has already started")
        client = self.client
        try:
            client.call(
                func_name="prepare_case",
                obs={
                    "task_name": self.task_name,
                    "seed": int(seed),
                    "instruction": str(instruction),
                    "action_type": self.action_type,
                },
            )
        except (AttributeError, NotImplementedError):
            pass
        client.call(func_name="reset")
        self._seed = int(seed)
        self._instruction = str(instruction)
        self._started = True
        self._trial_ended = False
        self.last_success = False

    def actions(self, episode: Any, _arguments: Mapping[str, Any]) -> Any:
        if not self._started:
            raise RuntimeError("start_episode() must be called before actions()")
        observation = episode.observe()
        client = self.client
        payload = robotwin_obs_to_xpolicylab(
            observation,
            instruction=episode.instruction,
            env_idx=0,
            frequency=self.frequency,
            task_env=getattr(episode, "_env", None),
        )
        client.call(func_name="update_obs", obs=payload)
        chunk = normalize_action_chunk(client.call(func_name="get_action"))
        if not chunk:
            raise XPolicyLabPolicyError("Policy returned an empty action chunk")

        for raw_action in chunk:
            flat_action, _robotwin_action_type = xpolicylab_action_to_robotwin(
                raw_action,
                action_type=self.action_type,
                current_observation=observation,
            )
            yield flat_action
            transition = episode.last_transition
            if transition is not None and transition.task_success:
                self.last_success = True
                break
            observation = episode.observe()
            if transition is not None and transition.truncated:
                break

    def finish_episode(self, success: bool | None = None) -> None:
        if not self._started or self._trial_ended:
            return
        self.last_success = self.last_success if success is None else bool(success)
        try:
            self.client.call(
                func_name="trial_end",
                obs={
                    "task_name": self.task_name,
                    "seed": self._seed,
                    "success": bool(self.last_success),
                },
            )
        except (AttributeError, NotImplementedError):
            pass
        self._trial_ended = True

    def close(self) -> None:
        self.finish_episode()
        client = self._client
        if client is not None:
            close = getattr(client, "close", None)
            if callable(close):
                close()
        self._client = None
        self._started = False
        self._seed = None
        self._instruction = ""


__all__ = [
    "XPolicyLabActionPolicy",
    "XPolicyLabPolicyError",
    "normalize_action_chunk",
    "normalize_robotwin_action_type",
    "robotwin_obs_to_xpolicylab",
    "xpolicylab_action_to_robotwin",
]
