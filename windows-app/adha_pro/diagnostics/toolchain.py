"""Static Android developer tool inventory. Never invokes a discovered binary."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import islice
import os
from pathlib import Path
import re
import stat
import sys


@dataclass(frozen=True)
class ToolCandidate:
    path: Path
    source: str
    resolved_path: Path
    package_revision: str | None = None


@dataclass(frozen=True)
class Tool:
    name: str
    effective: ToolCandidate | None
    path_candidates: tuple[ToolCandidate, ...]
    shadows: tuple[ToolCandidate, ...]
    configured: tuple[ToolCandidate, ...]

    @property
    def path_first(self) -> ToolCandidate | None:
        return self.path_candidates[0] if self.path_candidates else None


@dataclass(frozen=True)
class SDKPackage:
    name: str
    revision: str | None


@dataclass(frozen=True)
class SDK:
    root: Path | None
    source: str | None
    packages: tuple[SDKPackage, ...]
    required_platform: str | None = None

    @property
    def platform_ready(self) -> bool | None:
        if self.required_platform is None:
            return None
        return any(p.name == "platforms;" + self.required_platform for p in self.packages)


@dataclass(frozen=True)
class Java:
    home: Path | None
    source: str | None
    path_first: ToolCandidate | None
    version: str | None
    major: int | None
    has_compiler: bool
    required_major: int | None = None

    @property
    def status(self) -> str:
        if self.home is None:
            return "not found"
        if not self.has_compiler:
            return "Java compiler not found in the selected layout"
        if self.required_major is None:
            return "JDK layout found; no minimum requested"
        if self.major is None:
            return "JDK layout found; version unverified"
        if self.major < self.required_major:
            return f"JDK {self.required_major}+ is required"
        return "static version evidence meets the requested minimum"


@dataclass(frozen=True)
class ToolchainInventory:
    tools: tuple[Tool, ...]
    sdk: SDK
    java: Java
    issues: tuple[str, ...]


_REVISION = re.compile(r"\d{1,8}(?:\.\d{1,8}){0,3}(?:(?:[ -])(?:rc|beta|alpha|preview)[. ]?\d{0,6})?", re.I | re.ASCII)
_JAVA_VERSION = re.compile(r"\d{1,8}(?:\.\d{1,8}){0,3}(?:[+_.-][\w.+-]{1,32})?", re.ASCII)
_LIMIT = 64 * 1024


def _directory(value: str | os.PathLike[str] | None) -> Path | None:
    if not value:
        return None
    raw = os.fspath(value).strip()
    if raw.startswith('"') and raw.endswith('"'):
        raw = raw[1:-1]
    # Do not probe UNC, Win32 device namespaces, shell expansions, or relative
    # paths (including empty PATH entries). A mapped local path may still refer
    # to mounted storage; this module itself has no networking code.
    if not raw or "\0" in raw or raw.startswith(("\\\\", "//")):
        return None
    path = Path(raw)
    return path if path.is_absolute() else None


def _resolve(path: Path) -> Path:
    try:
        return path.resolve(strict=False)
    except (OSError, RuntimeError):
        return path


def _regular(path: Path) -> bool:
    try:
        return path.is_file()
    except (OSError, ValueError):
        return False


def _folder(path: Path) -> bool:
    try:
        return path.is_dir()
    except (OSError, ValueError):
        return False


def _properties(path: Path, key: str, allowed: re.Pattern[str]) -> str | None:
    """Read only bounded, regular metadata (never symlinked metadata files)."""
    try:
        if path.is_symlink() or not _regular(path) or path.stat().st_size > _LIMIT:
            return None
        flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0) |
                 getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(os.open(path, flags), "rb") as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > _LIMIT:
                return None
            data = source.read(_LIMIT + 1)
    except (OSError, ValueError):
        return None
    if len(data) > _LIMIT:
        return None
    values = []
    for line in data.decode("utf-8", errors="replace").splitlines():
        left, sep, value = line.partition("=")
        if sep and left.strip() == key:
            values.append(value.strip().strip('"'))
    return values[0] if len(values) == 1 and allowed.fullmatch(values[0]) else None


def _revision(package: Path) -> str | None:
    return _properties(package / "source.properties", "Pkg.Revision", _REVISION)


def _signature(path: Path, windows: bool) -> str:
    value = os.fspath(path)
    return value.casefold() if windows else value


def _candidate(path: Path, source: str, windows: bool, *, metadata: bool = True) -> ToolCandidate | None:
    if not _regular(path) or (not windows and not os.access(path, os.X_OK)):
        return None
    resolved = _resolve(path)
    if _directory(resolved) is None:
        return None
    revision = _revision(resolved.parent) if metadata else None
    return ToolCandidate(path, source, resolved, revision)


def _find_path(name: str, directories: tuple[Path, ...], windows: bool,
               env: Mapping[str, str], *, metadata: bool = True) -> tuple[ToolCandidate, ...]:
    if windows:
        # Mirror the common Python/Windows PATH extension ordering. The
        # inventory intentionally omits implicit current-directory lookup.
        raw = env.get("PATHEXT") or ".COM;.EXE;.BAT;.CMD;.VBS;.JS;.WS;.MSC"
        exts = tuple(dict.fromkeys(ext.lower() for ext in raw.split(";")
                                   if re.fullmatch(r"\.[A-Za-z0-9]{1,12}", ext)))
    else:
        exts = ("",)
    paths = []
    seen = set()
    for directory in directories:
        for ext in exts:
            item = _candidate(directory / (name + ext), "PATH", windows, metadata=metadata)
            if item is not None:
                key = _signature(item.resolved_path, windows)
                if key not in seen:
                    paths.append(item)
                    seen.add(key)
    return tuple(paths)


def _tool(name: str, directories: tuple[Path, ...], windows: bool,
          env: Mapping[str, str], managed, bundled) -> Tool:
    configured = []
    if windows:
        for source, location in (("ADHA-managed", managed), ("ADHA-bundled", bundled)):
            root = _directory(location)
            if root is not None:
                item = _candidate(root / (name + ".exe"), source, windows)
                if item is not None:
                    configured.append(item)
    paths = _find_path(name, directories, windows, env)
    all_options = (*configured, *paths)
    use = all_options[0] if all_options else None
    distinct: dict[str, ToolCandidate] = {}
    for item in all_options:
        distinct.setdefault(_signature(item.resolved_path, windows), item)
    return Tool(name, use, paths, tuple(distinct.values())[1:], tuple(configured))


def _children(parent: Path) -> tuple[Path, ...]:
    try:
        return tuple(sorted(islice(parent.iterdir(), 512), key=lambda path: path.name))
    except OSError:
        return ()


def _sdk_packages(root: Path, windows: bool) -> tuple[SDKPackage, ...]:
    ext = ".exe" if windows else ""
    script = ".bat" if windows else ""
    packages = []
    def direct(name, marker):
        package = root / name
        if _regular(package / marker):
            packages.append(SDKPackage(name, _revision(package)))

    if _regular(root / "platform-tools" / ("fastboot" + ext)):
        direct("platform-tools", "adb" + ext)
    direct("emulator", "emulator" + ext)
    direct("tools", "bin/sdkmanager" + script)
    groups = (
        ("platforms", r"android-\d{1,4}(?:-ext\d{1,4})?", "android.jar"),
        ("build-tools", _REVISION.pattern, "aapt2" + ext),
        ("cmdline-tools", "(?:latest|" + _REVISION.pattern + ")", "bin/sdkmanager" + script),
        ("ndk", _REVISION.pattern, "ndk-build.cmd" if windows else "ndk-build"),
    )
    for category, pattern, marker in groups:
        for package in _children(root / category):
            if re.fullmatch(pattern, package.name, re.ASCII | re.I) and _regular(package / marker):
                packages.append(SDKPackage(f"{category};{package.name}", _revision(package)))
    return tuple(packages)


def _sdk(env: Mapping[str, str], home: Path, windows: bool,
         required_platform: str | None, issues: list[str]) -> SDK:
    explicit = tuple((name, _directory(env.get(name))) for name in ("ANDROID_HOME", "ANDROID_SDK_ROOT")
                     if env.get(name))
    if len(explicit) == 2 and all(root is not None for _, root in explicit):
        first, second = explicit[0][1], explicit[1][1]
        if _signature(_resolve(first), windows) != _signature(_resolve(second), windows):
            issues.append("ANDROID_HOME and ANDROID_SDK_ROOT point to different SDKs. Use one consistent SDK root.")
    if windows:
        local = _directory(env.get("LOCALAPPDATA")) or home / "AppData" / "Local"
        defaults = (("default Windows SDK location", local / "Android" / "Sdk"),)
    elif sys.platform == "darwin":
        defaults = (("default macOS SDK location", home / "Library" / "Android" / "sdk"),)
    else:
        defaults = (("default Linux SDK location", home / "Android" / "Sdk"),)
    for source, root in (*explicit, *defaults):
        packages = _sdk_packages(root, windows) if root is not None and _folder(root) else ()
        if packages:
            if required_platform and not any(p.name == f"platforms;{required_platform}" for p in packages):
                issues.append(f"The requested Android platform {required_platform} is not installed in the selected SDK.")
            return SDK(root, source, packages, required_platform)
        if source in {"ANDROID_HOME", "ANDROID_SDK_ROOT"}:
            issues.append(f"{source} does not point to a recognizable local SDK layout.")
    issues.append("No Android SDK layout was found. Set ANDROID_HOME to an SDK root if you use SDK packages.")
    return SDK(None, None, (), required_platform)


def _java(env: Mapping[str, str], paths: tuple[Path, ...], windows: bool, required_java: int | None,
          issues: list[str]) -> Java:
    hits = _find_path("java", paths, windows, env, metadata=False)
    first = hits[0] if hits else None
    explicit = _directory(env.get("JAVA_HOME"))
    ext = ".exe" if windows else ""
    java = _candidate(explicit / "bin" / ("java" + ext), "JAVA_HOME", windows, metadata=False) if explicit else None
    if env.get("JAVA_HOME") and java is None:
        issues.append("JAVA_HOME does not point to a local Java installation with bin/java.")
    if java and first and _signature(java.resolved_path, windows) != _signature(first.resolved_path, windows):
        issues.append("JAVA_HOME and PATH choose different Java executables. Align them for predictable builds.")
    if java:
        root, source = explicit, "JAVA_HOME"
    elif first:
        root, source = first.resolved_path.parent.parent, "PATH"
    else:
        if required_java is not None:
            issues.append(f"A JDK {required_java} or later is requested, but Java was not found.")
        return Java(None, None, None, None, None, False, required_java)
    version = _properties(root / "release", "JAVA_VERSION", _JAVA_VERSION)
    digits = re.match(r"(?:1\.)?(\d+)", version) if version else None
    major = int(digits[1]) if digits else None
    compiler = _candidate(root / "bin" / ("javac" + ext), source, windows, metadata=False) is not None
    result = Java(root, source, first, version, major, compiler, required_java)
    if not compiler:
        issues.append("The selected Java layout has no bin/javac. Point JAVA_HOME to a complete JDK for builds.")
    elif required_java is not None and major is None:
        issues.append("The selected JDK version could not be verified from its release metadata.")
    elif required_java is not None and major < required_java:
        issues.append(f"The selected JDK is older than the requested Java {required_java} minimum.")
    return result


def inspect_toolchain(platform_tools=None, *, bundled_platform_tools=None, env=None, home=None,
                      windows=None, required_java=None, required_sdk_platform=None) -> ToolchainInventory:
    """Inventory static toolchain evidence; no install, shell, process or network operations.

    The configured/packaged directories mirror ADHA discovery on Windows. PATH
    observations describe explicit absolute entries, not shell aliases or
    implicit current-directory lookup. SDK/JDK status checks layout and metadata
    only, not executability or a particular project's complete build requirements.
    """
    if required_java is not None and (type(required_java) is not int or not 1 <= required_java <= 999):
        raise ValueError("The required Java major version must be a positive integer.")
    if required_sdk_platform is not None:
        wanted = str(required_sdk_platform)
        required_sdk_platform = wanted if wanted.startswith("android-") else "android-" + wanted
        if not re.fullmatch(r"android-\d{1,4}(?:-ext\d{1,4})?", required_sdk_platform, re.ASCII):
            raise ValueError("The required Android platform must be an API level or android-API.")
    env = dict(os.environ if env is None else env)
    home = Path.home() if home is None else Path(home).absolute()
    windows = os.name == "nt" if windows is None else windows
    if windows:
        env = {key.upper(): value for key, value in env.items()}
    raw_entries = env.get("PATH", "" if windows else os.defpath).split(";" if windows else ":")
    directories = tuple(dict.fromkeys(path for value in raw_entries if (path := _directory(value)) is not None))
    issues = []
    if any(_directory(value) is None for value in raw_entries if value):
        issues.append("Relative or network PATH entries were not inspected; use absolute local entries for predictable tool discovery.")
    tools = tuple(_tool(name, directories, windows, env, platform_tools, bundled_platform_tools)
                  for name in ("adb", "fastboot"))
    for tool in tools:
        if tool.effective is None:
            issues.append(f"No {tool.name} was found in the inspected locations.")
        elif tool.shadows:
            issues.append(f"Multiple {tool.name} executables were found. Review the selection and PATH order before changing anything.")
        if (tool.effective and tool.path_first
                and _signature(tool.effective.resolved_path, windows) != _signature(tool.path_first.resolved_path, windows)):
            issues.append(f"ADHA and PATH select different {tool.name} executables.")
    adb, fastboot = (tool.effective for tool in tools)
    if adb and fastboot:
        if _signature(adb.resolved_path.parent, windows) != _signature(fastboot.resolved_path.parent, windows):
            issues.append("ADB and Fastboot resolve to different directories. Use a matching platform-tools pair if you see inconsistent behavior.")
        if adb.package_revision and fastboot.package_revision and adb.package_revision != fastboot.package_revision:
            issues.append("ADB and Fastboot have different package revisions according to source.properties.")
    sdk = _sdk(env, home, windows, required_sdk_platform, issues)
    java = _java(env, directories, windows, required_java, issues)
    return ToolchainInventory(tools, sdk, java, tuple(issues))


def format_inventory(inventory: ToolchainInventory, *, include_paths=True) -> str:
    def display_path(path):
        return str(path).replace("\r", "\\r").replace("\n", "\\n")

    def describe(candidate):
        if candidate is None:
            return "not found"
        path = display_path(candidate.path) + " · " if include_paths else ""
        revision = candidate.package_revision or "package revision unknown"
        return f"{path}{candidate.source} · {revision}"

    lines = ["Platform tools (static discovery)"]
    for tool in inventory.tools:
        lines.append(f"{tool.name}: {describe(tool.effective)}")
        lines.append(f"  PATH first: {describe(tool.path_first)}")
        for other in tool.shadows:
            lines.append(f"  Alternate: {describe(other)}")
    sdk = inventory.sdk
    lines.extend(("", "Android SDK"))
    if sdk.root is None:
        lines.append("No recognizable local SDK layout found.")
    else:
        path = display_path(sdk.root) + " · " if include_paths else ""
        lines.append(f"{path}{sdk.source}")
        lines.extend(f"  {p.name}: {p.revision or 'revision unknown'}" for p in sdk.packages)
    if sdk.required_platform:
        state = "present" if sdk.platform_ready else "not found"
        lines.append(f"Requested Android SDK platform {sdk.required_platform}: {state}.")
    java = inventory.java
    lines.extend(("", "Java / JDK", java.status))
    if java.home:
        path = display_path(java.home) + " · " if include_paths else ""
        lines.append(f"{path}{java.source} · {java.version or 'static version unknown'}")
    if include_paths and java.path_first:
        lines.append("  PATH first: " + display_path(java.path_first.path))
    if inventory.issues:
        lines.extend(("", "What to check", *("• " + note for note in inventory.issues)))
    lines.extend(("", "Versions come from local metadata, not executed tools. PATH results exclude shell aliases and implicit current-directory lookup."))
    return "\n".join(lines)
