"""Launch the bundled bkerler mtkclient with this app's Python."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from adha_pro.installers.packages import bundle_dir


def mtk_root() -> Path:
    return bundle_dir() / "mtkclient"


def mtk_invocation(extra: list[str]) -> tuple[list[str], Path, dict[str, str]]:
    root = mtk_root()
    script = root / "mtk.py"
    if not script.is_file():
        raise FileNotFoundError(f"MTKClient is not bundled: {script}")
    deps = bundle_dir() / "mtk-deps"
    env = os.environ.copy()
    parts = [str(root)]
    if deps.is_dir():
        parts.append(str(deps))
    if env.get("PYTHONPATH"):
        parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    dlls = root / "mtkclient" / "Windows"
    if dlls.is_dir():
        env["PATH"] = str(dlls) + os.pathsep + env.get("PATH", "")
    return [sys.executable, str(script), *extra], root, env
