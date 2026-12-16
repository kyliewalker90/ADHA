"""Offline trial restore into disposable scratch storage; return only counts."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import shutil
import tempfile

from . import encrypted_backup, recovery
from .storage import FOLDERS


@dataclass(frozen=True)
class Receipt:
    files: int
    bytes: int


def _check_cancel(cancelled):
    if cancelled():
        raise InterruptedError("Restore rehearsal cancelled.")


def _inspect_file(path, cancelled):
    sha = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while True:
            _check_cancel(cancelled)
            block = stream.read(encrypted_backup.CHUNK)
            if not block:
                return size, sha.hexdigest()
            size += len(block)
            sha.update(block)


def rehearse(archive, password, *, folders=FOLDERS, scratch_parent=None,
             cancelled=lambda: False, bytes_progress=lambda done, total: None,
             phase=lambda text: None):
    """Use the actual encrypted restore path, then independently check every saved file.

    The caller must warn that plaintext is written temporarily. Filesystem removal
    is not secure erasure, and an unexpected process exit may leave scratch data.
    """
    archive = Path(archive)
    folders = tuple(folders)
    if not folders or not set(folders).issubset(FOLDERS):
        raise ValueError("Select at least one supported backup folder.")
    _check_cancel(cancelled)
    phase("Authenticating backup")
    plan = recovery.preview(archive, password, folders=folders, cancelled=cancelled,
                            bytes_progress=bytes_progress)
    selected = {row.path: (row.size, row.checksum) for row in plan.entries}
    total_bytes = sum(size for size, _ in selected.values())
    _check_cancel(cancelled)
    if not selected:
        return Receipt(0, 0)
    parent = Path(scratch_parent if scratch_parent is not None else tempfile.gettempdir())
    if shutil.disk_usage(parent).free < total_bytes:
        raise OSError("Not enough free space for the temporary restore.")
    scratch = tempfile.TemporaryDirectory(prefix="adha-rehearsal-", dir=parent)
    destination = Path(scratch.name)
    try:
        _check_cancel(cancelled)
        phase("Restoring into temporary storage")
        copied, skipped = encrypted_backup.restore(
            archive, destination, password, folders=folders, selected=selected,
            cancelled=cancelled, bytes_progress=bytes_progress,
        )
        if copied != len(selected) or skipped:
            raise OSError("The rehearsal did not restore the expected file count.")
        phase("Checking restored file checksums")
        for relative, signature in selected.items():
            _check_cancel(cancelled)
            if _inspect_file(destination / relative, cancelled) != signature:
                raise OSError("A temporary file did not match its backup checksum.")
        _check_cancel(cancelled)
    finally:
        try:
            scratch.cleanup()
        except OSError as exc:
            raise OSError(
                f"Could not remove the temporary rehearsal folder. "
                f"It may contain plaintext. Check {destination}"
            ) from exc
    return Receipt(len(selected), total_bytes)
