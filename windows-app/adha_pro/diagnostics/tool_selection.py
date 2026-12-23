"""Resolve and revalidate the one Platform-tools copy used for actions."""
from __future__ import annotations

from pathlib import Path
import os

from adha_pro.diagnostics.toolchain import inspect_toolchain


def resolve_tool(name: str, *, platform_tools=None, bundled_platform_tools=None, env=None, windows=None) -> tuple[Path | None, str]:
    if name not in {"adb", "fastboot"}:
        raise ValueError("Only adb and fastboot have a selected Platform-tools copy.")
    inventory = inspect_toolchain(
        platform_tools=platform_tools,
        bundled_platform_tools=bundled_platform_tools,
        env=env,
        windows=windows,
    )
    tool = next((item for item in inventory.tools if item.name == name), None)
    if tool is None or tool.effective is None:
        return None, "No selected executable: inspect the toolchain and install a reviewed copy."
    path = tool.effective.resolved_path
    if not path.is_file():
        return None, f"Selected {name} executable was removed or is unavailable: {path}"
    if os.name == "nt" and not path.suffix.casefold() == ".exe":
        return None, f"Selected {name} executable changed format and was rejected: {path}"
    return path, f"Selected copy: {path}"
