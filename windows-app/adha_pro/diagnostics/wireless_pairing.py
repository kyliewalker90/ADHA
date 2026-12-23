"""Explicit Android 11+ wireless-debugging pairing without code retention."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from adha_pro.diagnostics.probes import run_cmd
from adha_pro.diagnostics.tool_selection import resolve_tool

_HOST = re.compile(r"[A-Za-z0-9.-]{1,253}", re.ASCII)
_PAIR_CODE = re.compile(r"[0-9]{6}", re.ASCII)
_MAX_FILE = 64 * 1024
_MAX_ENDPOINTS = 100


class WirelessPairingError(ValueError):
    pass


class WirelessIdentityChanged(WirelessPairingError):
    """Endpoint's observed device identity differs from explicit local trust."""


@dataclass(frozen=True)
class PairedEndpoint:
    pairing_endpoint: str
    connection_endpoint: str
    paired_at: str
    trusted_identity: str | None
    connected: bool


def normalize_endpoint(value: str) -> str:
    if not isinstance(value, str) or not value.isascii():
        raise WirelessPairingError("Enter an explicit host and port shown by Android Wireless debugging.")
    text = value.strip()
    host = ""
    port_text = ""
    if text.startswith("["):
        match = re.fullmatch(r"\[([0-9A-Fa-f:.]+)\]:(\d{1,5})", text)
        if not match:
            raise WirelessPairingError("IPv6 endpoints must use [address]:port format.")
        try:
            host = f"[{ipaddress.IPv6Address(match.group(1)).compressed}]"
        except ipaddress.AddressValueError as exc:
            raise WirelessPairingError("The IPv6 endpoint is invalid.") from exc
        port_text = match.group(2)
    else:
        if text.count(":") != 1:
            raise WirelessPairingError("Enter one explicit host:port endpoint; do not scan networks.")
        host, port_text = text.rsplit(":", 1)
        if not _HOST.fullmatch(host) or host.startswith(".") or host.endswith("."):
            try:
                host = str(ipaddress.IPv4Address(host))
            except ipaddress.AddressValueError as exc:
                raise WirelessPairingError("The endpoint host is invalid.") from exc
    if not port_text.isdecimal() or not 1 <= int(port_text) <= 65535:
        raise WirelessPairingError("Endpoint port must be between 1 and 65535.")
    return f"{host}:{int(port_text)}"


class WirelessPairingManager:
    def __init__(self, path: str | Path, *, runner=run_cmd, resolver=resolve_tool):
        self.path = Path(path)
        self.runner = runner
        self.resolver = resolver
        self._endpoints = self._load()

    def _load(self) -> dict[str, PairedEndpoint]:
        try:
            info = self.path.lstat()
        except FileNotFoundError:
            return {}
        except OSError as exc:
            raise WirelessPairingError("Saved wireless endpoint state is unavailable.") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_FILE:
            raise WirelessPairingError("Saved wireless endpoint state is not a safe regular file.")
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or set(data) != {"schema", "endpoints"} or data["schema"] != 1:
                raise ValueError
            rows = data["endpoints"]
            if not isinstance(rows, list) or len(rows) > _MAX_ENDPOINTS:
                raise ValueError
            endpoints = {}
            for row in rows:
                if not isinstance(row, dict) or set(row) != {
                    "pairing_endpoint", "connection_endpoint", "paired_at",
                    "trusted_identity", "connected",
                }:
                    raise ValueError
                pairing = normalize_endpoint(row["pairing_endpoint"])
                connection = normalize_endpoint(row["connection_endpoint"])
                identity = row["trusted_identity"]
                if identity is not None and not re.fullmatch(r"[0-9a-f]{64}", identity):
                    raise ValueError
                if not isinstance(row["paired_at"], str) or type(row["connected"]) is not bool:
                    raise ValueError
                endpoints[connection] = PairedEndpoint(
                    pairing, connection, row["paired_at"], identity, row["connected"]
                )
            return endpoints
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise WirelessPairingError("Saved wireless endpoint state is invalid; it was not changed.") from exc

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        document = {
            "schema": 1,
            "endpoints": [
                {
                    "pairing_endpoint": item.pairing_endpoint,
                    "connection_endpoint": item.connection_endpoint,
                    "paired_at": item.paired_at,
                    "trusted_identity": item.trusted_identity,
                    "connected": item.connected,
                }
                for item in self.list()
            ],
        }
        fd, name = tempfile.mkstemp(prefix=".wireless-", suffix=".json", dir=self.path.parent)
        temp = Path(name)
        try:
            if os.name != "nt":
                os.chmod(temp, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(document, stream, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            if self.path.is_symlink():
                raise WirelessPairingError("Saved wireless endpoint state must not be a symbolic link.")
            os.replace(temp, self.path)
        finally:
            temp.unlink(missing_ok=True)

    def list(self) -> tuple[PairedEndpoint, ...]:
        return tuple(self._endpoints[key] for key in sorted(self._endpoints))

    def pair(self, pairing_endpoint: str, pairing_code: str, connection_endpoint: str):
        pairing = normalize_endpoint(pairing_endpoint)
        connection = normalize_endpoint(connection_endpoint)
        if not isinstance(pairing_code, str) or not _PAIR_CODE.fullmatch(pairing_code):
            raise WirelessPairingError("Enter the current six-digit code shown in Android Wireless debugging.")
        if connection not in self._endpoints and len(self._endpoints) >= _MAX_ENDPOINTS:
            raise WirelessPairingError("The local trusted endpoint list is full; review and remove an endpoint.")
        binary, note = self.resolver("adb")
        if binary is None:
            raise WirelessPairingError(note)
        code, _output = self.runner(
            [str(binary), "pair", pairing, pairing_code], timeout=30
        )
        if code:
            raise WirelessPairingError(
                "Pairing failed. Check the on-device pairing screen, current code, and local network."
            )
        from datetime import datetime, timezone

        old = self._endpoints.get(connection)
        self._endpoints[connection] = PairedEndpoint(
            pairing, connection,
            old.paired_at if old else datetime.now(timezone.utc).isoformat(timespec="seconds"),
            old.trusted_identity if old else None,
            False,
        )
        self._save()
        return "Paired. The code was used only for this request and was not saved."

    def connect(self, endpoint: str, *, confirm_identity_change: bool = False):
        connection = normalize_endpoint(endpoint)
        previous = self._endpoints.get(connection)
        if previous is None:
            raise WirelessPairingError("Pair this explicit endpoint before connecting.")
        binary, note = self.resolver("adb")
        if binary is None:
            raise WirelessPairingError(note)
        status, _output = self.runner([str(binary), "connect", connection], timeout=20)
        if status:
            raise WirelessPairingError("ADB could not connect to this endpoint. Verify the address and pairing state.")
        status, identity_text = self.runner(
            [str(binary), "-s", connection, "shell", "getprop", "ro.serialno"], timeout=10
        )
        identity = identity_text.strip() if status == 0 else ""
        if not identity or identity.casefold() in {"unknown", "none", "n/a"}:
            self.runner([str(binary), "disconnect", connection], timeout=10)
            raise WirelessPairingError("Connected endpoint identity is unavailable; the endpoint was disconnected.")
        identity_digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        if previous.trusted_identity and previous.trusted_identity != identity_digest and not confirm_identity_change:
            self.runner([str(binary), "disconnect", connection], timeout=10)
            raise WirelessIdentityChanged(
                "This endpoint now identifies a different device. It was disconnected; review and explicitly confirm before reconnecting."
            )
        self._endpoints[connection] = PairedEndpoint(
            previous.pairing_endpoint, connection, previous.paired_at, identity_digest, True
        )
        self._save()
        return "Connected to the explicitly selected endpoint; device identity is locally verified."

    def disconnect(self, endpoint: str):
        connection = normalize_endpoint(endpoint)
        if connection not in self._endpoints:
            raise WirelessPairingError("The endpoint is not in the local paired list.")
        binary, note = self.resolver("adb")
        if binary is None:
            raise WirelessPairingError(note)
        status, _output = self.runner([str(binary), "disconnect", connection], timeout=15)
        if status:
            raise WirelessPairingError("ADB did not confirm disconnect for the selected endpoint.")
        previous = self._endpoints[connection]
        self._endpoints[connection] = PairedEndpoint(
            previous.pairing_endpoint, connection, previous.paired_at,
            previous.trusted_identity, False,
        )
        self._save()
        return "Disconnected the selected endpoint. Android-side pairing remains until revoked on the device."

    def forget(self, endpoint: str):
        connection = normalize_endpoint(endpoint)
        if connection not in self._endpoints:
            raise WirelessPairingError("The endpoint is not in the local paired list.")
        self._endpoints.pop(connection)
        self._save()
