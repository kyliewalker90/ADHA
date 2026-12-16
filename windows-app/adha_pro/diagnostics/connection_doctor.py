"""Pure, redacted interpretation of an already collected connection snapshot."""
from dataclasses import dataclass
from sys import platform as running_platform

from adha_pro.core.models import Station


@dataclass(frozen=True)
class Finding:
    state: str
    title: str
    evidence: tuple[str, ...]
    next_steps: tuple[str, ...]
    ready: bool = False


def _targets(devices):
    # A serial is used internally for deduplication only. A missing identity
    # cannot justify collapsing distinct observations into one target.
    identified = set()
    results = []
    for device in devices:
        serial = device.serial.casefold()
        if serial and serial in identified:
            continue
        if serial:
            identified.add(serial)
        results.append(device)
    return results


def diagnose(station: Station, workflow: str = "files", platform: str | None = None) -> Finding:
    """Explain the active workflow without executing commands or exporting identifiers.

    A compatible interface is not proof of file readability, a working cable
    under load, or permission or safety to flash a phone.
    """
    if workflow not in ("files", "adb", "fastboot"):
        raise ValueError("Choose files, adb, or fastboot.")
    host = (platform or station.env.os_name or running_platform).casefold()
    linux = host.startswith("linux")
    windows = host.startswith(("windows", "win32"))
    data_cable = "Connect the original phone directly with a known data-capable USB cable, then refresh Devices."
    select_files = "Unlock the phone, choose File Transfer in its USB preferences, then open Files → Select phone storage."
    enable_adb = "Unlock the phone and enable USB debugging only if you need ADB. Approve the computer prompt only if you trust it."
    fastboot_step = "Check whether this phone supports Fastboot. Use the manufacturer's directions to enter its bootloader mode, then refresh."
    one_target = "Disconnect extra phones or close extra emulators, then refresh to verify the intended target."
    no_flash = "Fastboot detection alone does not verify the model, bootloader lock state, or safety of any flashing operation."
    states = station.connection_checks
    adb = _targets(d for d in station.devices if d.mode == "adb")
    fastboot = _targets(d for d in station.devices if d.mode == "fastboot")
    mtp = _targets(d for d in station.devices if d.mode == "mtp")
    service = any(d.mode in {"edl", "mtk-preloader"} for d in station.devices)
    usb = any(d.mode == "usb" for d in station.devices)
    denied_adb = any(d.state == "USB access unavailable" for d in adb)
    denied_usb = any("USB access unavailable" in d.state for d in station.devices if d.mode == "usb")
    tool_check = states.get(workflow) if workflow != "files" else None
    tool_name = "ADB" if workflow == "adb" else "Fastboot"
    evidence = []
    for tool, label in (("adb", "ADB"), ("fastboot", "Fastboot")):
        state = states.get(tool)
        if state == "missing":
            evidence.append(f"{label} executable was not found.")
        elif state == "failed":
            evidence.append(f"{label} was found but its device listing did not complete.")
        elif state == "access_denied":
            evidence.append(f"{label} reported a USB access error.")
    if mtp:
        evidence.append("An MTP/PTP interface is visible; shared-file access was not opened or verified.")
    if usb:
        evidence.append("The OS saw a USB interface; this does not establish File Transfer or debugging access.")
    if service:
        evidence.append("A service-mode USB interface is visible; it is not a normal Android file or debugging connection.")

    def result(state, title, steps, ready=False, observed=()):
        return Finding(state, title, tuple((*evidence, *observed)), tuple(steps), ready)

    targets = {"adb": adb, "fastboot": fastboot, "files": mtp}[workflow]
    if len(targets) > 1:
        return result("multiple_targets", "Multiple target interfaces detected", (one_target,),
                      observed=(f"{len(targets)} interfaces were reported for this workflow.",))

    if workflow == "adb" and adb:
        state = adb[0].state
        if state == "device":
            return result("authorized", "ADB is authorized", ("Confirm the intended device before using debugging features.",), True,
                          ("ADB reported the device in normal authorized mode.",))
        if state == "unauthorized":
            return result("unauthorized", "ADB authorization is pending",
                          ("Unlock the phone and approve the USB debugging prompt only if you trust this computer.",
                           "If no prompt appears, reconnect with an unlocked screen and refresh."))
        if state == "offline":
            return result("offline", "ADB sees an offline device", (data_cable, "Wait for Android to finish booting and unlock it."))
        if state in ("recovery", "sideload"):
            return result(state, f"ADB sees {state} mode",
                          ("This is not normal Android debugging. Return to Android using the phone's recovery menu if you want normal ADB.",),
                          observed=(f"ADB reported {state} mode.",))

    if workflow == "fastboot" and fastboot and tool_check != "access_denied":
        return result("fastboot", "Fastboot transport detected", (no_flash,), True,
                      ("The Fastboot listing reported a target.",))
    if workflow == "files" and mtp:
        label = "mtp_detected" if adb or fastboot else "mtp_only"
        return result(label, "File Transfer interface detected", (select_files, "USB debugging is not required for shared files."))
    if workflow != "files" and (tool_check == "access_denied" or (workflow == "adb" and denied_adb)
                              or (denied_usb and tool_check == "ok" and not targets)):
        action = ("Verify the installed Android udev rules and your account access. Replug after an authorized administrator fixes access; do not run ADHA as root."
                  if linux else "Check Device Manager for errors and install the manufacturer's signed Android USB driver if needed."
                  if windows else "Check the OS USB access settings and approved Android driver or rules.")
        return result("usb_access_denied", "USB access unavailable", (action, data_cable))
    if tool_check in ("missing", "failed"):
        if tool_check == "missing":
            action = ("Install the distribution's Android platform-tools packages (adb and fastboot) and restart ADHA."
                      if linux else "Use the official Android SDK Platform-Tools or rerun the ADHA installer to repair its tools."
                      if windows else "Install the official Android SDK Platform-Tools and ensure ADHA can find them.")
            return result("tool_missing", f"{tool_name} is unavailable", (action,))
        return result("tool_failed", f"{tool_name} device listing failed",
                      ("Check the platform-tools installation or use a current official copy.", "Refresh Devices. A listing failure does not establish that no phone is connected."))

    if fastboot:
        action = select_files if workflow == "files" else enable_adb
        return result("fastboot", "The phone is in Fastboot", ("Return to Android using the manufacturer's directions for this phone.", action, no_flash))
    if adb:
        state = adb[0].state
        if state in ("recovery", "sideload"):
            action = select_files if workflow == "files" else fastboot_step
            return result(state, f"The phone is in {state} mode", ("This is not the normal Android session.", action))
        if workflow == "files":
            return result("no_file_transfer", "Android debugging is visible; File Transfer is not",
                          (select_files, "USB debugging is not required for shared files."))
        return result("android_mode", "ADB is visible; Fastboot is not", (fastboot_step, no_flash))
    if mtp:
        return result("mtp_only", "Only a File Transfer interface is visible",
                      (enable_adb if workflow == "adb" else fastboot_step,))
    if service:
        return result("service_mode", "A USB service mode is visible",
                      ("Do not treat this mode as normal ADB, Fastboot, or shared storage. Check the manufacturer's recovery guidance.",))
    if usb:
        return result("usb_only", "USB is visible; the requested interface is not",
                      ({"files": select_files, "adb": enable_adb, "fastboot": fastboot_step}[workflow], data_cable))
    if not states:
        return result("not_checked", "No connection scan yet", ("Refresh Devices to collect connection evidence.",))
    return result("disconnected", "No matching connection detected",
                  (data_cable, {"files": select_files, "adb": enable_adb, "fastboot": fastboot_step}[workflow]))
