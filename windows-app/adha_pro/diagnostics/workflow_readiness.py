"""Separate readiness states with freshness and evidence coverage."""
from __future__ import annotations

from dataclasses import dataclass
from time import monotonic


@dataclass(frozen=True)
class WorkflowReadiness:
    workflow: str
    status: str
    prerequisites: tuple[tuple[str, str], ...]
    coverage: tuple[str, ...]
    sampled_at: str | None
    age_seconds: int | None


def _status(checks):
    states = {state for _, state in checks}
    if "blocked" in states:
        return "blocked"
    if not checks or "unknown" in states:
        return "unknown"
    return "ready"


def evaluate_workflows(
    station,
    scan_evidence,
    *,
    now=None,
    driver_health_state="unknown",
    file_access_verified=False,
    service_mode_verified=False,
):
    """Build four independent claims; incomplete evidence never becomes a pass."""
    status = scan_evidence.status(now)
    sample = scan_evidence.sampled_at
    age = None
    if scan_evidence.monotonic_at is not None:
        age = max(0, int((monotonic() if now is None else now) - scan_evidence.monotonic_at))
    sample_text = sample.isoformat(timespec="seconds") if sample else None
    if status != "current":
        return tuple(
            WorkflowReadiness(
                name, "unknown", (("fresh scan", "unknown"),),
                ("No current scan evidence is available.",), sample_text, age,
            )
            for name in ("Drivers", "Development", "File access", "Service mode")
        )

    driver_state = (
        driver_health_state
        if driver_health_state in {"verified", "blocked", "unknown"}
        else "unknown"
    )
    driver_checks = [("current interface health", driver_state)]
    drivers = WorkflowReadiness(
        "Drivers", _status(driver_checks), tuple(driver_checks),
        ("Windows problem-code coverage is checked separately from Android interface visibility.",
         "Linux USB access is not inferred from transport discovery alone."),
        sample_text, age,
    )

    environment = getattr(station, "env", None)
    tool_ready = bool(
        environment is not None
        and environment.platform_tools_installed
        and environment.adb_responds
    )
    development_checks = [
        (
            "ADB executable responds",
            "verified" if tool_ready else "blocked" if environment is not None else "unknown",
        ),
        (
            "JDK available",
            "verified" if environment and environment.java_installed
            else "blocked" if environment is not None else "unknown",
        ),
    ]
    development = WorkflowReadiness(
        "Development", _status(development_checks), tuple(development_checks),
        ("Static host readiness only; a project-specific compatibility check may still block a build.",
         "No Gradle scripts or build configuration were executed."),
        sample_text, age,
    )

    file_checks = [
        ("file-access operation", "verified" if file_access_verified else "unknown"),
    ]
    file_access = WorkflowReadiness(
        "File access", _status(file_checks), tuple(file_checks),
        ("USB or MTP visibility alone does not establish readable phone storage.",),
        sample_text, age,
    )

    service_mode_observed = any(
        getattr(device, "mode", None) in {"edl", "mtk-preloader"}
        for device in getattr(station, "devices", ())
    )
    service_state = (
        "verified" if service_mode_observed and service_mode_verified
        else "blocked" if service_mode_observed
        else "unknown"
    )
    service_checks = [("service-mode workflow", service_state)]
    service_mode = WorkflowReadiness(
        "Service mode", _status(service_checks), tuple(service_checks),
        ("Readiness does not assert firmware compatibility or flashing safety.",),
        sample_text, age,
    )
    return drivers, development, file_access, service_mode
