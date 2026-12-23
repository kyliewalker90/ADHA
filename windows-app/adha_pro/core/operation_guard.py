"""In-process coordination for ADHA device operations and disruptive controls."""
from __future__ import annotations

from contextlib import AbstractContextManager
from threading import RLock
import secrets


class OperationBusy(RuntimeError):
    """A conflicting local ADHA operation is active."""


class OperationLease(AbstractContextManager):
    def __init__(self, owner: OperationTracker, token: str):
        self._owner = owner
        self._token = token
        self._released = False

    def release(self):
        if not self._released:
            self._owner._release(self._token)
            self._released = True

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()
        return False


class OperationTracker:
    """Prevent host-wide ADB controls from racing ADHA device work."""

    def __init__(self):
        self._lock = RLock()
        self._active: dict[str, tuple[str, bool]] = {}

    def begin(self, name: str, *, exclusive: bool = False) -> OperationLease:
        if not name or not isinstance(name, str):
            raise ValueError("An operation name is required.")
        with self._lock:
            if exclusive and self._active:
                raise OperationBusy("Wait for active ADHA operations before changing the ADB server.")
            if any(is_exclusive for _, is_exclusive in self._active.values()):
                raise OperationBusy("An ADB server control is already running.")
            token = secrets.token_hex(12)
            self._active[token] = (name, exclusive)
            return OperationLease(self, token)

    def _release(self, token: str):
        with self._lock:
            self._active.pop(token, None)

    @property
    def active(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(name for name, _ in self._active.values())

    @property
    def busy(self) -> bool:
        with self._lock:
            return bool(self._active)
