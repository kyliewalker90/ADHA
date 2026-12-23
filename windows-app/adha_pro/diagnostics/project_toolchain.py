"""Static Android project requirement inspection; Gradle code is never executed."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import stat

from adha_pro.diagnostics.toolchain import ToolchainInventory


MAX_PROJECT_FILE_BYTES = 256 * 1024
COMPATIBILITY_MATRIX_VERSION = "2026.1"

# This intentionally covers only entries we can cite as a stable minimum.
_AGP_MATRIX = {
    (7, 0): ("7.0.0", 11),
    (7, 1): ("7.2.0", 11),
    (7, 2): ("7.3.1", 11),
    (7, 3): ("7.4.0", 11),
    (7, 4): ("7.5.0", 11),
    (8, 0): ("8.0.0", 17),
    (8, 1): ("8.0.2", 17),
    (8, 2): ("8.2.1", 17),
    (8, 3): ("8.4.0", 17),
    (8, 4): ("8.6.0", 17),
    (8, 5): ("8.7.0", 17),
    (8, 6): ("8.7.0", 17),
    (8, 7): ("8.9.0", 17),
}
_VERSION = re.compile(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){0,3}", re.ASCII)
_COMPILE_ASSIGN = re.compile(
    r"\bcompileSdk(?:Version)?\s*(?:=\s*)?(?:\(\s*)?([A-Za-z0-9_.${}]+)",
    re.ASCII,
)
_BUILD_TOOLS = re.compile(r"\bbuildToolsVersion\s*(?:=\s*)?[\"']([^\"']+)[\"']", re.ASCII)
_GRADLE_URL = re.compile(
    r"^\s*distributionUrl\s*=\s*.*?/gradle-([0-9]+(?:\.[0-9]+){1,3})(?:-[A-Za-z0-9.-]+)?\.zip\s*$",
    re.MULTILINE | re.ASCII,
)
_AGP_DECLARATION = re.compile(
    r"(?:id\s*\(?\s*[\"']com\.android\.(?:application|library|test|dynamic-feature)[\"']"
    r"\s*\)?\s*version\s*[\"'])([0-9]+(?:\.[0-9]+){1,3})",
    re.ASCII,
)
_AGP_CLASSPATH = re.compile(
    r"com\.android\.tools\.build:gradle:([0-9]+(?:\.[0-9]+){1,3})", re.ASCII
)


@dataclass(frozen=True)
class ProjectRequirements:
    compile_sdk: int | None
    build_tools: str | None
    gradle: str | None
    agp: str | None
    dynamic: tuple[str, ...] = ()
    source: str = "project metadata"


@dataclass(frozen=True)
class ProjectCompatibility:
    matrix_version: str
    requirements: ProjectRequirements
    checks: tuple[tuple[str, str, str], ...]

    @property
    def compatible(self) -> bool | None:
        states = {state for _, state, _ in self.checks}
        if "incompatible" in states:
            return False
        if "unknown" in states:
            return None
        return True


def _read_bounded(path: Path) -> str:
    try:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            return ""
        if info.st_size > MAX_PROJECT_FILE_BYTES:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _numeric_version(value: str | None) -> tuple[int, ...] | None:
    if not value or not _VERSION.fullmatch(value):
        return None
    try:
        parts = tuple(int(part) for part in value.split("."))
        return parts + (0,) * (4 - len(parts))
    except ValueError:
        return None


def _project_files(root: Path) -> dict[str, str]:
    candidates = (
        "build.gradle",
        "build.gradle.kts",
        "settings.gradle",
        "settings.gradle.kts",
        "gradle/libs.versions.toml",
        "gradle/wrapper/gradle-wrapper.properties",
    )
    return {
        name: _read_bounded(root / name)
        for name in candidates
    }


def inspect_project(
    project_dir: str | Path,
    *,
    compile_sdk: int | None = None,
    build_tools: str | None = None,
    gradle: str | None = None,
    agp: str | None = None,
) -> ProjectRequirements:
    """Read a small supported subset of project metadata without evaluating scripts."""
    user_supplied = any(value is not None for value in (compile_sdk, build_tools, gradle, agp))
    root = Path(project_dir)
    if not root.is_absolute() or str(project_dir).startswith(("\\\\", "//")):
        raise ValueError("Choose an absolute local project directory.")
    if not root.is_dir():
        raise ValueError("Project directory is unavailable.")
    files = _project_files(root)
    gradle_text = "\n".join(
        files[name] for name in ("build.gradle", "build.gradle.kts")
    )
    settings_text = "\n".join(
        files[name] for name in ("settings.gradle", "settings.gradle.kts")
    )
    dynamic: list[str] = []

    if compile_sdk is None:
        matches = list(_COMPILE_ASSIGN.finditer(gradle_text))
        values = [match.group(1).strip() for match in matches]
        literals = [value for value in values if value.isdecimal()]
        if len(values) == 1 and len(literals) == 1 and 1 <= int(literals[0]) <= 9999:
            compile_sdk = int(literals[0])
        elif values:
            dynamic.append("compile SDK")
    elif type(compile_sdk) is not int or not 1 <= compile_sdk <= 9999:
        raise ValueError("A supplied compile SDK must be a positive API level.")

    if build_tools is None:
        matches = _BUILD_TOOLS.findall(gradle_text)
        if len(matches) == 1 and _numeric_version(matches[0]):
            build_tools = matches[0]
        elif matches:
            dynamic.append("Build-tools")
    elif _numeric_version(build_tools) is None:
        raise ValueError("A supplied Build-tools version must be numeric.")

    if gradle is None:
        match = _GRADLE_URL.search(files["gradle/wrapper/gradle-wrapper.properties"])
        if match:
            gradle = match.group(1)
        elif (root / "gradle/wrapper/gradle-wrapper.properties").exists():
            dynamic.append("Gradle wrapper")

    if agp is None:
        declarations = _AGP_DECLARATION.findall(settings_text + "\n" + gradle_text)
        declarations += _AGP_CLASSPATH.findall(gradle_text)
        distinct = tuple(dict.fromkeys(declarations))
        if len(distinct) == 1:
            agp = distinct[0]
        elif len(distinct) > 1:
            dynamic.append("Android Gradle Plugin")
        elif "alias(libs.plugins.android" in (settings_text + gradle_text):
            dynamic.append("Android Gradle Plugin version catalog alias")
    for label, value in (("Gradle wrapper", gradle), ("Android Gradle Plugin", agp)):
        if value is not None and _numeric_version(value) is None:
            raise ValueError(f"A supplied {label} version must be numeric.")
    return ProjectRequirements(
        compile_sdk, build_tools, gradle, agp, tuple(dict.fromkeys(dynamic)),
        "project metadata with user-supplied requirements" if user_supplied else "project metadata",
    )


def assess_project(
    requirements: ProjectRequirements, inventory: ToolchainInventory
) -> ProjectCompatibility:
    """Compare only static requirements with local SDK/JDK metadata."""
    checks: list[tuple[str, str, str]] = []
    sdk_packages = {package.name for package in inventory.sdk.packages}
    if requirements.compile_sdk is None:
        checks.append(("Android platform", "unknown", "Compile SDK requirement is unknown."))
    elif f"platforms;android-{requirements.compile_sdk}" in sdk_packages:
        checks.append(("Android platform", "compatible", f"API {requirements.compile_sdk} is installed."))
    else:
        checks.append(("Android platform", "incompatible", f"API {requirements.compile_sdk} is not installed."))

    if requirements.build_tools is None:
        checks.append(("Build-tools", "unknown", "Build-tools requirement is unknown."))
    elif f"build-tools;{requirements.build_tools}" in sdk_packages:
        checks.append(("Build-tools", "compatible", f"{requirements.build_tools} is installed."))
    else:
        checks.append(("Build-tools", "incompatible", f"{requirements.build_tools} is not installed."))

    agp_version = _numeric_version(requirements.agp)
    gradle_version = _numeric_version(requirements.gradle)
    if agp_version is None:
        checks.append(("Gradle / Android Gradle Plugin", "unknown", "Plugin compatibility cannot be evaluated without a static AGP version."))
    else:
        matrix = _AGP_MATRIX.get(agp_version[:2])
        if matrix is None:
            checks.append(("Gradle / Android Gradle Plugin", "unknown", f"AGP {requirements.agp} is outside compatibility matrix {COMPATIBILITY_MATRIX_VERSION}."))
        elif gradle_version is None:
            checks.append(("Gradle / Android Gradle Plugin", "unknown", "Gradle wrapper version is unknown."))
        else:
            minimum, minimum_java = matrix
            required_gradle = _numeric_version(minimum)
            if required_gradle and gradle_version < required_gradle:
                checks.append(("Gradle / Android Gradle Plugin", "incompatible", f"AGP {requirements.agp} requires at least Gradle {minimum}; wrapper is {requirements.gradle}."))
            else:
                checks.append(("Gradle / Android Gradle Plugin", "compatible", f"AGP {requirements.agp} and Gradle {requirements.gradle} meet the known minimum."))
            if inventory.java.major is None:
                checks.append(("JDK", "unknown", f"AGP {requirements.agp} needs JDK {minimum_java}+; installed JDK version is unknown."))
            elif inventory.java.major < minimum_java:
                checks.append(("JDK", "incompatible", f"AGP {requirements.agp} needs JDK {minimum_java}+; found JDK {inventory.java.major}."))
            else:
                checks.append(("JDK", "compatible", f"JDK {inventory.java.major} meets the AGP {requirements.agp} minimum."))
    for item in requirements.dynamic:
        checks.append((item, "unknown", f"{item} uses unsupported or dynamic project configuration."))
    if not requirements.dynamic and requirements.agp is None:
        checks.append(("Android Gradle Plugin", "unknown", "AGP version was not found in supported static declarations."))
    return ProjectCompatibility(COMPATIBILITY_MATRIX_VERSION, requirements, tuple(checks))
