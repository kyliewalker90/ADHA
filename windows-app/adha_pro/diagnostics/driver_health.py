"""Read-only Device Manager triage for present Android USB interfaces.

Problem-code semantics: https://learn.microsoft.com/windows-hardware/drivers/install/device-manager-error-messages
Only fixed labels, counts and problem codes leave this module.
"""
from collections import Counter
from dataclasses import asdict, dataclass
import os
import re
from threading import Event, Lock, Thread

# Guidance intentionally stays inside normal signed-driver and USB workflows.
_PROBLEMS = {
    10: ("Device failed to start",
         "Unlock the phone, reconnect it directly with a known data cable, and rescan. "
         "If it persists, check Windows Update and the phone maker for a compatible signed driver."),
    22: ("Device is disabled",
         "Check the device's status in Device Manager. On a managed PC, ask your administrator "
         "whether the interface is allowed."),
    28: ("No matching driver installed",
         "Check Windows Update or the phone maker for a signed driver matching this interface. "
         "For file transfers, unlock the phone and select File Transfer first."),
    31: ("Required driver did not load",
         "Check Device Manager for the installed driver provider and Windows Update or the phone "
         "maker for a compatible signed package."),
    39: ("Driver could not load",
         "Use Windows Update or the phone maker's signed driver package. Check Device Manager "
         "again after following the vendor's normal installation instructions."),
    43: ("Device or driver reported a problem",
         "Reconnect directly with a known data cable and another USB port. If the same code follows "
         "the phone to another PC, check the phone maker's support guidance."),
    48: ("Driver blocked by Windows for compatibility",
         "Check Windows Update or the phone maker for a newer compatible signed driver. "
         "Keep Windows security protections enabled."),
    52: ("Windows could not verify the driver signature",
         "Use Windows Update or the phone maker's compatible signed driver. "
         "Keep driver-signature enforcement enabled."),
}
_OTHER = ("Windows reported an interface problem",
          "Open Device Manager, check the interface's device status, and look up the exact code "
          "in Microsoft's Device Manager error reference.")
_USB_ID = re.compile(r"^USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})(?:&[^\\]+)?\\[^\\]+$", re.I)
_ADB = re.compile(r"\bADB\b|\bAndroid Debug Bridge\b", re.I)
_BOOT = re.compile(r"\b(?:Fastboot|Android Bootloader)\b", re.I)
_ANDROID = re.compile(r"\b(?:Android|Pixel|Galaxy)\b", re.I)
_MTP = re.compile(r"\bMTP\b|\bFile Transfer\b", re.I)
_SCAN = Lock()


@dataclass(frozen=True)
class DriverProblem:
    interface: str
    code: int
    title: str
    action: str
    count: int


@dataclass(frozen=True)
class DriverHealth:
    state: str
    observed: int = 0
    unverified: int = 0
    problems: tuple[DriverProblem, ...] = ()

    def as_dict(self):
        """JSON-safe support summary with no device names, hardware IDs or serials."""
        return {
            "state": self.state,
            "observed": self.observed,
            "unverified": self.unverified,
            "problems": [asdict(p) for p in self.problems],
        }


def _interface(entity, match):
    vid, pid = (v.upper() for v in match.groups())
    name = getattr(entity, "Name", None) or ""
    pnp = (getattr(entity, "PNPClass", None) or "").casefold()
    # A Samsung phone may advertise a user-chosen name without any Android keywords.
    # Require the known USB product and its Windows MTP binding, not just a vendor ID:
    # sibling modem/composite rows share the same VID/PID.
    service = (getattr(entity, "Service", None) or "").casefold()
    if (vid, pid) == ("04E8", "6860") and pnp == "wpd" and service == "wudfwpdmtp":
        return "Android file transfer"
    # Names, classes and bindings identify interfaces and are never exposed.
    if _BOOT.search(name) or (vid, pid) == ("18D1", "4EE0"):
        return "Android Fastboot"
    if _ADB.search(name):
        return "Android ADB"
    if vid == "0E8D" and pid in {"2000", "0003", "2001"}:
        return "MediaTek service mode"
    if (vid, pid) == ("05C6", "9008"):
        return "Qualcomm emergency interface"
    if _ANDROID.search(name) and (pnp == "wpd" or _MTP.search(name)):
        return "Android file transfer"
    # A missing driver can leave PNPClass empty. Only specific Android product
    # labels qualify; a vendor ID on a composite or unknown node is insufficient.
    label = name.strip().casefold()
    if (pnp in {"androidusbdeviceclass", "androidphone", "androiddevice"}
            or label in {"android", "android device", "android phone"}
            or (vid == "18D1" and re.match(r"^pixel(?:\s+\d+.*)?$", label))
            or (vid == "04E8" and re.match(r"^samsung galaxy(?:\s+.+)?$", label))):
        return "Android USB interface"
    return None


def from_entities(rows):
    """Summarize existing Win32_PnPEntity results; failures don't imply good health."""
    if rows is None:
        return DriverHealth("unavailable")
    counts = Counter()
    observed = unknown = 0
    seen = set()
    try:
        for entity in rows:
            device_id = getattr(entity, "DeviceID", None) or ""
            present = getattr(entity, "Present", None)
            if not isinstance(device_id, str) or present is False or present == 0:
                continue
            match = _USB_ID.fullmatch(device_id)
            if not match or not (interface := _interface(entity, match)):
                continue
            key = device_id.casefold()
            if key in seen:
                continue
            seen.add(key)
            observed += 1
            code = getattr(entity, "ConfigManagerErrorCode", None)
            if not present or type(code) is not int or not 0 <= code <= 0xFFFF:
                unknown += 1
            elif code != 0:
                counts[interface, code] += 1
    except Exception:
        return DriverHealth("unavailable")
    problems = tuple(DriverProblem(interface, code, *_PROBLEMS.get(code, _OTHER), count)
                     for (interface, code), count in sorted(counts.items()))
    state = "problems" if problems else "unknown" if unknown else "ok" if observed else "none_detected"
    return DriverHealth(state, observed, unknown, problems)


def scan_windows(client=None, timeout=3.0):
    """Read one bounded snapshot, allowing at most one WMI worker at a time.

    The wait is bounded; a stuck WMI call may remain on its daemon thread, in
    which case subsequent requests return unavailable rather than spawning more.
    """
    if client is None:
        if os.name != "nt":
            return DriverHealth("unavailable")
        from .probes import WindowsPnP
        client = WindowsPnP()
    if not _SCAN.acquire(blocking=False):
        return DriverHealth("unavailable")
    done = Event()
    result = DriverHealth("unavailable")

    def query():
        nonlocal result
        try:
            result = from_entities(client.Win32_PnPEntity())
        except Exception:
            pass
        finally:
            _SCAN.release()
            done.set()

    try:
        Thread(target=query, daemon=True, name="adha-driver-health").start()
    except Exception:
        _SCAN.release()
        return result
    return result if done.wait(max(0.0, min(timeout, 5.0))) else DriverHealth("unavailable")
