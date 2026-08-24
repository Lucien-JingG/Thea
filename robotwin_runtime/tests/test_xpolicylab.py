from __future__ import annotations

import numpy as np
import pytest

from robotwin_runtime.xpolicylab import (
    XPolicyLabActionPolicy,
    XPolicyLabPolicyError,
    normalize_action_chunk,
    robotwin_obs_to_xpolicylab,
    xpolicylab_action_to_robotwin,
)


class _FakeClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def call(self, *, func_name: str, obs=None):
        self.calls.append((func_name, obs))
        if func_name == "get_action":
            return [
                {
                    "left_arm_joint_state": np.zeros(6, dtype=np.float32),
                    "left_ee_joint_state": np.array([0.2], dtype=np.float32),
                    "right_arm_joint_state": np.ones(6, dtype=np.float32),
                    "right_ee_joint_state": np.array([0.3], dtype=np.float32),
                }
            ]
        return None

    def close(self) -> None:
        self.calls.append(("close", None))


class _Episode:
    instruction = "Pick up both bottles."
    _env = None

    def __init__(self) -> None:
        self.observation = {
            "observation": {},
            "joint_action": {
                "left_arm": np.zeros(6),
                "left_gripper": 0.1,
                "right_arm": np.ones(6),
                "right_gripper": 0.2,
            },
            "endpose": {},
        }
        self.last_transition = None

    def observe(self):
        return self.observation


def test_joint_action_is_flattened_to_dual_arm_qpos() -> None:
    action, action_type = xpolicylab_action_to_robotwin(
        {
            "left_arm_joint_state": np.zeros(6),
            "left_ee_joint_state": [0.2],
            "right_arm_joint_state": np.ones(6),
            "right_ee_joint_state": [0.3],
        },
        action_type="joint",
    )
    assert action_type == "qpos"
    assert action.shape == (14,)
    np.testing.assert_allclose(action[[6, 13]], [0.2, 0.3])


def test_joint_action_dimension_mismatch_is_rejected_against_observation() -> None:
    observation = {
        "joint_action": {
            "left_arm": np.zeros(6),
            "right_arm": np.zeros(6),
        }
    }
    with pytest.raises(XPolicyLabPolicyError, match="dimension 6"):
        xpolicylab_action_to_robotwin(
            {
                "left_arm_joint_state": np.zeros(5),
                "left_ee_joint_state": [0.2],
                "right_arm_joint_state": np.zeros(6),
                "right_ee_joint_state": [0.3],
            },
            action_type="joint",
            current_observation=observation,
        )


def test_ee_action_requires_two_seven_d_pose_vectors() -> None:
    action, action_type = xpolicylab_action_to_robotwin(
        {
            "left_ee_pose": np.zeros(7),
            "left_ee_joint_state": [0.2],
            "right_ee_pose": np.ones(7),
            "right_ee_joint_state": [0.3],
        },
        action_type="ee",
    )
    assert action_type == "ee"
    assert action.shape == (16,)


def test_empty_action_chunk_is_rejected() -> None:
    class EmptyClient(_FakeClient):
        def call(self, *, func_name: str, obs=None):
            self.calls.append((func_name, obs))
            if func_name == "get_action":
                return []
            return None

    policy = XPolicyLabActionPolicy(
        policy_url="ws://127.0.0.1:18080",
        task_name="pick_dual_bottles",
        client=EmptyClient(),
    )
    policy.start_episode(seed=0, instruction="Pick up both bottles.")
    with pytest.raises(XPolicyLabPolicyError, match="empty action chunk"):
        list(policy.actions(_Episode(), {"target": "bottle_1"}))
    policy.close()


def test_observation_payload_contains_xpolicylab_contract() -> None:
    payload = robotwin_obs_to_xpolicylab(
        {
            "observation": {
                "head_camera": {"rgb": np.zeros((2, 3, 3), dtype=np.uint8)},
            },
            "joint_action": {"left_arm": np.zeros(6)},
        },
        instruction="Pick up both bottles.",
    )
    assert payload["data_format_version"] == "v1.0"
    assert payload["instruction"] == "Pick up both bottles."
    assert "cam_head" in payload["vision"]
    assert "left_arm_joint_state" in payload["state"]


def test_policy_call_order_and_action_chunk() -> None:
    client = _FakeClient()
    policy = XPolicyLabActionPolicy(
        policy_url="ws://127.0.0.1:18080",
        task_name="pick_dual_bottles",
        client=client,
    )
    policy.start_episode(seed=0, instruction="Pick up both bottles.")
    actions = list(policy.actions(_Episode(), {"target": "bottle_1"}))
    policy.finish_episode(False)
    policy.close()

    assert actions[0].shape == (14,)
    assert [name for name, _ in client.calls] == [
        "prepare_case",
        "reset",
        "update_obs",
        "get_action",
        "trial_end",
        "close",
    ]
    trial_payload = client.calls[-2][1]
    assert trial_payload["seed"] == 0
    assert trial_payload["success"] is False
