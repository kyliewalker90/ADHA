from __future__ import annotations

import os
from pathlib import Path


def read_user_path() -> str:
    if os.name != "nt":
        return os.environ.get("PATH", "")
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as key:
        try:
            value, _kind = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            return ""
    return str(value)


def add_user_path(folder: Path) -> str:
    folder_text = str(folder)
    if os.name != "nt":
        profile = Path.home() / ".profile"
        line = f'export PATH="{folder_text}:$PATH"'
        existing = profile.read_text(encoding="utf-8") if profile.exists() else ""
        if folder_text in existing:
            return f"Already on PATH via {profile}."
        with profile.open("a", encoding="utf-8") as handle:
            handle.write(f"\n# ADHA Pro\n{line}\n")
        return f"Added to {profile}. New terminals will see {folder_text}. This app already looks there."
    import winreg

    current = read_user_path()
    parts = [part for part in current.split(";") if part]
    if folder_text.lower() in {part.lower() for part in parts}:
        return f"Already on PATH: {folder_text}"
    updated = ";".join([*parts, folder_text])
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, updated)
    return f"Added to the user PATH: {folder_text}. Open a new terminal to pick it up."