"""One opt-in, local snapshot of known driver and tool health categories."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from adha_pro.core.models import Station

DRIVERS = {
    "adb": "ADB driver", "fastboot": "Fastboot driver",
    "mtk-vcom": "MediaTek VCOM", "mtk-preloader": "MediaTek Preloader",
    "qualcomm": "Qualcomm QDLoader", "samsung": "Samsung USB driver", "usbdk": "UsbDk driver",
}
TOOLS = {
    "platform-tools": "Platform-tools", "adb": "ADB", "fastboot": "Fastboot",
    "python": "Python", "java": "Java", "libusb": "libusb",
    "usbdk-service": "UsbDk service", "enforcement": "Driver signature enforcement",
}
DRIVER_STATES = {"installed", "missing", "outdated", "conflict"}
SIGNATURES = {"signed", "unsigned", "invalid", "na", "unknown"}
TOOL_STATES = {"ready", "missing", "not on PATH", "not responding", "stopped", "disabled", "unknown"}
PLATFORMS = {"Windows", "Linux", "Other"}
VERSION = re.compile(r"[0-9]{1,5}(?:\.[0-9]{1,5}){1,4}\Z")
JAVA = re.compile(r'(?:java|openjdk) version "([0-9]{1,5}(?:\.[0-9]{1,5}){1,4})"')
MAX_BYTES = 16384


@dataclass(frozen=True)
class DriverHealth:
    status: str
    version: str = ""
    signature: str = "unknown"


@dataclass(frozen=True)
class ToolHealth:
    status: str
    version: str = ""


@dataclass(frozen=True)
class Baseline:
    captured_at: str
    platform: str
    inventory_available: bool
    drivers: tuple[tuple[str, DriverHealth], ...]
    tools: tuple[tuple[str, ToolHealth], ...]


@dataclass(frozen=True)
class Comparison:
    drivers: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    issues: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


def _version(raw):
    return raw if type(raw) is str and VERSION.fullmatch(raw) else ""


def _enum(raw, choices, fallback=None):
    return raw if type(raw) is str and raw in choices else fallback


def _presence(available, on_path=True):
    if available is False:
        return "missing"
    if available is True:
        return "ready" if on_path is True else "not on PATH" if on_path is False else "unknown"
    return "unknown"


def _response(platform_tools, responds):
    if platform_tools is not True:
        return "unknown"  # Combined probe doesn't distinguish which executable is missing.
    return "ready" if responds is True else "not responding" if responds is False else "unknown"


def capture(station: Station, *, inventory_available=True) -> Baseline:
    """Reduce a completed scan to an allowlisted, identifier-free snapshot."""
    env = station.env
    raw_os = env.os_name
    if not isinstance(raw_os, str) or not raw_os:
        raise ValueError("Run a readiness scan before capturing or comparing a baseline.")
    platform = next((k for k in ("Windows", "Linux") if raw_os == k or raw_os.startswith(k + " ")), "Other")
    versions_observed = platform == "Linux"
    inventory = {}
    seen = set()
    for driver in station.drivers:
        key = _enum(driver.id, DRIVERS)
        if key is None:
            continue
        if key in seen:
            # Ambiguous duplicate is not a reliable observation.
            inventory.pop(key, None)
            continue
        seen.add(key)
        status = _enum(driver.status, DRIVER_STATES)
        if status:
            version = _version(driver.version) if versions_observed and status != "missing" else ""
            signature = _enum(driver.signature, SIGNATURES, "unknown")
            inventory[key] = DriverHealth(status, version, signature)
    # pnputil/driverquery can both fail and the existing Windows classifier
    # still emits synthetic "missing" rows. Don't report mass removals from them.
    inventory_available = (inventory_available is True and bool(inventory) and
                           (platform != "Windows" or any(d.status != "missing" for d in inventory.values())))
    java = env.java_version
    java_match = JAVA.match(java) if type(java) is str and len(java) < 128 else None
    observations = {
        "platform-tools": ToolHealth(_presence(env.platform_tools_installed, env.platform_tools_on_path),
                                     _version(env.platform_tools_version)),
        "adb": ToolHealth(_response(env.platform_tools_installed, env.adb_responds)),
        "fastboot": ToolHealth(_response(env.platform_tools_installed, env.fastboot_responds)),
        "python": ToolHealth(_presence(env.python_installed, env.python_on_path), _version(env.python_version)),
        "libusb": ToolHealth(_presence(env.libusb_ok)),
    }
    if platform == "Windows":
        observations.update({
            "java": ToolHealth(_presence(env.java_installed), _version(java_match.group(1) if java_match else java)),
            "usbdk-service": ToolHealth({"running": "ready", "stopped": "stopped", "missing": "missing"}.get(
                env.usbdk_service if type(env.usbdk_service) is str else "", "unknown")),
            "enforcement": ToolHealth("ready" if env.signature_enforcement is True else
                                      "disabled" if env.signature_enforcement is False else "unknown"),
        })
    return Baseline(datetime.now(timezone.utc).isoformat(timespec="seconds"), platform, inventory_available,
                    tuple(sorted(inventory.items())) if inventory_available else (),
                    tuple(sorted(observations.items())))


@dataclass(frozen=True)
class _Issue:
    level: int
    reason: str


HEALTHY = _Issue(0, "")


def _driver_issue(row):
    return {
        "installed": HEALTHY, "outdated": _Issue(1, "reported outdated"),
        "missing": _Issue(2, "reported missing"), "conflict": _Issue(3, "driver conflict"),
    }[row.status]


def _signature_issue(row):
    if row.status == "missing":
        return HEALTHY
    return {
        "signed": HEALTHY, "na": HEALTHY, "unknown": None,
        "unsigned": _Issue(1, "unsigned package"),
        "invalid": _Issue(2, "invalid signature"),
    }[row.signature]


def _tool_issue(row):
    return {
        "ready": HEALTHY, "unknown": None,
        "not on PATH": _Issue(1, "not on PATH"),
        "not responding": _Issue(2, "not responding"), "stopped": _Issue(2, "service stopped"),
        "missing": _Issue(3, "missing or unavailable"), "disabled": _Issue(2, "disabled"),
    }[row.status]


def _regression(label, before, after):
    if before is None or after is None or before.level >= after.level:
        return None
    if before.level:
        return f"Worsened: {label} ({before.reason} → {after.reason})."
    return f"New issue: {label} ({after.reason})."


def _changed_fields(before, after, include_signature=False):
    fields = []
    if before.status != after.status:
        fields.append(f"status {before.status} → {after.status}")
    if before.version and after.version and before.version != after.version:
        fields.append(f"version {before.version} → {after.version}")
    if include_signature and before.signature != after.signature and (
        "unknown" not in (before.signature, after.signature)
        and before.status != "missing" and after.status != "missing"
    ):
        fields.append(f"signature {before.signature} → {after.signature}")
    return ", ".join(fields)


def compare(previous: Baseline, current: Baseline) -> Comparison:
    """Compare only categories reliably observed in both scans."""
    drivers, tools, issues, notes = [], [], [], []
    if previous.platform != current.platform or previous.platform == "Other":
        return Comparison(notes=("These scans are from different or unsupported platforms; no comparison was made.",))
    old, new = dict(previous.drivers), dict(current.drivers)
    if not previous.inventory_available or not current.inventory_available:
        notes.append("A driver inventory was unavailable or inconclusive; removals were not inferred.")
    else:
        if old.keys() != new.keys():
            notes.append("Driver categories not observed in both scans were not compared.")
        for key in sorted(old.keys() & new.keys()):
            before, after = old[key], new[key]
            label = DRIVERS[key]
            if before.status == "missing" and after.status != "missing":
                drivers.append(f"Added: {label} ({after.status}).")
            elif before.status != "missing" and after.status == "missing":
                drivers.append(f"Removed or no longer detected: {label} (reported missing).")
            elif fields := _changed_fields(before, after, include_signature=True):
                drivers.append(f"Changed: {label} ({fields}).")
            for check in (_driver_issue, _signature_issue):
                if issue := _regression(label, check(before), check(after)):
                    issues.append(issue)
    old, new = dict(previous.tools), dict(current.tools)
    if old.keys() != new.keys() or any(old[k].status == "unknown" or new[k].status == "unknown" for k in old.keys() & new.keys()):
        notes.append("Tool categories with unavailable observations were not compared.")
    for key in sorted(old.keys() & new.keys()):
        before, after = old[key], new[key]
        if "unknown" in (before.status, after.status):
            continue
        label = TOOLS[key]
        if fields := _changed_fields(before, after):
            tools.append(f"Changed: {label} ({fields}).")
        if issue := _regression(label, _tool_issue(before), _tool_issue(after)):
            issues.append(issue)
    return Comparison(tuple(drivers), tuple(tools), tuple(issues), tuple(notes))


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate baseline field.")
        result[key] = value
    return result


def _validate(raw):
    if type(raw) is not dict or set(raw) != {"schema", "captured_at", "platform", "inventory_available", "drivers", "tools"}:
        raise ValueError("Unrecognized baseline format.")
    if type(raw["schema"]) is not int or raw["schema"] != 1:
        raise ValueError("Unsupported baseline format.")
    timestamp = raw["captured_at"]
    if not isinstance(timestamp, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00", timestamp
    ):
        raise ValueError("Invalid baseline capture time.")
    try:
        stamp = datetime.fromisoformat(timestamp)
    except ValueError as exc:
        raise ValueError("Invalid baseline capture time.") from exc
    if stamp > datetime.now(timezone.utc):
        raise ValueError("Baseline capture time is in the future.")
    platform = _enum(raw["platform"], PLATFORMS)
    available = raw["inventory_available"]
    if not platform or type(available) is not bool:
        raise ValueError("Invalid baseline coverage metadata.")

    def rows(key, known, states, model):
        collection = raw[key]
        if type(collection) is not dict or not collection.keys() <= known.keys():
            raise ValueError("Baseline contains an unknown category.")
        driver = key == "drivers"
        fields = {"status", "version", "signature"} if driver else {"status", "version"}
        result = []
        for name, row in sorted(collection.items()):
            if type(row) is not dict or set(row) != fields or not _enum(row["status"], states):
                raise ValueError("Invalid baseline category status.")
            if row["version"] != "" and not _version(row["version"]):
                raise ValueError("Invalid baseline version.")
            if driver and not _enum(row["signature"], SIGNATURES):
                raise ValueError("Invalid baseline signature state.")
            result.append((name, model(**row)))
        return tuple(result)

    drivers = rows("drivers", DRIVERS, DRIVER_STATES, DriverHealth)
    tools = rows("tools", TOOLS, TOOL_STATES, ToolHealth)
    if bool(drivers) != available:
        raise ValueError("Driver inventory coverage does not match the recorded categories.")
    if platform == "Windows" and drivers and all(row.status == "missing" for _, row in drivers):
        raise ValueError("Inconclusive Windows driver inventory cannot be saved as observed.")
    return Baseline(timestamp, platform, available, drivers, tools)


def _regular(path: Path) -> os.stat_result | None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Baseline path is not a regular file.")
    return info


def load(path) -> Baseline | None:
    """Read a baseline if present. Reject corrupt, oversized, or unsafe data."""
    path = Path(path)
    available = _regular(path)
    if available is None:
        return None
    flags = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
             | getattr(os, "O_NONBLOCK", 0))
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(available, opened):
            raise ValueError("Baseline file changed before it could be read; try again.")
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Baseline file is too large.")
    try:
        decoded = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid baseline file.") from exc
    return _validate(decoded)


def save(path, baseline: Baseline, *, replace=False):
    """Publish a complete snapshot atomically. Replacement is explicit."""
    path = Path(path)
    if _regular(path) and not replace:
        raise FileExistsError("A baseline already exists.")
    drivers, tools = dict(baseline.drivers), dict(baseline.tools)
    if len(drivers) != len(baseline.drivers) or len(tools) != len(baseline.tools):
        raise ValueError("Duplicate baseline category.")
    raw = {
        "schema": 1, "captured_at": baseline.captured_at, "platform": baseline.platform,
        "inventory_available": baseline.inventory_available,
        "drivers": {key: asdict(value) for key, value in drivers.items()},
        "tools": {key: asdict(value) for key, value in tools.items()},
    }
    _validate(raw)
    with tempfile.NamedTemporaryFile("wb", dir=path.parent, prefix=".adha-baseline-", delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write((json.dumps(raw, sort_keys=True, indent=2) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            if replace:
                _regular(path)
                os.replace(tmp, path)
            elif os.name == "nt":
                tmp.rename(path)  # Windows rename cannot replace an existing file.
            else:
                os.link(tmp, path)  # Atomic no-clobber publication on POSIX.
        finally:
            tmp.unlink(missing_ok=True)


def delete(path):
    """Remove the regular baseline file; caller is responsible for confirmation."""
    path = Path(path)
    if _regular(path):
        path.unlink()


def snapshot_directory(data_dir):
    path = Path(data_dir) / "health-baselines"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _snapshot_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]{0,63}", name):
        raise ValueError("Use a name with 1 to 64 letters, numbers, spaces, dots, underscores or hyphens.")
    if name.strip().casefold() in {"", ".", ".."}:
        raise ValueError("Baseline name is required.")
    return name.strip()


def save_named(data_dir, name, baseline):
    name = _snapshot_name(name)
    path = snapshot_directory(data_dir) / f"{name}.json"
    if path.exists():
        raise FileExistsError("A named baseline already exists.")
    save(path, baseline)
    return path


def load_named(data_dir, name):
    name = _snapshot_name(name)
    return load(snapshot_directory(data_dir) / f"{name}.json")


def list_named(data_dir):
    root = snapshot_directory(data_dir)
    result = []
    for path in sorted(root.glob("*.json"), key=lambda item: item.name.casefold()):
        try:
            baseline = load(path)
        except (OSError, ValueError):
            continue
        if baseline is not None:
            result.append((path.stem, baseline))
    return tuple(result)


def delete_named(data_dir, name):
    name = _snapshot_name(name)
    path = snapshot_directory(data_dir) / f"{name}.json"
    if not path.exists():
        return False
    delete(path)
    return True
