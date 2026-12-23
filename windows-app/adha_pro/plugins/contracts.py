"""Versioned contracts for ADHA-native plugin categories.

Manifests describe capabilities; they never contain executable code or commands.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import re
from typing import Protocol, runtime_checkable


MANIFEST_SCHEMA_VERSION = 1
PLUGIN_API_VERSION = 1
MAX_MANIFEST_BYTES = 64 * 1024
MAX_PAYLOAD_BYTES = 4 * 1024 * 1024

_PLUGIN_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}", re.ASCII)
_SEMVER = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?", re.ASCII)
_SHA256 = re.compile(r"[0-9a-f]{64}", re.ASCII)


class PluginError(ValueError):
    """A plugin manifest, trust, or host-adapter boundary was rejected."""


class PluginCategory(str, Enum):
    VENDOR_DEVICE_PROVIDER = "vendor_device_provider"
    EVIDENCE_FORMAT = "evidence_format"
    DIAGNOSTIC_RULE = "diagnostic_rule"
    BENCH_OPERATION = "bench_operation"
    TOOLCHAIN_PROVIDER = "toolchain_provider"
    HARDWARE_CHECKUP = "hardware_checkup"


OPERATIONS: Mapping[PluginCategory, frozenset[str]] = {
    PluginCategory.VENDOR_DEVICE_PROVIDER: frozenset({"enumerate", "inspect"}),
    PluginCategory.EVIDENCE_FORMAT: frozenset({"parse", "serialize"}),
    PluginCategory.DIAGNOSTIC_RULE: frozenset({"evaluate"}),
    PluginCategory.BENCH_OPERATION: frozenset({"inspect_connection", "record_marker"}),
    PluginCategory.TOOLCHAIN_PROVIDER: frozenset({"inspect", "resolve"}),
    PluginCategory.HARDWARE_CHECKUP: frozenset({"record_observation", "read_measurement"}),
}
_VERSIONED_FORMATS = frozenset({
    PluginCategory.EVIDENCE_FORMAT,
    PluginCategory.DIAGNOSTIC_RULE,
})


@dataclass(frozen=True)
class PluginManifest:
    plugin_id: str
    category: PluginCategory
    version: str
    api_version: int
    operations: tuple[str, ...]
    payload_sha256: str
    format_versions: tuple[int, ...] = ()
    schema_version: int = MANIFEST_SCHEMA_VERSION

    def __post_init__(self) -> None:
        validate_manifest(self)

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "plugin_id": self.plugin_id,
            "category": self.category.value,
            "version": self.version,
            "api_version": self.api_version,
            "operations": list(self.operations),
            "format_versions": list(self.format_versions),
            "payload_sha256": self.payload_sha256,
        }

    @property
    def digest(self) -> str:
        """Return the digest pinned by the local trust store."""
        encoded = json.dumps(
            self.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("ascii")
        return hashlib.sha256(encoded).hexdigest()

    @classmethod
    def from_json(cls, raw: bytes | str) -> PluginManifest:
        if isinstance(raw, bytes):
            if len(raw) > MAX_MANIFEST_BYTES:
                raise PluginError("Plugin manifest exceeds the size limit.")
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise PluginError("Plugin manifest must be UTF-8.") from exc
        elif isinstance(raw, str):
            if len(raw.encode("utf-8")) > MAX_MANIFEST_BYTES:
                raise PluginError("Plugin manifest exceeds the size limit.")
            text = raw
        else:
            raise PluginError("Plugin manifest must be UTF-8 JSON.")

        try:
            value = json.loads(text, object_pairs_hook=_unique_object)
        except (json.JSONDecodeError, PluginError) as exc:
            raise PluginError("Plugin manifest is not valid, unambiguous JSON.") from exc
        required = {
            "schema_version", "plugin_id", "category", "version", "api_version",
            "operations", "format_versions", "payload_sha256",
        }
        if not isinstance(value, dict) or set(value) != required:
            raise PluginError("Plugin manifest has missing or unsupported fields.")
        if any(type(value[key]) is not int for key in ("schema_version", "api_version")):
            raise PluginError("Plugin schema and API versions must be integers.")
        if not isinstance(value["plugin_id"], str) or not isinstance(value["version"], str):
            raise PluginError("Plugin identity and version must be strings.")
        if not isinstance(value["category"], str) or not isinstance(value["payload_sha256"], str):
            raise PluginError("Plugin category and payload digest must be strings.")
        if not isinstance(value["operations"], list) or not all(
            isinstance(operation, str) for operation in value["operations"]
        ):
            raise PluginError("Plugin operations must be a list of strings.")
        if not isinstance(value["format_versions"], list) or not all(
            type(version) is int for version in value["format_versions"]
        ):
            raise PluginError("Plugin format versions must be a list of integers.")
        try:
            category = PluginCategory(value["category"])
        except ValueError as exc:
            raise PluginError("Plugin category is not supported.") from exc
        return cls(
            schema_version=value["schema_version"],
            plugin_id=value["plugin_id"],
            category=category,
            version=value["version"],
            api_version=value["api_version"],
            operations=tuple(value["operations"]),
            format_versions=tuple(value["format_versions"]),
            payload_sha256=value["payload_sha256"],
        )


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise PluginError("Duplicate manifest field.")
        result[key] = value
    return result


def validate_manifest(manifest: PluginManifest) -> None:
    if type(manifest.schema_version) is not int or manifest.schema_version != MANIFEST_SCHEMA_VERSION:
        raise PluginError("Unsupported plugin manifest schema version.")
    if not isinstance(manifest.plugin_id, str) or not _PLUGIN_ID.fullmatch(manifest.plugin_id):
        raise PluginError("Plugin ID must be a lowercase, stable identifier.")
    if not isinstance(manifest.category, PluginCategory):
        raise PluginError("Plugin category is not supported.")
    if not isinstance(manifest.version, str) or not _SEMVER.fullmatch(manifest.version):
        raise PluginError("Plugin version must use a supported three-part version.")
    if type(manifest.api_version) is not int or manifest.api_version != PLUGIN_API_VERSION:
        raise PluginError("Unsupported plugin API version.")
    if not isinstance(manifest.operations, tuple) or not manifest.operations:
        raise PluginError("Plugin must declare at least one approved operation.")
    if any(not isinstance(item, str) for item in manifest.operations):
        raise PluginError("Plugin operations must be strings.")
    if len(set(manifest.operations)) != len(manifest.operations):
        raise PluginError("Plugin operations must be unique.")
    if not set(manifest.operations) <= OPERATIONS[manifest.category]:
        raise PluginError("Plugin requests an operation outside its category allowlist.")
    if not isinstance(manifest.format_versions, tuple):
        raise PluginError("Plugin format versions must be a tuple.")
    if manifest.category in _VERSIONED_FORMATS:
        if not manifest.format_versions or any(
            type(version) is not int or version < 1 for version in manifest.format_versions
        ):
            raise PluginError("Evidence and diagnostic rules require positive format versions.")
        if len(set(manifest.format_versions)) != len(manifest.format_versions):
            raise PluginError("Plugin format versions must be unique.")
    elif manifest.format_versions:
        raise PluginError("Only evidence and diagnostic-rule plugins declare format versions.")
    if not isinstance(manifest.payload_sha256, str) or not _SHA256.fullmatch(manifest.payload_sha256):
        raise PluginError("Plugin payload must have a lowercase SHA-256 digest.")


@dataclass(frozen=True)
class DeviceObservation:
    device_id: str
    mode: str
    label: str


@dataclass(frozen=True)
class BenchObservation:
    operation_id: str
    status: str
    summary: str


@dataclass(frozen=True)
class ToolchainRecord:
    name: str
    path: str
    version: str | None


@dataclass(frozen=True)
class HardwareObservation:
    check_id: str
    outcome: str
    source: str
    value: str | None = None


@runtime_checkable
class VendorDeviceProvider(Protocol):
    def enumerate_devices(self) -> Sequence[DeviceObservation]: ...

    def inspect_device(self, device_id: str) -> DeviceObservation: ...


@runtime_checkable
class EvidenceFormatPlugin(Protocol):
    def parse(self, content: bytes, format_version: int) -> Mapping[str, str]: ...

    def serialize(self, fields: Mapping[str, str], format_version: int) -> bytes: ...


@runtime_checkable
class DiagnosticRulePlugin(Protocol):
    def evaluate(
        self, evidence: Mapping[str, object], format_version: int
    ) -> Sequence[Mapping[str, str]]: ...


@runtime_checkable
class BenchOperationPlugin(Protocol):
    def inspect_connection(self, device_id: str) -> BenchObservation: ...

    def record_marker(self, case_id: str, marker: str) -> None: ...


@runtime_checkable
class ToolchainProvider(Protocol):
    def inspect(self) -> Sequence[ToolchainRecord]: ...

    def resolve(self, name: str) -> ToolchainRecord | None: ...


@runtime_checkable
class HardwareCheckupPlugin(Protocol):
    def record_observation(
        self, check_id: str, outcome: str, notes: str
    ) -> HardwareObservation: ...

    def read_measurement(
        self, device_id: str, measurement: str
    ) -> HardwareObservation | None: ...


CATEGORY_INTERFACES: Mapping[PluginCategory, type[Protocol]] = {
    PluginCategory.VENDOR_DEVICE_PROVIDER: VendorDeviceProvider,
    PluginCategory.EVIDENCE_FORMAT: EvidenceFormatPlugin,
    PluginCategory.DIAGNOSTIC_RULE: DiagnosticRulePlugin,
    PluginCategory.BENCH_OPERATION: BenchOperationPlugin,
    PluginCategory.TOOLCHAIN_PROVIDER: ToolchainProvider,
    PluginCategory.HARDWARE_CHECKUP: HardwareCheckupPlugin,
}
