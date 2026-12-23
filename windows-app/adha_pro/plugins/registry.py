"""Offline manifest verification and dispatch to explicitly wired host adapters."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import hmac
from pathlib import Path
import re
import stat

from adha_pro.plugins.contracts import (
    CATEGORY_INTERFACES,
    MAX_MANIFEST_BYTES,
    MAX_PAYLOAD_BYTES,
    _PLUGIN_ID,
    PluginError,
    PluginManifest,
)

_SHA256 = re.compile(r"[0-9a-f]{64}", re.ASCII)


@dataclass(frozen=True)
class RegisteredPlugin:
    manifest: PluginManifest
    adapter: object


def read_manifest(path: str | Path) -> PluginManifest:
    """Read a bounded local manifest; never follows symlinks or uses the network."""
    manifest_path = Path(path)
    try:
        metadata = manifest_path.lstat()
    except OSError as exc:
        raise PluginError("Plugin manifest could not be inspected.") from exc
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise PluginError("Plugin manifest must be a regular, non-symlink file.")
    if metadata.st_size > MAX_MANIFEST_BYTES:
        raise PluginError("Plugin manifest exceeds the size limit.")
    try:
        raw = manifest_path.read_bytes()
    except OSError as exc:
        raise PluginError("Plugin manifest could not be read.") from exc
    if len(raw) > MAX_MANIFEST_BYTES:
        raise PluginError("Plugin manifest exceeds the size limit.")
    return PluginManifest.from_json(raw)


class PluginRegistry:
    """Verify pinned declarative packages and bind them to ADHA-owned adapters.

    `host_adapters` must be constructed by ADHA code. Package files are never
    imported, evaluated, or executed by this registry.
    """

    def __init__(
        self,
        trusted_digests: Mapping[str, str],
        host_adapters: Mapping[str, object],
    ) -> None:
        self._trusted_digests = dict(trusted_digests)
        self._host_adapters = dict(host_adapters)
        self._registered: dict[str, RegisteredPlugin] = {}
        for plugin_id, digest in self._trusted_digests.items():
            if not isinstance(plugin_id, str) or not _PLUGIN_ID.fullmatch(plugin_id):
                raise PluginError("Local trusted plugin IDs must be valid stable identifiers.")
            if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                raise PluginError("Local trusted manifest digests must be lowercase SHA-256.")

    def register(self, manifest: PluginManifest, payload: bytes) -> RegisteredPlugin:
        if not isinstance(manifest, PluginManifest):
            raise PluginError("A validated plugin manifest is required.")
        if not isinstance(payload, bytes) or len(payload) > MAX_PAYLOAD_BYTES:
            raise PluginError("Plugin payload must be bounded bytes.")
        expected_digest = self._trusted_digests.get(manifest.plugin_id)
        if expected_digest is None or not hmac.compare_digest(expected_digest, manifest.digest):
            raise PluginError("Plugin manifest is not in the local trusted allowlist.")
        actual_payload_digest = hashlib.sha256(payload).hexdigest()
        if not hmac.compare_digest(actual_payload_digest, manifest.payload_sha256):
            raise PluginError("Plugin payload integrity check failed.")
        adapter = self._host_adapters.get(manifest.plugin_id)
        interface = CATEGORY_INTERFACES[manifest.category]
        if adapter is None or not isinstance(adapter, interface):
            raise PluginError("No compatible ADHA host adapter is registered for this plugin.")
        if manifest.plugin_id in self._registered:
            raise PluginError("Plugin is already registered.")
        registered = RegisteredPlugin(manifest, adapter)
        self._registered[manifest.plugin_id] = registered
        return registered

    def get(self, plugin_id: str) -> RegisteredPlugin:
        try:
            return self._registered[plugin_id]
        except KeyError as exc:
            raise PluginError("Plugin is not registered in this session.") from exc

    def invoke(self, plugin_id: str, operation: str, *args, **kwargs):
        """Dispatch only operations declared by a trusted manifest."""
        registered = self.get(plugin_id)
        if not isinstance(operation, str) or operation not in registered.manifest.operations:
            raise PluginError("Plugin operation is not declared by its trusted manifest.")
        method_name = operation
        if registered.manifest.category.value == "vendor_device_provider":
            method_name = {
                "enumerate": "enumerate_devices",
                "inspect": "inspect_device",
            }.get(operation, operation)
        method = getattr(registered.adapter, method_name, None)
        if not callable(method):
            raise PluginError("Plugin operation has no compatible host adapter.")
        return method(*args, **kwargs)

    def list_registered(self) -> tuple[PluginManifest, ...]:
        return tuple(
            self._registered[plugin_id].manifest
            for plugin_id in sorted(self._registered)
        )
