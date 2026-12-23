"""Serial-scoped, allowlisted Android restart operations."""
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from adha_pro.diagnostics.probes import run_cmd, platform_tool, _parse_adb, _parse_fastboot

LABELS = {"system":"Android system", "recovery":"Recovery", "bootloader":"Bootloader / Fastboot",
          "fastboot":"Fastbootd (userspace)", "download":"Samsung Download mode"}

def blocked(d):
    if d.mode not in ("adb","fastboot"):
        return "USB detection and File Transfer alone cannot reboot a phone. Enable USB debugging and authorize this PC, or enter Fastboot manually."
    if not d.serial or d.serial.lower() in ("unknown","none","n/a") or "?" in d.serial:
        return "A unique serial number is required. Reconnect the phone and scan again."
    if d.mode == "fastboot" and d.state == "fastboot":
        return ""
    if d.mode == "adb" and d.state in ("device","recovery"):
        return ""
    return {"unauthorized":"Unlock the phone and approve USB debugging for this PC.",
            "offline":"ADB is offline. Reconnect the phone and scan again.",
            "sideload":"Finish or cancel sideload on the phone before rebooting."}.get(d.state, "Check device permissions and rescan.")

@dataclass(frozen=True)
class Route:
    tool: str
    serial: str
    state: str
    brand: str
    model: str
    userspace: str
    targets: tuple

def inspect_device(d, run=run_cmd, resolve=platform_tool):
    reason = blocked(d)
    if reason:
        raise ValueError(reason)
    tool = resolve(d.mode)
    if not tool:
        raise ValueError("Install Android platform-tools and rescan.")
    adb = d.mode == "adb"
    code, listing = run([tool,"devices"] + (["-l"] if adb else []), timeout=8)
    matches = [x for x in (_parse_adb if adb else _parse_fastboot)(listing) if x.serial == d.serial]
    if code or len(matches) != 1 or matches[0].state != d.state:
        raise ValueError("Device disconnected, ambiguous or changed state. Scan again.")
    def query(*args):
        status, value = run([tool,"-s",d.serial,*args], timeout=6)
        return value.strip() if status == 0 else ""
    brand = model = userspace = ""
    targets = ["system"]
    if adb:
        brand = query("shell","getprop","ro.product.manufacturer").lower()
        model = query("shell","getprop","ro.product.model") or matches[0].name
        if d.state == "device":
            targets.append("recovery")
        if brand == "samsung" or (not brand and model.upper().startswith("SM-")):
            targets.append("download")
        else:
            targets.extend(["bootloader","fastboot"])
    else:
        import re
        result = query("getvar","is-userspace")
        match = re.search(r"is-userspace:\s*(yes|no)", result.lower())
        userspace = match.group(1) if match else "unknown"
        targets.extend(["recovery","bootloader"])
        if userspace != "yes":
            targets.append("fastboot")
    return Route(tool,d.serial,d.state,brand,model,userspace,tuple(targets))

def restart(d, route, target, run=run_cmd, resolve=platform_tool):
    if target not in route.targets or target not in LABELS:
        raise ValueError("Unsupported destination")
    if inspect_device(d,run,resolve) != route:
        raise ValueError("Device or mode changed. Select the destination again.")
    args = [route.tool,"-s",route.serial,"reboot"]
    if target != "system":
        args.append(target)
    status, output = run(args, timeout=15)
    if status:
        raise RuntimeError(output[:500] or "The device did not accept the reboot request.")
    return "Request sent for " + LABELS[target] + ". Check the phone screen. Some models may restart normally instead."


@dataclass(frozen=True)
class RebootObservation:
    status: str
    expected: str
    elapsed_seconds: float
    detail: str


def observe_reboot(
    route,
    target,
    *,
    timeout=120,
    interval=2,
    cancel=None,
    run=run_cmd,
    resolve=platform_tool,
    clock=monotonic,
    wait=sleep,
):
    """Wait for the same serial to reappear in the requested ADB/Fastboot state."""
    if target not in route.targets or target not in LABELS:
        raise ValueError("The requested destination was not verified for this device.")
    if type(timeout) not in (int, float) or not 1 <= timeout <= 600:
        raise ValueError("Reboot timeout must be between 1 and 600 seconds.")
    if type(interval) not in (int, float) or not 0.1 <= interval <= 5:
        raise ValueError("Reboot polling interval must be between 0.1 and 5 seconds.")
    if target == "download":
        return RebootObservation(
            "unsupported", LABELS[target], 0,
            "Samsung Download mode cannot be verified through ADB or Fastboot; check the phone directly.",
        )
    expected_mode = "adb" if target in {"system", "recovery"} else "fastboot"
    expected_state = target if target in {"recovery", "fastboot"} else (
        "device" if target == "system" else "fastboot"
    )
    started = clock()
    deadline = started + timeout
    source_mode = "adb" if Path(route.tool).stem.casefold().startswith("adb") else "fastboot"
    seen_transition = source_mode != expected_mode or route.state != expected_state
    if target == "fastboot" and route.userspace == "yes":
        seen_transition = False
    while True:
        now = clock()
        elapsed = max(0.0, now - started)
        if cancel is not None and cancel.is_set():
            return RebootObservation(
                "cancelled", LABELS[target], elapsed,
                "Waiting was cancelled; the reboot request may still complete.",
            )
        binary = resolve(expected_mode)
        if binary:
            args = [str(binary), "devices", "-l"] if expected_mode == "adb" else [str(binary), "devices"]
            status, text = run(args, timeout=8)
            if status == 0:
                parser = _parse_adb if expected_mode == "adb" else _parse_fastboot
                matches = [item for item in parser(text) if item.serial == route.serial]
                if not matches or (len(matches) == 1 and matches[0].state != expected_state):
                    seen_transition = True
                if len(matches) > 1:
                    return RebootObservation(
                        "ambiguous", LABELS[target], elapsed,
                        "The original device serial appeared more than once; completion is unverified.",
                    )
                if len(matches) == 1 and matches[0].state == expected_state:
                    if target == "fastboot":
                        import re

                        code, value = run(
                            [str(binary), "-s", route.serial, "getvar", "is-userspace"],
                            timeout=8,
                        )
                        if code or not re.search(r"is-userspace:\s*yes", value, re.IGNORECASE):
                            if not code and re.search(r"is-userspace:\s*no", value, re.IGNORECASE):
                                seen_transition = True
                            if now >= deadline:
                                return RebootObservation(
                                    "timed_out", LABELS[target], elapsed,
                                    "Fastboot is visible, but Fastbootd mode was not verified.",
                                )
                            wait(min(interval, deadline - now))
                            continue
                        seen_transition = True
                    if not seen_transition:
                        if now >= deadline:
                            return RebootObservation(
                                "timed_out", LABELS[target], elapsed,
                                "The original transport never left its pre-reboot state; completion is unverified.",
                            )
                        wait(min(interval, deadline - now))
                        continue
                    return RebootObservation(
                        "completed", LABELS[target], elapsed,
                        f"The original device serial reappeared in {LABELS[target]}.",
                    )
        if now >= deadline:
            return RebootObservation(
                "timed_out", LABELS[target], elapsed,
                "The original device serial did not reappear in the expected mode before the timeout; "
                "a different connected phone cannot satisfy this request.",
            )
        wait(min(interval, deadline - now))
