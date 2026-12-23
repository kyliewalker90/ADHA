"""Persisted, process-scoped Android developer environments."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shlex
import secrets
import stat
import subprocess
import tempfile

_PROFILE_ID = re.compile(r"[a-f0-9]{32}", re.ASCII)
_MAX_PROFILES = 50
_MAX_FILE = 256 * 1024
_MAX_ARGUMENTS = 64
_MAX_ARGUMENT_LENGTH = 4096


@dataclass(frozen=True)
class DeveloperProfile:
    profile_id: str
    name: str
    project_dir: str
    sdk_dir: str | None
    jdk_dir: str | None
    platform_tools_dir: str | None


@dataclass(frozen=True)
class SessionPlan:
    profile: DeveloperProfile
    argv: tuple[str, ...]
    command_path: str
    working_directory: str
    environment_changes: tuple[tuple[str, str, str], ...]
    conflicts: tuple[str, ...]
    environment: dict[str, str]


def _absolute_directory(value: str | Path | None, label: str, *, required=False) -> str | None:
    if value is None or value == "":
        if required:
            raise ValueError(f"Choose a local {label} directory.")
        return None
    path = Path(value)
    if not path.is_absolute():
        raise ValueError(f"The {label} directory must be an absolute local path.")
    if not path.is_dir():
        raise ValueError(f"The {label} directory is unavailable.")
    if str(value).startswith(("\\\\", "//")):
        raise ValueError(f"Network {label} directories are not supported.")
    return str(path.resolve())


def _find_executable(command: str, search_path: str, *, windows: bool) -> str | None:
    candidate = Path(command)
    if candidate.is_absolute():
        return str(candidate) if candidate.is_file() else None
    for folder in search_path.split(";" if windows else ":"):
        if not folder:
            continue
        directory = Path(folder)
        candidates = [directory / command]
        if windows and not Path(command).suffix:
            candidates.extend(directory / (command + extension) for extension in (".exe", ".com"))
        for item in candidates:
            try:
                if item.is_file() and (windows or os.access(item, os.X_OK)):
                    return str(item)
            except OSError:
                continue
    return None


class DeveloperProfiles:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def list(self) -> tuple[DeveloperProfile, ...]:
        try:
            info = self.path.lstat()
        except FileNotFoundError:
            return ()
        except OSError as exc:
            raise ValueError("Saved developer profiles are unavailable.") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_FILE:
            raise ValueError("Saved developer profiles must be a bounded regular file.")
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or set(data) != {"schema", "profiles"} or data["schema"] != 1:
                raise ValueError
            if not isinstance(data["profiles"], list) or len(data["profiles"]) > _MAX_PROFILES:
                raise ValueError
            profiles = []
            for row in data["profiles"]:
                if not isinstance(row, dict) or set(row) != {
                    "profile_id", "name", "project_dir", "sdk_dir", "jdk_dir", "platform_tools_dir"
                }:
                    raise ValueError
                profile = DeveloperProfile(**row)
                if (
                    not isinstance(profile.name, str) or not 1 <= len(profile.name) <= 80
                    or not _PROFILE_ID.fullmatch(profile.profile_id)
                    or not isinstance(profile.project_dir, str)
                    or any(value is not None and not isinstance(value, str)
                           for value in (profile.sdk_dir, profile.jdk_dir, profile.platform_tools_dir))
                ):
                    raise ValueError
                profiles.append(profile)
            profiles = tuple(profiles)
            return profiles
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise ValueError("Saved developer profiles are invalid.") from exc

    def save(
        self, name: str, project_dir: str | Path, *,
        sdk_dir: str | Path | None = None,
        jdk_dir: str | Path | None = None,
        platform_tools_dir: str | Path | None = None,
        profile_id: str | None = None,
    ) -> DeveloperProfile:
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
            raise ValueError("Profile name must contain 1 to 80 characters.")
        profile = DeveloperProfile(
            profile_id or secrets.token_hex(16),
            name.strip(),
            _absolute_directory(project_dir, "project", required=True),
            _absolute_directory(sdk_dir, "Android SDK"),
            _absolute_directory(jdk_dir, "JDK"),
            _absolute_directory(platform_tools_dir, "Platform-tools"),
        )
        if not _PROFILE_ID.fullmatch(profile.profile_id):
            raise ValueError("Developer profile identifier is invalid.")
        profiles = list(self.list())
        if not any(item.profile_id == profile.profile_id for item in profiles) and len(profiles) >= _MAX_PROFILES:
            raise ValueError("The local developer profile limit has been reached.")
        profiles = [item for item in profiles if item.profile_id != profile.profile_id]
        profiles.append(profile)
        self._write(profiles)
        return profile

    def delete(self, profile_id: str):
        if not isinstance(profile_id, str) or not _PROFILE_ID.fullmatch(profile_id):
            raise ValueError("Developer profile identifier is invalid.")
        profiles = [item for item in self.list() if item.profile_id != profile_id]
        self._write(profiles)

    def _write(self, profiles):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".developer-profiles-", dir=self.path.parent)
        temp = Path(name)
        try:
            if os.name != "nt":
                os.chmod(temp, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump({"schema": 1, "profiles": [profile.__dict__ for profile in profiles]},
                          stream, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            if self.path.is_symlink():
                raise ValueError("Developer profile storage must not be a symbolic link.")
            os.replace(temp, self.path)
        finally:
            temp.unlink(missing_ok=True)


def plan_session(profile: DeveloperProfile, argv, *, base_env=None, windows=None) -> SessionPlan:
    if not isinstance(profile, DeveloperProfile):
        raise ValueError("Select a saved developer profile.")
    project_dir = _absolute_directory(profile.project_dir, "project", required=True)
    sdk_dir = _absolute_directory(profile.sdk_dir, "Android SDK")
    jdk_dir = _absolute_directory(profile.jdk_dir, "JDK")
    platform_tools_dir = _absolute_directory(profile.platform_tools_dir, "Platform-tools")
    profile = DeveloperProfile(
        profile.profile_id, profile.name, project_dir, sdk_dir, jdk_dir, platform_tools_dir
    )
    if not isinstance(argv, (list, tuple)) or not argv or len(argv) > _MAX_ARGUMENTS:
        raise ValueError("Enter one explicit command with at most 64 arguments.")
    if any(not isinstance(arg, str) or not arg or "\0" in arg or len(arg) > _MAX_ARGUMENT_LENGTH for arg in argv):
        raise ValueError("Command arguments must be non-empty text without NUL characters.")
    windows = os.name == "nt" if windows is None else windows
    environment = dict(os.environ if base_env is None else base_env)
    separator = ";" if windows else ":"
    original_path = environment.get("PATH", "")
    prefixes = []
    if profile.platform_tools_dir:
        prefixes.append(profile.platform_tools_dir)
    if profile.jdk_dir:
        prefixes.append(str(Path(profile.jdk_dir) / "bin"))
    environment["PATH"] = separator.join(prefixes + ([original_path] if original_path else []))
    changes = [("PATH", original_path, environment["PATH"])]
    conflicts = []
    for key, profile_value in (
        ("ANDROID_HOME", profile.sdk_dir),
        ("ANDROID_SDK_ROOT", profile.sdk_dir),
        ("JAVA_HOME", profile.jdk_dir),
    ):
        if profile_value:
            previous = environment.get(key, "")
            if previous and os.path.normcase(os.path.abspath(previous)) != os.path.normcase(profile_value):
                conflicts.append(f"{key} previously points to a different directory.")
            environment[key] = profile_value
            changes.append((key, previous, profile_value))
    for tool, selected_directory in (
        ("adb", profile.platform_tools_dir),
        ("fastboot", profile.platform_tools_dir),
        ("java", str(Path(profile.jdk_dir) / "bin") if profile.jdk_dir else None),
    ):
        existing = _find_executable(tool, original_path, windows=windows)
        if existing and selected_directory:
            selected = Path(selected_directory) / (tool + (".exe" if windows else ""))
            if selected.is_file() and os.path.normcase(os.path.realpath(existing)) != os.path.normcase(
                os.path.realpath(selected)
            ):
                conflicts.append(f"PATH resolves {tool} to a different executable.")

    executable = argv[0]
    if any(char in executable for char in "\r\n"):
        raise ValueError("The command executable is invalid.")
    if os.path.isabs(executable):
        resolved = Path(executable)
        if not resolved.is_file():
            raise ValueError("The selected command executable is unavailable.")
        command_path = str(resolved)
    else:
        command_path = _find_executable(executable, environment["PATH"], windows=windows)
        if command_path is None:
            raise ValueError("The command was not found in the selected process environment.")
    return SessionPlan(
        profile, tuple(argv), command_path, profile.project_dir,
        tuple(changes), tuple(conflicts), environment,
    )


def parse_command_line(value: str, *, windows=None) -> tuple[str, ...]:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("Enter a command to review before launching.")
    windows = os.name == "nt" if windows is None else windows
    if not windows:
        try:
            return tuple(shlex.split(value, posix=True))
        except ValueError as exc:
            raise ValueError("Command quoting is incomplete.") from exc
    import ctypes
    from ctypes import wintypes

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    shell32.CommandLineToArgvW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
    shell32.CommandLineToArgvW.restype = ctypes.POINTER(wintypes.LPWSTR)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    count = ctypes.c_int()
    parsed = shell32.CommandLineToArgvW(value, ctypes.byref(count))
    if not parsed:
        raise ValueError("Command quoting is incomplete.")
    try:
        return tuple(parsed[index] for index in range(count.value))
    finally:
        kernel32.LocalFree(parsed)


def launch_session(plan: SessionPlan, *, confirm_conflicts=False, popen=subprocess.Popen):
    if not isinstance(plan, SessionPlan):
        raise ValueError("Review a developer session plan before launch.")
    if plan.conflicts and not confirm_conflicts:
        raise ValueError("Review and explicitly acknowledge environment conflicts before launch.")
    # argv is passed directly; no shell, profile command, Gradle script, or imported code is run.
    return popen(
        [plan.command_path, *plan.argv[1:]],
        cwd=plan.working_directory,
        env=dict(plan.environment),
        shell=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
