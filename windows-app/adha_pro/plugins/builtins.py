"""ADHA-owned adapters that connect the six plugin contracts to native features."""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
import re

from adha_pro.core.models import Station
from adha_pro.diagnostics.connection_doctor import diagnose
from adha_pro.diagnostics.tool_selection import resolve_tool
from adha_pro.diagnostics.toolchain import inspect_toolchain
from adha_pro.plugins.contracts import (
    BenchObservation,
    DeviceObservation,
    HardwareObservation,
    PluginCategory,
    PluginError,
    PluginManifest,
    ToolchainRecord,
)
from adha_pro.plugins.registry import PluginRegistry

_FIELDS = re.compile(r"[a-z][a-z0-9_.-]{0,63}", re.ASCII)


class _VendorDevices:
    def __init__(self, app):
        self.app = app

    def enumerate_devices(self):
        return tuple(
            DeviceObservation(
                device.serial or "unidentified",
                device.mode,
                device.name,
            )
            for device in self.app.station.devices
        )

    def inspect_device(self, device_id):
        matches = [
            item for item in self.enumerate_devices()
            if item.device_id == device_id
        ]
        if len(matches) != 1:
            raise ValueError("The selected device is unavailable or ambiguous.")
        return matches[0]


class _EvidenceJson:
    def parse(self, content: bytes, format_version: int):
        if format_version != 1 or not isinstance(content, bytes) or len(content) > 4 * 1024 * 1024:
            raise PluginError("Unsupported or oversized evidence format.")
        try:
            value = json.loads(content.decode("utf-8"), object_pairs_hook=self._unique)
        except (UnicodeError, json.JSONDecodeError, PluginError) as exc:
            raise PluginError("Evidence must be valid, unambiguous UTF-8 JSON.") from exc
        if not isinstance(value, dict) or any(
            not isinstance(key, str) or not _FIELDS.fullmatch(key)
            or not isinstance(item, str) or len(item) > 10000
            for key, item in value.items()
        ):
            raise PluginError("Evidence fields must be bounded named text values.")
        return value

    def serialize(self, fields: Mapping[str, str], format_version: int):
        if format_version != 1:
            raise PluginError("Unsupported evidence format version.")
        value = dict(fields)
        if any(
            not isinstance(key, str) or not _FIELDS.fullmatch(key)
            or not isinstance(item, str) or len(item) > 10000
            for key, item in value.items()
        ):
            raise PluginError("Evidence fields must be bounded named text values.")
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > 4 * 1024 * 1024:
            raise PluginError("Evidence payload exceeds the size limit.")
        return encoded

    @staticmethod
    def _unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise PluginError("Duplicate evidence field.")
            result[key] = value
        return result


class _DiagnosticRules:
    def evaluate(self, evidence: Mapping[str, object], format_version: int):
        if format_version not in {1, 2}:
            raise ValueError("Unsupported diagnostic evidence version.")
        station = evidence.get("station")
        workflow = evidence.get("workflow")
        if not isinstance(station, Station) or workflow not in {"adb", "fastboot", "files"}:
            raise ValueError("Diagnostic evaluation requires a fresh native station and workflow.")
        finding = diagnose(station, workflow=workflow)
        return ({
            "workflow": workflow,
            "state": "ready" if finding.ready else "blocked",
            "title": finding.title,
            "evidence": " | ".join(finding.evidence)[:2000],
            "next_steps": " | ".join(finding.next_steps)[:2000],
        },)


class _BenchOperations:
    def __init__(self, app):
        self.app = app

    def inspect_connection(self, device_id):
        matches = [item for item in self.app.station.devices if item.serial == device_id]
        if len(matches) != 1:
            return BenchObservation("connection", "unknown", "Selected device is missing or ambiguous.")
        device = matches[0]
        return BenchObservation(
            "connection", device.state or "unknown",
            f"{device.mode}: {device.name}",
        )

    def record_marker(self, case_id, marker):
        if not isinstance(case_id, str) or not re.fullmatch(r"[a-f0-9]{16}", case_id):
            raise ValueError("A local repair case is required.")
        if not isinstance(marker, str) or not marker.strip() or len(marker) > 500:
            raise ValueError("A bounded technician marker is required.")
        from adha_pro.core.casebook import Casebook

        book = Casebook(self.app.services.data_dir / "repair-cases")
        case = book.load(case_id)
        book.update(case, notes=(*case.notes, marker.strip()))


class _ToolchainProvider:
    def __init__(self, app):
        self.app = app

    def inspect(self):
        managed = self.app.services.tools_dir / "platform-tools"
        bundled = self.app.services.tools_dir.parent / "platform-tools"
        inventory = inspect_toolchain(
            managed if managed.is_dir() else None,
            bundled_platform_tools=bundled if bundled.is_dir() else None,
        )
        return tuple(
            ToolchainRecord(
                tool.name,
                str(tool.effective.path) if tool.effective else "",
                tool.effective.package_revision if tool.effective else None,
            )
            for tool in inventory.tools
        )

    def resolve(self, name):
        path, _note = resolve_tool(
            name,
            platform_tools=self.app.services.tools_dir / "platform-tools",
            bundled_platform_tools=self.app.services.tools_dir.parent / "platform-tools",
        )
        return None if path is None else ToolchainRecord(name, str(path), None)


class _HardwareCheckup:
    def record_observation(self, check_id, outcome, notes):
        allowed = {"pass", "fail", "skipped", "not_supported"}
        if outcome not in allowed:
            raise ValueError("Choose a supported manual checkup outcome.")
        if not isinstance(check_id, str) or not re.fullmatch(r"[a-z0-9_.-]{1,64}", check_id):
            raise ValueError("Checkup identifier is invalid.")
        if not isinstance(notes, str) or len(notes) > 2000:
            raise ValueError("Technician notes exceed the size limit.")
        return HardwareObservation(check_id, outcome, "technician_reported", notes.strip() or None)

    def read_measurement(self, device_id, measurement):
        # No OEM-independent hardware measurement is validated in this release.
        return None


def register_builtins(app) -> PluginRegistry:
    """Register reviewed, ADHA-owned adapters; do not discover external code."""
    definitions = (
        ("adha.vendor-device-provider", PluginCategory.VENDOR_DEVICE_PROVIDER,
         ("enumerate", "inspect"), (), _VendorDevices(app)),
        ("adha.evidence-json", PluginCategory.EVIDENCE_FORMAT,
         ("parse", "serialize"), (1,), _EvidenceJson()),
        ("adha.diagnostic-rules", PluginCategory.DIAGNOSTIC_RULE,
         ("evaluate",), (1, 2), _DiagnosticRules()),
        ("adha.bench-operations", PluginCategory.BENCH_OPERATION,
         ("inspect_connection", "record_marker"), (), _BenchOperations(app)),
        ("adha.toolchain-provider", PluginCategory.TOOLCHAIN_PROVIDER,
         ("inspect", "resolve"), (), _ToolchainProvider(app)),
        ("adha.hardware-checkup", PluginCategory.HARDWARE_CHECKUP,
         ("record_observation", "read_measurement"), (), _HardwareCheckup()),
    )
    manifests = [
        PluginManifest(
            plugin_id=plugin_id,
            category=category,
            version="1.0.0",
            api_version=1,
            operations=operations,
            format_versions=formats,
            payload_sha256=hashlib.sha256(b"").hexdigest(),
        )
        for plugin_id, category, operations, formats, _adapter in definitions
    ]
    registry = PluginRegistry(
        {manifest.plugin_id: manifest.digest for manifest in manifests},
        {plugin_id: adapter for plugin_id, _cat, _ops, _formats, adapter in definitions},
    )
    for manifest in manifests:
        registry.register(manifest, b"")
    return registry
