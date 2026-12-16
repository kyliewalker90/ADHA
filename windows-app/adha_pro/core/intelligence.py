from __future__ import annotations

from adha_pro.core.models import Advice, Station
from adha_pro.core.score import _driver, evaluate


def mtk_ready(station: Station) -> list[tuple[str, bool, str]]:
    pre = _driver(station, "mtk-preloader")
    vcom = _driver(station, "mtk-vcom")
    usbdk = _driver(station, "usbdk")
    env = station.env
    if env.os_name.startswith("Linux"):
        devices = [d for d in station.devices if d.mode == "mtk-preloader"]
        return [
            ("Python installed", env.python_installed, env.python_version),
            ("libusb backend", env.libusb_ok, "Available" if env.libusb_ok else "Unavailable"),
            ("MediaTek USB access", any(d.state == "accessible" for d in devices), "Connect an accessible MediaTek service device"),
        ]
    return [
        ("Python installed", env.python_installed, env.python_version or "Missing"),
        ("Python on PATH", env.python_installed and env.python_on_path, "PATH" if env.python_on_path else "Not on PATH"),
        ("UsbDk installed", bool(usbdk and usbdk.status == "installed"), usbdk.status if usbdk else "missing"),
        ("UsbDk service", env.usbdk_service == "running", env.usbdk_service),
        ("Preloader driver", bool(pre and pre.status == "installed" and pre.signature == "signed"), pre.binding if pre else "missing"),
        ("VCOM driver", bool(vcom and vcom.status == "installed"), vcom.binding if vcom else "missing"),
        ("libusb backend", env.libusb_ok, "Compatible" if env.libusb_ok else "Unavailable"),
    ]


def analyze(station: Station) -> list[Advice]:
    if station.env.os_name.startswith("Linux"):
        return [Advice("Linux USB readiness", ["USB access and tool availability are checked; firmware compatibility is not verified."], ["Check USB permissions, reconnect the device, and verify its mode before servicing."])]
    result = evaluate(station)
    advice: list[Advice] = []
    pre = _driver(station, "mtk-preloader")
    mtk_device = any(device.mode == "mtk-preloader" for device in station.devices)
    checks = mtk_ready(station)
    if mtk_device and not all(ok for _, ok, _ in checks):
        causes: list[str] = []
        if pre and (pre.status == "conflict" or "usbser" in pre.binding.lower()):
            causes.append("Windows assigned the preloader (VID 0E8D PID 2000) to a generic inbox driver.")
        if pre and pre.signature in {"unsigned", "invalid"}:
            causes.append("The MediaTek INF signature was rejected while enforcement is on.")
        if not station.env.libusb_ok or station.env.usbdk_service != "running":
            causes.append("UsbDk is missing or stopped, so MTKClient cannot claim the interface.")
        if not station.env.python_on_path:
            causes.append("Python is missing from PATH for this process.")
        if not station.env.is_admin:
            causes.append("The session is not elevated.")
        if not causes:
            causes.append("The phone is not in the short preloader window.")
        advice.append(
            Advice(
                problem="MTKClient cannot detect device.",
                likely_causes=causes,
                steps=[
                    "Install the signed MediaTek preloader package and confirm the port name.",
                    "Install UsbDk and start its service.",
                    "Put Python 3.12 on PATH, power the phone off, hold Volume Down, and reconnect.",
                ],
                fix_id="fix-preloader",
            )
        )
    if any(item.id == "multi-adb" for item in result.conflicts):
        advice.append(
            Advice(
                problem="More than one ADB interface was found in the driver inventory.",
                likely_causes=["This alone does not identify an authorization or connection failure."],
                steps=["Use Connection Doctor to check the current target and authorization before changing a driver."],
                fix_id="fix-duplicate-adb",
            )
        )
    if any(device.mode == "edl" for device in station.devices):
        advice.append(
            Advice(
                problem="QFIL cannot open the QDLoader port.",
                likely_causes=["HS-USB QDLoader 9008 is bound to a generic USB serial driver."],
                steps=["Install the Qualcomm QDLoader package from the driver repository and rescan."],
                fix_id="fix-qdloader",
            )
        )
    if not advice:
        advice.append(
            Advice(
                problem="Few host issues detected." if result.score >= 90 else "Review the host warnings before continuing.",
                likely_causes=["See the score factors for the exact gaps."],
                steps=["Verify your target in Connection Doctor. A host score does not validate firmware or flashing safety."],
            )
        )
    return advice
