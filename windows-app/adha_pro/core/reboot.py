"""Serial-scoped, allowlisted Android restart operations."""
from dataclasses import dataclass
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
