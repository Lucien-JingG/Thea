"""Standalone RoboTwin deployment for Thea.

The package is intentionally deployment-owned. Public objects are imported
on demand so ``--check`` and documentation tooling do not import SAPIEN,
NumPy, or the WebSocket client.
"""

from importlib import import_module


_EXPORTS = {
    "XPolicyLabActionPolicy": ("robotwin_runtime.xpolicylab", "XPolicyLabActionPolicy"),
    "XPolicyLabPolicyError": ("robotwin_runtime.xpolicylab", "XPolicyLabPolicyError"),
    "build_episode": ("robotwin_runtime.episode", "build_episode"),
    "create_harness": ("robotwin_runtime.factory", "create_harness"),
    "load_task_config": ("robotwin_runtime.episode", "load_task_config"),
    "resolve_robotwin_root": ("robotwin_runtime.episode", "resolve_robotwin_root"),
    "run_episode": ("robotwin_runtime.run", "run_episode"),
}


def __getattr__(name: str):
    try:
        module_name, attribute_name = _EXPORTS[name]
    except KeyError as exc:
        raise AttributeError(name) from exc
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value

__all__ = [
    "XPolicyLabActionPolicy",
    "XPolicyLabPolicyError",
    "build_episode",
    "create_harness",
    "load_task_config",
    "resolve_robotwin_root",
    "run_episode",
]
