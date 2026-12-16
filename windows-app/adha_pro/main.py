from __future__ import annotations

import os
import sys
from pathlib import Path


def data_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) / "ADHA" if local else Path.home() / ".adha"
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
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
    shown = text[-1400:]
    if log is not None:
        shown += f"\n\n{log}"
    if os.name == "nt":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, shown, "ADHA Pro failed to start", 0x10)
        return
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("ADHA Pro failed to start", shown)
        root.destroy()
        return
    except Exception:
        pass
    try:
        import subprocess

        subprocess.run(["zenity", "--error", "--title=ADHA Pro failed to start", f"--text={shown}"], check=False)
    except Exception:
        sys.stderr.write(shown + "\n")


def main() -> int:
    if os.name != "nt":
        os.umask(0o077)
    _pywin32_dlls()
    tools = Path(__file__).resolve().parents[1] / "platform-tools"
    if os.name == "nt" and tools.is_dir():
        os.environ["PATH"] = str(tools) + os.pathsep + os.environ.get("PATH","")
    if sys.argv[1:] == ["--version"]:
        from adha_pro import __version__
        print(f"ADHA Pro {__version__}")
        return 0
    if sys.argv[1:] == ["--help"]:
        print("ADHA Pro: --version | --doctor adb|fastboot|files | --diagnostics | --watch | --support PATH | --help")
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "--doctor":
        import json
        from dataclasses import asdict

        choices = {"adb", "fastboot", "files"}
        if len(sys.argv) != 3 or sys.argv[2] not in choices:
            print("Usage: adha-pro --doctor adb|fastboot|files", file=sys.stderr)
            return 2
        from adha_pro.diagnostics.connection_doctor import diagnose
        from adha_pro.diagnostics.probes import scan_station

        try:
            station, _ = scan_station()
            finding = diagnose(station, workflow=sys.argv[2])
        except (OSError, ValueError, RuntimeError):
            print(json.dumps({"state": "unknown", "ready": False, "title": "Scan could not complete."}))
            return 1
        print(json.dumps(asdict(finding), indent=2))
        return 0
    import logging
    from logging.handlers import RotatingFileHandler
    import threading
    handler = RotatingFileHandler(data_dir() / "application.log", maxBytes=2*1024*1024, backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(asctime)s %(levelname)s %(threadName)s %(message)s")
    logging.info("ADHA startup; Python %s; OS %s", sys.version.split()[0], sys.platform)
    def thread_error(args):
        logging.error("Unhandled worker exception", exc_info=(args.exc_type,args.exc_value,args.exc_traceback))
    threading.excepthook = thread_error
    if len(sys.argv) == 3 and sys.argv[1] == "--support":
        from adha_pro.diagnostics.support import export_support
        from adha_pro.diagnostics.probes import scan_station
        from adha_pro.database.store import LogStore
        station, _ = scan_station()
        print(export_support(Path(sys.argv[2]), station, LogStore(data_dir() / "adha.sqlite"), data_dir()))
        return 0
    if sys.argv[1:] == ["--watch"]:
        import json
        import time
        from datetime import datetime, timezone
        from dataclasses import asdict
        from adha_pro.diagnostics.probes import device_probe
        previous = {}
        try:
            while True:
                current = {(d.mode, d.serial): asdict(d) for d in device_probe()}
                for key in sorted(previous.keys() | current.keys()):
                    before, after = previous.get(key), current.get(key)
                    if before != after:
                        event = "connected" if before is None else "disconnected" if after is None else "changed"
                        print(json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(), "event": event, "device": after or before}), flush=True)
                previous = current
                time.sleep(2)
        except KeyboardInterrupt:
            return 0
    if sys.argv[1:] == ["--diagnostics"]:
        import json
        from dataclasses import asdict
        from adha_pro.diagnostics.probes import scan_station
        from adha_pro.core.score import evaluate
        station, note = scan_station()
        print(json.dumps({"station": asdict(station), "evaluation": asdict(evaluate(station)), "note": note}, indent=2))
        return 0
    try:
        from adha_pro.ui.app import AuditorWindow, Services

        services = Services(data_dir())
        services.logs.add("activity", "Auditor started")
        window = AuditorWindow(services)
        window.report_callback_exception = lambda typ, val, tb: logging.error("GUI callback failed", exc_info=(typ,val,tb))
        window.mainloop()
        return 0
    except Exception:
        logging.exception("Startup failed")
        _report_startup_failure()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
