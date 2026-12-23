"""Selected-device APK inventory and integrity-checked backup/restore."""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
import shutil
import subprocess
from pathlib import Path

from adha_pro.core.storage import digest
from adha_pro.diagnostics.probes import run_cmd
from adha_pro.diagnostics.tool_selection import resolve_tool

_PACKAGE = re.compile(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+", re.ASCII)
_ADB_SERIAL = re.compile(r"[A-Za-z0-9._:-]{1,256}", re.ASCII)
_LIST_LINE = re.compile(
    r"^package:(?:(?P<path>[^=\r\n]+)=)?(?P<package>[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+)"
    r"(?:\s+versionCode:(?P<version_code>\d+))?",
    re.ASCII,
)


@dataclass(frozen=True)
class Application:
    package: str
    version_code: int | None
    version_name: str | None
    classification: str
    apk_paths: tuple[str, ...] = ()


def require_application_selection(application, selected_serial, current_serial):
    if not isinstance(application, Application):
        raise ValueError("Select an application from the inventory first.")
    if not isinstance(selected_serial, str) or selected_serial != current_serial:
        raise ValueError("The selected application belongs to another device. Select it again.")
    return application


def _validate_serial(serial: str) -> None:
    if not isinstance(serial, str) or not _ADB_SERIAL.fullmatch(serial):
        raise ValueError("Select one connected ADB device and scan again.")


def parse_application_inventory(all_packages: str, user_packages: str) -> tuple[Application, ...]:
    """Parse package-manager output without retaining device identifiers."""
    user = {
        line.removeprefix("package:").strip()
        for line in user_packages.splitlines()
        if _PACKAGE.fullmatch(line.removeprefix("package:").strip())
    }
    found = {}
    for line in all_packages.splitlines():
        match = _LIST_LINE.fullmatch(line.strip())
        if not match:
            continue
        package = match.group("package")
        raw_code = match.group("version_code")
        found[package] = Application(
            package,
            int(raw_code) if raw_code else None,
            None,
            "user" if package in user else "system",
        )
    return tuple(found[name] for name in sorted(found))


def _adb(serial, *args, runner=run_cmd, resolver=resolve_tool):
    _validate_serial(serial)
    binary, note = resolver("adb")
    if binary is None:
        raise RuntimeError(note)
    code, text = runner([str(binary), "-s", serial, *args], timeout=30)
    if code:
        raise RuntimeError((text or "ADB command failed.")[:500])
    return text


def list_applications(serial, *, runner=run_cmd, resolver=resolve_tool):
    """List app packages with static version codes and user/system classification."""
    all_text = _adb(
        serial, "shell", "pm", "list", "packages", "-f", "--show-versioncode",
        runner=runner, resolver=resolver,
    )
    user_text = _adb(
        serial, "shell", "pm", "list", "packages", "-3",
        runner=runner, resolver=resolver,
    )
    return parse_application_inventory(all_text, user_text)


def application_details(serial, package, *, runner=run_cmd, resolver=resolve_tool):
    if not isinstance(package, str) or not _PACKAGE.fullmatch(package):
        raise ValueError("Select a valid application from the inventory.")
    text = _adb(serial, "shell", "dumpsys", "package", package, runner=runner, resolver=resolver)
    version = re.search(r"^\s*versionName=(\S*)\s*$", text, re.MULTILINE)
    paths = _adb(serial, "shell", "pm", "path", package, runner=runner, resolver=resolver)
    apk_paths = tuple(
        line.removeprefix("package:").strip()
        for line in paths.splitlines()
        if line.startswith("package:") and line.removeprefix("package:").strip().startswith("/")
    )
    return version.group(1) if version and version.group(1) else None, apk_paths


def adb(serial, *args, resolver=resolve_tool):
    _validate_serial(serial)
    binary, note = resolver("adb")
    if binary is None:
        raise RuntimeError(note)
    result = subprocess.run(
        [str(binary), "-s", serial, *args], capture_output=True, text=True, timeout=180
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "ADB failed")
    return result.stdout


def packages(serial, *, resolver=resolve_tool):
    return sorted(
        app.package
        for app in parse_application_inventory(
            adb(serial, "shell", "pm", "list", "packages", "-f", resolver=resolver),
            adb(serial, "shell", "pm", "list", "packages", "-3", resolver=resolver),
        )
        if app.classification == "user"
    )


def backup_apk(serial, package, destination, *, resolver=resolve_tool):
    _validate_serial(serial)
    if not isinstance(package, str) or not _PACKAGE.fullmatch(package):
        raise ValueError("Invalid package name")
    paths = [
        line.removeprefix("package:").strip()
        for line in adb(serial, "shell", "pm", "path", package, resolver=resolver).splitlines()
        if line.startswith("package:")
    ]
    if not paths:
        raise ValueError("No APK paths reported")
    root = Path(destination) / package
    root.mkdir(exist_ok=False)
    try:
        entries = []
        for i, path in enumerate(paths):
            if not path.startswith("/") or not path.endswith(".apk"):
                raise ValueError("Invalid APK path")
            dest = root / f"{i:03d}-{Path(path).name}"
            adb(serial, "pull", path, str(dest), resolver=resolver)
            entries.append({"name": dest.name, "sha256": digest(dest)})
        (root / "manifest.json").write_text(
            json.dumps({"package": package, "files": entries}, indent=2), encoding="utf-8"
        )
        return len(paths)
    except Exception:
        shutil.rmtree(root)
        raise


def restore_apk(serial, folder, *, resolver=resolve_tool):
    _validate_serial(serial)
    paths = sorted(Path(folder).glob("*.apk"))
    if not paths:
        raise ValueError("No APK files found")
    manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
    expected = {entry["name"]: entry["sha256"] for entry in manifest["files"]}
    if set(expected) != {p.name for p in paths} or any(digest(p) != expected[p.name] for p in paths):
        raise ValueError("APK backup integrity check failed")
    return adb(
        serial, "install-multiple" if len(paths) > 1 else "install",
        *[str(p) for p in paths], resolver=resolver
    )
