from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Driver:
    id: str
    name: str
    version: str
    provider: str
    date: str
    signature: str
    status: str
    inf: str
    binding: str


@dataclass
class Device:
    mode: str
    name: str
    model: str
    manufacturer: str
    android_version: str
    serial: str
    bootloader: str
    vid: str
    pid: str
    com_port: str
    state: str = ""


@dataclass
class Environment:
    python_installed: bool = False
    python_version: str = ""
    python_on_path: bool = False
    java_installed: bool = False
    java_version: str = ""
    platform_tools_installed: bool = False
    platform_tools_version: str = ""
    platform_tools_on_path: bool = False
    adb_responds: bool = False
    fastboot_responds: bool = False
    is_admin: bool = False
    signature_enforcement: bool = True
    usbdk_service: str = "missing"
    libusb_ok: bool = False
    os_name: str = ""
    build: str = ""
    cpu: str = ""
    ram_gb: int = 0
    computer_name: str = ""


@dataclass
class Station:
    drivers: list[Driver] = field(default_factory=list)
    extra_adb: list[str] = field(default_factory=list)
    unsigned_extras: list[str] = field(default_factory=list)
    devices: list[Device] = field(default_factory=list)
    env: Environment = field(default_factory=Environment)
    connection_checks: dict[str, str] = field(default_factory=dict)


@dataclass
class Conflict:
    id: str
    severity: str
    title: str
    detail: str
    fix_id: str


@dataclass
class Advice:
    problem: str
    likely_causes: list[str]
    steps: list[str]
    fix_id: str = ""


@dataclass
class Evaluation:
    score: int
    label: str
    factors: list[tuple[str, int]]
    conflicts: list[Conflict]
    advice: list[Advice]
