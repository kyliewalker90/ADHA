from __future__ import annotations

import os
import ctypes.util
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass

import psutil

from adha_pro.core.models import Device, Driver, Environment, Station

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run_cmd(args: list[str], timeout: int = 20, cwd: str | None = None, env: dict[str, str] | None = None) -> tuple[int, str]:
    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=env,
            creationflags=CREATE_NO_WINDOW,
            check=False,
        )
        return completed.returncode, ((completed.stdout or "") + (completed.stderr or "")).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def is_admin() -> bool:
    if os.name != "nt":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def signature_enforced() -> bool:
    if os.name != "nt":
        return True
    code, text = run_cmd(["bcdedit", "/enum", "{current}"])
    if code != 0:
        return True
    lowered = text.lower()
    return "testsigning" not in lowered or "testsigning             no" in lowered or "testsigning no" in lowered


@dataclass
class RawTools:
    adb_path: str
    fastboot_path: str
    adb_text: str
    fastboot_text: str
    pnputil_text: str
    driverquery_text: str
    driver_inventory_available: bool = False


def environment_probe() -> Environment:
    adb = platform_tool("adb")
    fastboot = platform_tool("fastboot")
    java = shutil.which("java")
    py_ok = sys.version_info >= (3, 12)
    java_version = ""
    if java:
        _, java_version = run_cmd(["java", "-version"])
        java_version = java_version.splitlines()[0] if java_version else ""
    adb_code, adb_text = run_cmd([adb, "version"]) if adb else (1, "")
    fb_code, _fb_text = run_cmd([fastboot, "--version"]) if fastboot else (1, "")
    usbdk = _service_state("UsbDk")
    memory = psutil.virtual_memory().total / (1024**3)
    return Environment(
        python_installed=True,
        python_version=platform.python_version(),
        python_on_path=py_ok and bool(shutil.which("python") or shutil.which("python3")),
        java_installed=bool(java),
        java_version=java_version,
        platform_tools_installed=bool(adb and fastboot),
        platform_tools_version=_version_token(adb_text),
        platform_tools_on_path=bool(shutil.which("adb") and shutil.which("fastboot")),
        adb_responds=adb_code == 0,
        fastboot_responds=fb_code == 0,
        is_admin=is_admin(),
        signature_enforcement=signature_enforced(),
        usbdk_service=usbdk,
        libusb_ok=bool(ctypes.util.find_library("usb-1.0")) if sys.platform.startswith("linux") else usbdk == "running",
        os_name=f"{platform.system()} {platform.release()}",
        build=platform.version(),
        cpu=platform.processor() or platform.machine(),
        ram_gb=round(memory),
        computer_name=platform.node(),
    )


def _version_token(text: str) -> str:
    for token in text.split():
        if token[:1].isdigit():
            return token
    return ""


def _service_state(name: str) -> str:
    if os.name != "nt":
        return "missing"
    code, text = run_cmd(["sc", "query", name])
    if code != 0:
        return "missing"
    if "RUNNING" in text:
        return "running"
    return "stopped"


def platform_tool(name):
    if os.name == "nt":
        from adha_pro.main import data_dir
        for root in (data_dir() / "tools", Path(__file__).resolve().parents[2]):
            path = root / "platform-tools" / (name + ".exe")
            if path.is_file():
                return str(path)
    selected = shutil.which(name)
    if not selected:
        return None
    try:
        from adha_pro.diagnostics.tool_selection import resolve_tool
        managed = data_dir() / "tools" / "platform-tools" if os.name == "nt" else None
        bundled = Path(__file__).resolve().parents[2] / "platform-tools" if os.name == "nt" else None
        resolved, _ = resolve_tool(name, platform_tools=managed, bundled_platform_tools=bundled)
        if resolved is not None:
            return str(resolved)
    except (OSError, ValueError):
        pass
    return selected


def _transport_access_denied(text: str) -> bool:
    # These phrases describe an explicit transport access error rather than
    # merely an empty device listing. Never retain the tool's raw text.
    lowered = text.casefold()
    return any(phrase in lowered for phrase in (
        "no permissions", "permission denied", "access is denied",
        "libusb_error_access", "insufficient permissions",
    ))


def device_probe(*, connection_checks: dict[str, str] | None = None) -> list[Device]:
    devices: list[Device] = []
    for tool, arguments, parser in (
        ("adb", ["devices", "-l"], _parse_adb),
        ("fastboot", ["devices"], _parse_fastboot),
    ):
        path = platform_tool(tool)
        if not path:
            if connection_checks is not None:
                connection_checks[tool] = "missing"
            continue
        code, text = run_cmd([path, *arguments])
        denied = _transport_access_denied(text)
        if code == 0:
            devices.extend(parser(text))
        if connection_checks is not None:
            connection_checks[tool] = "access_denied" if denied else "ok" if code == 0 else "failed"
    if sys.platform.startswith("linux"):
        devices.extend(_linux_usb_devices())
    elif os.name == "nt":
        devices.extend(_wmi_special_modes())
        devices.extend(_google_usb_devices(_present_usb_ids(), devices))
    return devices


def _parse_adb(text: str) -> list[Device]:
    found: list[Device] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        state = "USB access unavailable" if parts[1:3] == ["no", "permissions"] else parts[1]
        if state not in {"device", "recovery", "sideload", "unauthorized", "offline", "USB access unavailable"}:
            continue
        model = _field(parts, "model:") or "Android device"
        product = _field(parts, "product:")
        found.append(
            Device("adb", model, product or model, "", "", parts[0], "unknown", "", "", "", state)
        )
    return found


def _field(parts: list[str], prefix: str) -> str:
    for part in parts:
        if part.startswith(prefix):
            return part.split(":", 1)[1]
    return ""


def _parse_fastboot(text: str) -> list[Device]:
    found: list[Device] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "fastboot" and parts[0].strip("?"):
            found.append(Device("fastboot", "Fastboot device", "", "", "", parts[0], "unknown", "", "", "", "fastboot"))
    return found


def _linux_usb_devices(root: Path = Path("/sys/bus/usb/devices"), dev_root: Path = Path("/dev/bus/usb")) -> list[Device]:
    """Observe USB descriptors without opening or modifying a phone."""
    found = []
    def read(folder, name):
        try:
            return (folder / name).read_text().strip()
        except OSError:
            return ""
    for folder in sorted(root.glob("*")):
        vid, pid = read(folder, "idVendor").upper(), read(folder, "idProduct").upper()
        interfaces = list(root.glob(folder.name + ":*")) + list(folder.glob(folder.name + ":*"))
        mtp = any("mtp" in read(i, "interface").lower() or (read(i, "bInterfaceClass").lower(), read(i, "bInterfaceSubClass").lower(), read(i, "bInterfaceProtocol").lower()) == ("06", "01", "01") for i in interfaces)
        if vid == "0E8D" and pid in {"2000", "0003", "2001"}:
            mode, name = "mtk-preloader", "MediaTek USB service device"
        elif (vid, pid) == ("05C6", "9008"):
            mode, name = "edl", "Qualcomm QDLoader 9008"
        elif mtp:
            mode, name = "mtp", read(folder, "product") or "MTP/PTP USB device"
        elif vid == "18D1":
            mode, name = "usb", read(folder, "product") or "Google USB device"
        elif vid == "04E8":
            mode, name = "usb", "Samsung USB device"
        else:
            continue
        bus, number = read(folder, "busnum"), read(folder, "devnum")
        node = dev_root / bus.zfill(3) / number.zfill(3)
        state = "accessible" if bus and number and os.access(node, os.R_OK | os.W_OK) else "USB access unavailable"
        if mode == "mtp":
            state = "MTP/PTP interface detected; " + state
        found.append(Device(mode, name, read(folder, "product"), read(folder, "manufacturer"), "", read(folder, "serial") or folder.name, "unknown", vid, pid, str(node), state))
    return found


def _present_usb_ids():
    """Enumerate currently present USB nodes even without WMI or platform-tools."""
    import ctypes
    import logging
    cm = ctypes.WinDLL("cfgmgr32.dll")
    flags = 0x00000001 | 0x00000100  # ENUMERATOR | PRESENT
    for _ in range(3):
        length = ctypes.c_ulong()
        if cm.CM_Get_Device_ID_List_SizeW(ctypes.byref(length), "USB", flags):
            break
        buf = ctypes.create_unicode_buffer(length.value)
        result = cm.CM_Get_Device_ID_ListW("USB",buf,length.value,flags)
        if result == 0:
            return [s for s in buf[:].split("\0") if s]
        if result != 0x1A:  # CR_BUFFER_SMALL during a mode switch
            break
    logging.warning("Windows USB enumeration unavailable")
    return []


def _google_usb_devices(ids, known):
    """Never infer storage access or a Pixel model from Google's vendor ID."""
    seen = {d.serial.casefold() for d in known if d.serial}
    for instance in ids:
        parts = instance.split("\\")
        if len(parts) != 3 or parts[0].upper() != "USB" or "&MI_" in parts[1].upper():
            continue
        vid, pid = _vid_pid(instance)
        serial = parts[-1]
        if vid != "18D1" or not pid or serial.casefold() in seen:
            continue
        if any(d.mode == "mtp" and (d.serial.casefold() == instance.casefold() or
               _usb_parent(d.serial).casefold() == instance.casefold()) for d in known):
            continue
        seen.add(serial.casefold())
        state = "USB connected · File Transfer not detected"
        if pid == "4EE7":
            state = "USB connected · ADB interface · No File Transfer"
        yield Device("usb", "Google USB device", "", "Google", "", serial,
                     "unknown", vid, pid, "", state)


def _usb_parent(instance):
    if os.name != "nt" or not instance:
        return ""
    import ctypes
    cm = ctypes.WinDLL("cfgmgr32.dll")
    child, parent = ctypes.c_ulong(), ctypes.c_ulong()
    buf = ctypes.create_unicode_buffer(256)
    if (not cm.CM_Locate_DevNodeW(ctypes.byref(child), instance, 0)
            and not cm.CM_Get_Parent(ctypes.byref(parent), child, 0)
            and not cm.CM_Get_Device_IDW(parent, buf, len(buf), 0)):
        return buf.value
    return ""


class WindowsPnP:
    """Read ordinary values while the calling thread owns its COM apartment."""
    def Win32_PnPEntity(self):
        import pythoncom
        initialized = False
        try:
            pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
            initialized = True
        except pythoncom.com_error as error:
            if error.hresult != -2147417850:  # RPC_E_CHANGED_MODE: already MTA
                raise
        try:
            return self._snapshot()
        finally:
            if initialized:
                pythoncom.CoUninitialize()

    @staticmethod
    def _snapshot():
        from types import SimpleNamespace
        from win32com.client import GetObject
        fields = "Name DeviceID PNPClass Present Service Status ConfigManagerErrorCode".split()
        service = GetObject("winmgmts:root/cimv2")
        rows = service.ExecQuery("SELECT " + ", ".join(fields) + " FROM Win32_PnPEntity")
        return [SimpleNamespace(**{field: row.Properties_(field).Value for field in fields})
                for row in rows]


def _wmi_special_modes() -> list[Device]:
    if os.name != "nt":
        return []
    return _windows_devices(WindowsPnP())


def _windows_devices(client):
    found = []
    try:
        for entity in client.Win32_PnPEntity():
            name = entity.Name or ""
            device_id = entity.DeviceID or ""
            vid, pid = _vid_pid(device_id)
            if getattr(entity,"Present",None) is False:
                continue
            if getattr(entity,"PNPClass","") == "WPD" or "mtp" in name.lower():
                found.append(Device("mtp",name or "Portable device","","","",device_id,"unknown",vid,pid,"","connected"))
            if vid == "0E8D" and pid in {"2000", "0003", "2001"}:
                found.append(Device("mtk-preloader", "MediaTek preloader", "", "MediaTek", "", device_id, "unknown", vid, pid, _com_port(name), "preloader"))
            if "9008" in name or (vid == "05C6" and pid == "9008"):
                found.append(Device("edl", "Qualcomm HS-USB QDLoader 9008", "", "Qualcomm", "", device_id, "unknown", vid or "05C6", pid or "9008", _com_port(name), "qdloader"))
    except Exception:
        return found
    return found


def _vid_pid(device_id: str) -> tuple[str, str]:
    upper = device_id.upper()
    vid = upper.split("VID_")[1][:4] if "VID_" in upper else ""
    pid = upper.split("PID_")[1][:4] if "PID_" in upper else ""
    return vid, pid


def _com_port(name: str) -> str:
    if "(COM" not in name:
        return ""
    number = name.split("(COM", 1)[1].split(")", 1)[0]
    return f"COM{number}"


def collect_raw() -> RawTools:
    _adb_code, adb_text = run_cmd(["pnputil", "/enum-drivers"]) if os.name == "nt" else (1, "pnputil requires Windows")
    _dq_code, dq_text = run_cmd(["driverquery", "/v", "/fo", "csv"]) if os.name == "nt" else (1, "")
    return RawTools(
        adb_path=shutil.which("adb") or "",
        fastboot_path=shutil.which("fastboot") or "",
        adb_text="",
        fastboot_text="",
        pnputil_text=adb_text,
        driverquery_text=dq_text,
        driver_inventory_available=os.name == "nt" and _adb_code == 0,
    )


CATALOG = {
    "adb": ("ADB Driver", "11.0"),
    "fastboot": ("Fastboot Driver", "11.0"),
    "mtk-vcom": ("MTK VCOM Drivers", "3.0.1632.0"),
    "mtk-preloader": ("MediaTek Preloader", "1.0.30"),
    "qualcomm": ("Qualcomm HS-USB QDLoader", "2.2.6.0"),
    "samsung": ("Samsung USB Driver", "1.7.61.0"),
    "usbdk": ("UsbDk", "1.0.22"),
}

KEYWORDS = {
    "adb": ("android adb", "adb interface", "android composite adb"),
    "fastboot": ("bootloader interface", "android bootloader"),
    "mtk-vcom": ("mediatek usb port", "mediatek vcom"),
    "mtk-preloader": ("preloader usb", "mediatek preloader"),
    "qualcomm": ("qdloader", "qualcomm hs-usb"),
    "samsung": ("samsung mobile usb", "samsung android"),
    "usbdk": ("usbdk",),
}

# pnputil /enum-drivers prints the original INF name, not the device string.
INF_MARKERS = {
    "mtk-vcom": ("usbvcom.inf",),
    "mtk-preloader": ("usb2ser_win7.inf",),
    "qualcomm": ("qcusbser.inf",),
    "samsung": ("ssudbus.inf", "ssudadb.inf"),
    "adb": ("android_winusb.inf",),
    "fastboot": ("android_winusb.inf",),
    "usbdk": ("usbdk.sys", "usbdk.inf"),
}


def classify_drivers(pnputil_text: str, driverquery_text: str) -> list[Driver]:
    blob = f"{pnputil_text}\n{driverquery_text}".lower()
    drivers: list[Driver] = []
    for driver_id, (name, version) in CATALOG.items():
        marker = next((item for item in INF_MARKERS.get(driver_id, ()) if item in blob), "")
        present = bool(marker) or any(keyword in blob for keyword in KEYWORDS[driver_id])
        generic = (
            driver_id == "mtk-preloader"
            and not marker
            and "usbser" in blob
            and "preloader" in blob
        )
        drivers.append(
            Driver(
                id=driver_id,
                name=name,
                version=version if present and not generic else ("—" if not present else "inbox"),
                provider="ADHA Local" if marker else ("Detected" if present else "—"),
                date="—",
                signature="invalid" if generic else ("signed" if present else "na"),
                status="conflict" if generic else ("installed" if present else "missing"),
                inf=marker or "—",
                binding="USB Serial Device (usbser.sys)" if generic else (name if present else "Not present"),
            )
        )
    return drivers


def scan_station() -> tuple[Station, str]:
    if os.name != "nt":
        note = "Scanned ADB, Fastboot and Linux USB sysfs descriptors."
    else:
        note = "Scanned pnputil, driverquery, and WMI."
    raw = collect_raw()
    extra = _extra_adb(raw.driverquery_text + raw.pnputil_text)
    drivers = classify_drivers(raw.pnputil_text, raw.driverquery_text)
    if sys.platform.startswith("linux"):
        drivers = [d for d in drivers if d.id in {"adb", "fastboot"}]
    _mark_platform_tools(drivers)
    connection_checks: dict[str, str] = {}
    if os.name == "nt":
        connection_checks["drivers"] = "ok" if raw.driver_inventory_available else "unknown"
    station = Station(
        drivers=drivers,
        extra_adb=extra,
        unsigned_extras=[],
        devices=device_probe(connection_checks=connection_checks),
        env=environment_probe(),
        connection_checks=connection_checks,
    )
    return station, note


def _mark_platform_tools(drivers: list[Driver]) -> None:
    if os.name == "nt":
        return
    from adha_pro.installers.packages import bundle_dir

    bundled = bundle_dir() / "platform-tools"
    for driver_id, binary in (("adb", "adb"), ("fastboot", "fastboot")):
        found = shutil.which(binary)
        if not found and (bundled / binary).is_file():
            found = str(bundled / binary)
        if not found:
            continue
        for driver in drivers:
            if driver.id != driver_id or driver.status == "installed":
                continue
            driver.status = "installed"
            driver.provider = "platform-tools"
            driver.signature = "na"
            code, output = run_cmd([found, "version" if binary == "adb" else "--version"])
            driver.status = "installed" if code == 0 else "conflict"
            driver.version = _version_token(output) if code == 0 else "—"
            driver.binding = found
            driver.inf = "udev"


def _extra_adb(blob: str) -> list[str]:
    names: list[str] = []
    lowered = blob.lower()
    if "clockworkmod" in lowered:
        names.append("ClockworkMod Android Interface")
    if "samsung" in lowered and "adb" in lowered and "android adb interface" in lowered:
        names.append("Samsung Android ADB Interface")
    return names
