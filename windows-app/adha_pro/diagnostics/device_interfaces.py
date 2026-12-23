"""Selected-device interface mapping for Windows USB and Android transports."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from adha_pro.core.models import Device, Station


@dataclass(frozen=True)
class InterfaceFinding:
    interface: str
    identity: str
    observed: str
    binding: str = "unknown"
    provider: str = "unknown"
    signing: str = "unknown"
    problem_code: int | None = None
    serial_key: str = ""

    def support_dict(self) -> dict:
        return {
            "interface": self.interface,
            "identity": self.identity,
            "observed": self.observed,
            "binding": self.binding,
            "provider": self.provider,
            "signing": self.signing,
            "problem_code": self.problem_code,
        }


def map_interfaces(station: Station, problem_rows: Iterable[object] | None = None) -> tuple[InterfaceFinding, ...]:
    """Map separate devices by opaque internal identity; exports omit serials."""
    findings = []
    problems = {}
    for row in problem_rows or ():
        interface = getattr(row, "interface", "")
        code = getattr(row, "code", None)
        if isinstance(interface, str) and isinstance(code, int):
            problems[interface.casefold()] = code
    for device in station.devices:
        mode = (device.mode or "").casefold()
        serial = (device.serial or "").strip()
        identity = serial if serial and serial.casefold() not in {"", "unknown", "none", "n/a"} else "unidentified"
        if mode == "adb":
            interface, observed = "ADB", device.state or "unknown"
        elif mode == "fastboot":
            interface, observed = "Fastboot", device.state or "unknown"
        elif mode in {"mtp", "ptp"}:
            interface, observed = "MTP/file transfer", "visible"
        elif mode in {"edl", "qdloader", "mtk-preloader"}:
            interface, observed = "Service interface", mode
        elif mode == "usb":
            interface, observed = "USB", "visible"
        else:
            interface, observed = "Unknown", mode or "unknown"
        code = problems.get(interface.casefold())
        findings.append(InterfaceFinding(
            interface, identity, observed, problem_code=code, serial_key=identity.casefold(),
        ))
    return tuple(findings)


def format_interface_map(findings: tuple[InterfaceFinding, ...]) -> str:
    if not findings:
        return "No interfaces were reported by the latest scan."
    lines = []
    for index, item in enumerate(findings, 1):
        identity = "unidentified device" if item.identity == "unidentified" else f"device {index}"
        code = str(item.problem_code) if item.problem_code is not None else "unknown"
        lines.append(
            f"{identity}: {item.interface} · observed {item.observed} · "
            f"binding {item.binding} · provider {item.provider} · "
            f"signing {item.signing} · problem code {code}"
        )
    return "\n".join(lines)
