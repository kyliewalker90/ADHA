"""Readiness score. Weights match the service-bench contract."""

from __future__ import annotations

from adha_pro.core.models import Conflict, Evaluation, Station

DRIVER_IDS = (
    "adb",
    "fastboot",
    "mtk-vcom",
    "mtk-preloader",
    "qualcomm",
    "samsung",
    "usbdk",
)


def readiness_label(score: int) -> str:
    if score >= 90:
        return "Flash Ready"
    if score >= 75:
        return "Minor Issues"
    if score >= 50:
        return "Driver Problems"
    return "Serious Conflicts"


def _driver(station: Station, driver_id: str):
    for driver in station.drivers:
        if driver.id == driver_id:
            return driver
    return None


def evaluate(station: Station) -> Evaluation:
    factors: list[tuple[str, int]] = []
    score = 100

    def deduct(label: str, delta: int) -> None:
        nonlocal score
        if delta == 0:
            return
        factors.append((label, delta))
        score += delta

    for driver in station.drivers:
        if driver.status == "missing":
            deduct(f"{driver.name} missing", -8)
        elif driver.status == "outdated":
            deduct(f"{driver.name} outdated", -5)
        elif driver.status == "conflict":
            deduct(f"{driver.name} conflict", -14)
        if driver.status != "missing" and driver.signature == "unsigned":
            deduct(f"{driver.name} unsigned", -6)
        if driver.status != "missing" and driver.signature == "invalid":
            deduct(f"{driver.name} invalid signature", -8)

    if station.extra_adb:
        deduct(f"{len(station.extra_adb)} extra ADB interfaces", -4 * len(station.extra_adb))
    for name in station.unsigned_extras:
        deduct(f"{name} unsigned", -6)

    env = station.env
    if not env.platform_tools_installed:
        deduct("Platform-tools missing", -12)
    elif not env.platform_tools_on_path:
        deduct("Platform-tools not on PATH", -6)
    if not env.python_installed:
        deduct("Python missing", -4)
    elif not env.python_on_path:
        deduct("Python not on PATH", -3)
    linux = env.os_name.startswith("Linux")
    if linux:
        for device in station.devices:
            if "USB access unavailable" in device.state:
                deduct(f"{device.name}: USB access unavailable", -14)
        if env.platform_tools_installed and not (env.adb_responds and env.fastboot_responds):
            deduct("Platform-tools not responding", -12)
    if not linux and not env.java_installed:
        deduct("Java missing", -2)
    if not linux and not env.is_admin:
        deduct("Not running as administrator", -4)
    usbdk = _driver(station, "usbdk")
    if usbdk and usbdk.status != "missing" and env.usbdk_service == "stopped":
        deduct("UsbDk service stopped", -5)
    if not env.libusb_ok:
        deduct("libusb backend unavailable", -4)
    if not env.signature_enforcement:
        deduct("Signature enforcement disabled", -4)

    score = max(0, min(100, score))
    conflicts = _conflicts(station)
    return Evaluation(score, readiness_label(score), factors, conflicts, [])


def _conflicts(station: Station) -> list[Conflict]:
    found: list[Conflict] = []
    pre = _driver(station, "mtk-preloader")
    if pre and (pre.status == "conflict" or "usbser" in pre.binding.lower()):
        found.append(
            Conflict(
                "mtk-generic",
                "critical",
                "MediaTek Preloader device is currently assigned to a generic Microsoft USB driver.",
                f"Binding is {pre.binding}.",
                "fix-preloader",
            )
        )
    adb = _driver(station, "adb")
    adb_count = (0 if not adb or adb.status == "missing" else 1) + len(station.extra_adb)
    if adb_count > 1:
        found.append(
            Conflict(
                "multi-adb",
                "warning",
                "Multiple ADB interfaces detected. Flashing issues may occur.",
                "Interfaces: " + ", ".join(station.extra_adb),
                "fix-duplicate-adb",
            )
        )
    if not station.env.os_name.startswith("Linux") and any(device.mode == "edl" for device in station.devices):
        qd = _driver(station, "qualcomm")
        if not qd or qd.status != "installed":
            found.append(
                Conflict(
                    "edl-qdloader",
                    "critical",
                    "Qualcomm HS-USB QDLoader 9008 is on the bus without a working QDLoader driver.",
                    "QFIL needs the Qualcomm driver on VID 05C6 PID 9008.",
                    "fix-qdloader",
                )
            )
    return found
