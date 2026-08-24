"""Composition root for a standalone Thea + RoboTwin episode."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from harness import Harness, ToolRegistry
from thea_simulation import (
    SimulationRuntime,
    SimulationTaskEvaluator,
    SimulationToolSpec,
    action_chunk_tool,
    project_robotwin_observation,
)

from robotwin_runtime.episode import build_episode
from robotwin_runtime.xpolicylab import XPolicyLabActionPolicy


def _robotwin_config(config: dict[str, Any]) -> dict[str, Any]:
    value = config.get("robotwin", {})
    if not isinstance(value, dict):
        raise TypeError("config.robotwin must be a mapping")
    return value


def create_harness(
    config: dict[str, Any],
    session_context: object | None = None,
) -> Harness:
    """Create one task-scoped Harness without requiring a Lark channel."""
    del session_context
    runtime_config = deepcopy(config)
    robotwin = _robotwin_config(runtime_config)
    task_name = str(robotwin.get("task_name", "pick_dual_bottles"))
    task_config = str(robotwin.get("task_config", "demo_clean"))
    seed = int(robotwin.get("seed", 0))
    instruction = str(robotwin.get("instruction") or task_name)
    action_type = str(robotwin.get("action_type", "joint"))
    policy_url = str(robotwin.get("policy_url", "ws://127.0.0.1:18080"))
    root_dir = robotwin.get("root_dir")
    frequency = int(robotwin.get("frequency", 30))
    episode_id = int(robotwin.get("episode_id", 0))

    episode = build_episode(
        task_name=task_name,
        task_config=task_config,
        seed=seed,
        instruction=instruction,
        episode_id=episode_id,
        action_type="qpos" if action_type in {"joint", "qpos"} else "ee",
        root_dir=root_dir,
    )
    policy = XPolicyLabActionPolicy(
        policy_url=policy_url,
        task_name=task_name,
        action_type=action_type,
        frequency=frequency,
        evaluation_id=str(robotwin.get("evaluation_id", "thea-robotwin")),
        trial_id=str(robotwin.get("trial_id", f"thea-trial-{episode_id}")),
        action_case_id=str(robotwin.get("action_case_id", f"{task_name}-case")),
    )

    base_pick_object = action_chunk_tool(
        name="pick_object",
        description=(
            "Pick the requested object(s) in the current RoboTwin task using "
            "the connected XPolicyLab manipulation policy."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Object or task target to manipulate.",
                }
            },
            "required": ["target"],
            "additionalProperties": False,
        },
        post_condition="RoboTwin reports that the task success condition is satisfied.",
        policy=policy.actions,
    )
    def execute_pick_object(episode: Any, arguments: dict[str, Any]) -> dict[str, Any]:
        """Make deployment policy failures terminal without changing core APIs."""
        env = getattr(episode, "_env", None)
        before_steps = getattr(env, "take_action_cnt", None)
        try:
            result = dict(base_pick_object.executor(episode, arguments))
        except Exception as exc:
            after_steps = getattr(env, "take_action_cnt", None)
            executed = 0
            if isinstance(before_steps, int) and isinstance(after_steps, int):
                executed = max(0, after_steps - before_steps)
            return {
                "success": False,
                "reason": f"XPolicyLab policy failed ({type(exc).__name__}).",
                "kind": "policy_error",
                "error_type": type(exc).__name__,
                "actions_executed": executed,
                "task_success": False,
                "terminated": True,
                "truncated": True,
            }
        if int(result.get("actions_executed", 0)) == 0:
            result.update(
                {
                    "terminated": True,
                    "truncated": True,
                    "task_success": False,
                }
            )
        return result

    pick_object = SimulationToolSpec(
        name=base_pick_object.name,
        description=base_pick_object.description,
        input_schema=base_pick_object.input_schema,
        executor=execute_pick_object,
        post_condition=base_pick_object.post_condition,
    )
    runtime = SimulationRuntime(
        episode,
        observation_projector=project_robotwin_observation,
        tools=(pick_object,),
    )

    try:
        runtime.reset(seed=seed)
        policy.start_episode(seed=seed, instruction=instruction)
        registry = ToolRegistry()
        runtime.register_tools(registry)
        return Harness(
            runtime_config,
            model=None,
            registry=registry,
            observation_provider=runtime.observation_provider,
            evaluator=SimulationTaskEvaluator(),
            post_execution_observation_provider=runtime,
            owned_resources=(runtime, policy),
        )
    except Exception:
        policy.close()
        runtime.close()
        raise


__all__ = ["create_harness"]
