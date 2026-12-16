"""Read-only transfer planning and privacy-safe next actions."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import errno
import operator
import os
from pathlib import Path
import shutil


DUPLICATE_TARGET = "Two selected files use the same destination name."
NESTED_TARGET = "A selected destination would need to be both a file and a folder."
ACTIVE_OVERLAP = "The selection overlaps destinations reserved by another queued transfer."
OUTSIDE_DESTINATION = "A selected target is not inside the destination folder."


@dataclass(frozen=True)
class Preflight:
    required_bytes: int
    available_bytes: int | None
    conflicts: tuple[str, ...]

    @property
    def enough_space(self) -> bool | None:
        return (None if self.available_bytes is None
                else self.required_bytes <= self.available_bytes)


@dataclass(frozen=True)
class Failure:
    code: str
    message: str
    next_action: str

    @property
    def note(self) -> str:
        return f"{self.message} {self.next_action}"


def _path(path, base: Path) -> Path:
    item = Path(path)
    if item.anchor and not item.is_absolute():
        raise ValueError("Use a complete destination path.")
    if not item.is_absolute():
        item = base / item
    try:
        return item.resolve(strict=False)
    except (OSError, RuntimeError):
        return Path(os.path.abspath(item))


def _key(path: Path) -> tuple[str, ...]:
    # Removable storage can be case-insensitive even when mounted on Linux.
    return tuple(component.casefold() for component in path.parts)


def _bytes(value: int) -> int:
    if isinstance(value, bool):
        raise ValueError("A byte count must be a nonnegative integer.")
    try:
        value = operator.index(value)
    except TypeError:
        raise ValueError("A byte count must be a nonnegative integer.") from None
    if value < 0:
        raise ValueError("A byte count must be a nonnegative integer.")
    return value


def preflight(
    destination: os.PathLike[str] | str,
    targets: Mapping[os.PathLike[str] | str, int] | Iterable[tuple[os.PathLike[str] | str, int]],
    *,
    active_targets: Iterable[os.PathLike[str] | str] = (),
    verified_partial_bytes: Mapping[os.PathLike[str] | str, int] | None = None,
) -> Preflight:
    """Estimate required space and detect overlap without writing files.

    Relative targets are based at destination. Use absolute reservation paths
    for other queues. Credit only partial bytes the caller has authenticated
    against the expected source. This is a snapshot, not a space reservation.
    Use an iterable of pairs to detect exact duplicates in the input.
    """
    root = _path(destination, Path.cwd())
    partials = {_path(path, root): _bytes(size)
                for path, size in (verified_partial_bytes or {}).items()}
    conflicts = set()
    required = 0
    counts: dict[tuple[str, ...], int] = {}
    for path, size in targets.items() if isinstance(targets, Mapping) else targets:
        path = _path(path, root)
        size = _bytes(size)
        credit = partials.get(path, 0)
        if credit > size:
            raise ValueError("Verified partial size exceeds the file size.")
        required += size - credit
        if path == root or not path.is_relative_to(root):
            conflicts.add(OUTSIDE_DESTINATION)
        key = _key(path)
        counts[key] = counts.get(key, 0) + 1
    active = {_key(_path(path, root)) for path in active_targets}
    # Sort parent before descendant and track ancestors instead of testing
    # every pair. The booleans summarize each entire ancestor chain.
    prefix: list[tuple[tuple[str, ...], bool, bool]] = []
    for key in sorted(counts.keys() | active):
        selected, reserved = key in counts, key in active
        while prefix and key[:len(prefix[-1][0])] != prefix[-1][0]:
            prefix.pop()
        _, selected_above, reserved_above = prefix[-1] if prefix else ((), False, False)
        if counts.get(key, 0) > 1:
            conflicts.add(DUPLICATE_TARGET)
        if selected and selected_above:
            conflicts.add(NESTED_TARGET)
        if (selected and (reserved or reserved_above)) or (reserved and selected_above):
            conflicts.add(ACTIVE_OVERLAP)
        prefix.append((key, selected or selected_above, reserved or reserved_above))
    try:
        available = shutil.disk_usage(root).free
    except (OSError, ValueError):
        available = None
    return Preflight(required, available, tuple(sorted(conflicts)))


def _format_bytes(size: int) -> str:
    for unit, divisor in (("TiB", 2**40), ("GiB", 2**30), ("MiB", 2**20), ("KiB", 2**10)):
        if size >= divisor:
            return f"{size / divisor:.1f} {unit}"
    return f"{size:,} B"


def format_preflight(result: Preflight) -> str:
    needed = _format_bytes(result.required_bytes)
    if result.available_bytes is None:
        summary = f"Required: {needed}. Available space could not be checked."
    else:
        summary = f"Required: {needed}. Available: {_format_bytes(result.available_bytes)}."
        if not result.enough_space:
            summary += " Free space or choose another destination before starting."
    return "\n".join((summary, *result.conflicts))


def classify_error(exc: Exception) -> Failure:
    """Identify a next step without including paths or raw exception text."""
    number = getattr(exc, "errno", None)
    win = getattr(exc, "winerror", None)
    if isinstance(win, int) and (win & 0xFFFF0000) == 0x80070000:
        win &= 0xFFFF  # Signed or unsigned HRESULT_FROM_WIN32.
    hint = exc.args[0].casefold() if exc.args and isinstance(exc.args[0], str) else ""
    if isinstance(exc, InterruptedError) or win in {995, 1223}:
        return Failure("cancelled", "Transfer paused or cancelled.",
                       "Resume it from Transfers when you are ready.")
    if (number in {errno.ENOSPC, getattr(errno, "EDQUOT", -1)}
            or win in {39, 112, 1816} or hint.startswith("not enough free space")):
        return Failure("disk_full", "The destination is out of free space or quota.",
                       "Free space or choose a different destination before retrying.")
    if isinstance(exc, PermissionError) or number in {errno.EACCES, errno.EPERM, errno.EROFS} or win in {5, 19}:
        return Failure("permission", "Storage did not allow the requested access.",
                       "Unlock the phone and allow File Transfer, or choose a writable destination.")
    if isinstance(exc, FileExistsError) or number in {errno.EEXIST, errno.ENOTEMPTY} or win in {80, 183}:
        return Failure("conflict", "The destination already contains an item with that name.",
                       "Choose a different destination. ADHA will not replace the existing item.")
    if hint.startswith(("partial file differs", "partial file exceeds", "source grew",
                        "source checksum", "source content changed")):
        return Failure("source_changed", "Source contents no longer match the saved transfer.",
                       "Use the original contents or start a new transfer to a different destination.")
    if (isinstance(exc, FileNotFoundError)
            or number in {errno.ENOENT, errno.ENODEV, errno.ENXIO, errno.ENOTCONN,
                          errno.ENETDOWN, errno.ENETRESET, errno.ECONNRESET, getattr(errno, "ESTALE", -1)}
            or win in {2, 3, 21, 1112, 1167, 1168}
            or hint.startswith(("source changed or disconnected", "storage disconnected", "reconnect"))):
        return Failure("disconnected", "The original storage or file is unavailable.",
                       "Reconnect the original device, unlock it, and check that the file is still there.")
    if isinstance(exc, BlockingIOError) or number in {errno.EBUSY, errno.EAGAIN} or win in {32, 33, 170}:
        return Failure("busy", "Another operation is using the source or destination.",
                       "Wait for the other transfer or app to finish, then retry.")
    return Failure("io_error", "The transfer could not finish.",
                   "Check the connection and destination, then retry the failed file.")
