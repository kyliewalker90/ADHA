from __future__ import annotations

import os
from pathlib import Path


def data_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) / "ADHA" if local else Path.home() / ".adha"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _pywin32_dlls() -> None:
    if os.name != "nt":
        return
    roots = [
        Path(__file__).resolve().parents[1] / "pywin32_system32",
        Path(__file__).resolve().parents[2] / "pkgs" / "pywin32_system32",
    ]
    for folder in roots:
        if not folder.is_dir():
            continue
        os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(str(folder))
        return


def _report_startup_failure() -> None:
    import traceback

    text = traceback.format_exc()
    log = None
    try:
        log = data_dir() / "startup-error.log"
        log.write_text(text, encoding="utf-8")
    except Exception:
        log = None
    if os.name == "nt":
        import ctypes

        shown = text[-1400:]
        if log is not None:
            shown += f"\n\n{log}"
        ctypes.windll.user32.MessageBoxW(None, shown, "ADHA Pro failed to start", 0x10)


def main() -> int:
    try:
        _pywin32_dlls()
        from adha_pro.ui.app import AuditorWindow, Services

        services = Services(data_dir())
        services.logs.add("activity", "Auditor started")
        window = AuditorWindow(services)
        window.mainloop()
        return 0
    except Exception:
        _report_startup_failure()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
