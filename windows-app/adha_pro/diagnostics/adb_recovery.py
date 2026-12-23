"""Observable and guarded ADB server controls for Windows and Linux."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import re

import psutil

from adha_pro.core.operation_guard import OperationTracker
from adha_pro.diagnostics.probes import run_cmd
from adha_pro.diagnostics.tool_selection import resolve_tool

_SERIAL = re.compile(r"[A-Za-z0-9._:-]{1,256}", re.ASCII)
_VERSION = re.compile(r"Version\s+([0-9]+(?:\.[0-9]+){1,3})", re.IGNORECASE | re.ASCII)


@dataclass(frozen=True)
class AdbServerEvidence:
    selected_path: str
    selected_version: str | None
    server_running: bool | None
    ownership: str
    note: str


@dataclass(frozen=True)
class AdbServerAction:
    action: str
    status: str
    detail: str
    evidence: AdbServerEvidence | None = None


def _process_executables():
    paths = []
    try:
        listeners = psutil.net_connections(kind="inet")
        server_pids = {
            item.pid for item in listeners
            if item.pid is not None
            and item.status == psutil.CONN_LISTEN
            and getattr(item.laddr, "port", None) == 5037
        }
        for pid in server_pids:
            try:
                process = psutil.Process(pid)
                name = process.name().casefold()
                path = process.exe()
                if name in {"adb", "adb.exe"} and path:
                    paths.append(Path(path))
            except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
                continue
    except (OSError, RuntimeError, psutil.AccessDenied):
        return None
    return tuple(paths)


def inspect_server(*, runner=run_cmd, resolver=resolve_tool, process_executables=_process_executables):
    selected, note = resolver("adb")
    if selected is None:
        return AdbServerEvidence("", None, None, "unknown", note)
    selected = Path(selected)
    status, output = runner([str(selected), "version"], timeout=8)
    version_match = _VERSION.search(output) if status == 0 else None
    version = version_match.group(1) if version_match else None
    processes = process_executables()
    if processes is None:
        running, ownership = None, "unknown"
    elif not processes:
        running, ownership = False, "not running"
    else:
        running = True
        expected = os.path.normcase(os.path.realpath(selected))
        same = any(os.path.normcase(os.path.realpath(path)) == expected for path in processes)
        ownership = "selected tool" if same else "other ADB executable"
    return AdbServerEvidence(
        str(selected), version, running, ownership,
        "Process ownership is based on executable paths; ADHA does not inspect command-line arguments.",
    )


def start_server(
    *, tracker: OperationTracker, runner=run_cmd, resolver=resolve_tool,
    process_executables=_process_executables,
):
    with tracker.begin("adb-server-start", exclusive=True):
        selected, note = resolver("adb")
        if selected is None:
            raise RuntimeError(note)
        version_code, version_text = runner([str(selected), "version"], timeout=8)
        if version_code:
            raise RuntimeError("The selected ADB executable did not report its version.")
        match = _VERSION.search(version_text)
        before = inspect_server(
            runner=runner, resolver=resolver, process_executables=process_executables
        )
        code, text = runner([str(selected), "start-server"], timeout=20)
        if code:
            raise RuntimeError((text or "ADB server could not start.")[:300])
        after = inspect_server(
            runner=runner, resolver=resolver, process_executables=process_executables
        )
        detail = "ADB server start requested."
        if match:
            detail += f" Selected ADB version {match.group(1)}."
        if before.server_running and before.ownership == "other ADB executable":
            detail += " An ADB server from another executable was already running."
        return AdbServerAction("start", "started" if after.server_running else "requested", detail, after)


def stop_server(
    *,
    tracker: OperationTracker,
    acknowledge_disruption: bool,
    runner=run_cmd,
    resolver=resolve_tool,
    process_executables=_process_executables,
):
    if not acknowledge_disruption:
        raise ValueError("Explicitly confirm that stopping ADB can disconnect all ADB applications.")
    with tracker.begin("adb-server-stop", exclusive=True):
        evidence = inspect_server(
            runner=runner, resolver=resolver, process_executables=process_executables
        )
        if evidence.server_running is False:
            return AdbServerAction("stop", "already_stopped", "No ADB process was observed.", evidence)
        selected, note = resolver("adb")
        if selected is None:
            raise RuntimeError(note)
        if evidence.server_running is None or evidence.ownership == "unknown":
            raise RuntimeError("ADB process ownership is unknown; refusing a host-wide stop.")
        code, text = runner([str(selected), "kill-server"], timeout=20)
        if code:
            raise RuntimeError((text or "ADB server could not be stopped.")[:300])
        after = inspect_server(
            runner=runner, resolver=resolver, process_executables=process_executables
        )
        if after.server_running is not False:
            return AdbServerAction("stop", "unverified", "Stop was requested; process exit could not be verified.", after)
        return AdbServerAction("stop", "stopped", "ADB server stopped after explicit disruption confirmation.", after)


def reconnect_device(serial: str, *, tracker: OperationTracker, runner=run_cmd, resolver=resolve_tool):
    if not isinstance(serial, str) or not _SERIAL.fullmatch(serial):
        raise ValueError("Select one currently visible device before reconnecting.")
    with tracker.begin("adb-device-reconnect"):
        selected, note = resolver("adb")
        if selected is None:
            raise RuntimeError(note)
        code, text = runner([str(selected), "-s", serial, "reconnect"], timeout=15)
        if code:
            raise RuntimeError((text or "The selected device could not be reconnected.")[:300])
        return AdbServerAction(
            "reconnect", "requested",
            "Reconnect requested only for the selected device; rescan to verify its state.",
        )
