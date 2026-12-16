"""Read-only inspection of encrypted backups. Keep names and digests in memory."""
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import shutil

from . import encrypted_backup as enc
from .storage import FOLDERS, storage_path

AVAILABLE = "In backup"
MISSING = "Missing"
SAME = "Identical"
DIFFERENT = "Different"
BLOCKED = "Blocked"


@dataclass(frozen=True)
class Entry:
    path: Path
    size: int
    checksum: str = field(repr=False)
    state: str = AVAILABLE


@dataclass(frozen=True)
class Preview:
    archive: Path
    destination: str | None
    entries: tuple[Entry, ...] = field(repr=False)
    free: int | None = None
    folders: tuple[str, ...] = FOLDERS

    def find(self, query="", category=None, state=None):
        needle = query.strip().casefold()
        return [item for item in self.entries
                if (not category or item.path.parts[0] == category)
                and (not state or item.state == state)
                and needle in item.path.as_posix().casefold()]


def _free(root):
    if not isinstance(root, Path):
        return None
    try:
        return shutil.disk_usage(root).free
    except OSError:
        return None


def _check_cancel(cancelled):
    if cancelled():
        raise InterruptedError("Preview cancelled")


def _compare(root, item, cancelled):
    rel = item.path
    try:
        if enc.linked_path(root, rel):
            return BLOCKED
        current = root
        for part in rel.parts[:-1]:
            current = current / part
            if not current.exists():
                return MISSING
            if not current.is_dir():
                return BLOCKED
        path = root / rel
        if not path.exists():
            return MISSING
        if not path.is_file():
            return BLOCKED
        if path.stat().st_size != item.size:
            return DIFFERENT
        actual = hashlib.sha256()
        with path.open("rb") as f:
            while True:
                _check_cancel(cancelled)
                block = f.read(enc.CHUNK)
                if not block:
                    break
                actual.update(block)
        return SAME if actual.hexdigest() == item.checksum else DIFFERENT
    except InterruptedError:
        raise
    except (ValueError, OSError):
        return BLOCKED


def preview(archive, password, target=None, folders=FOLDERS, cancelled=lambda: False,
            bytes_progress=lambda done, total: None, phase=lambda text: None):
    """Authenticate the entire archive before reading any destination files."""
    _check_cancel(cancelled)
    folders = tuple(folders)
    items = []
    with Path(archive).open("rb") as stream:
        header, key = enc._open_header(stream, password)
        length = os.fstat(stream.fileno()).st_size
        enc._walk(stream, key, header, cancelled=cancelled, folders=folders,
                  total=length, bytes_progress=bytes_progress,
                  inspect_file=lambda *args: items.append(Entry(*args)))
    if target is None:
        return Preview(Path(archive), None, tuple(items), folders=folders)
    phase("Comparing destination files")
    root = storage_path(target)
    if not root.is_dir():
        raise ValueError("Reconnect or select a storage folder.")
    for i, item in enumerate(items):
        _check_cancel(cancelled)
        state = _compare(root, item, cancelled)
        items[i] = Entry(item.path, item.size, item.checksum, state)
        if i + 1 == len(items) or i % 50 == 0:
            phase(f"Comparing files   {i+1:,} / {len(items):,}")
    if not root.is_dir():
        raise ValueError("Storage disconnected. Preview again.")
    return Preview(Path(archive), str(root), tuple(items), _free(root), folders)


def recover(plan, paths, password, **options):
    """Restore only reviewed missing files. Recheck selection, archive and space."""
    paths = set(paths)
    selected = {e.path: (e.size, e.checksum) for e in plan.entries
                if e.state == MISSING and e.path in paths}
    if not plan.destination or not paths or paths != selected.keys():
        raise ValueError("Select missing files from a destination preview.")
    root = storage_path(plan.destination)
    free = _free(root)
    if free is not None and sum(size for size, _ in selected.values()) > free:
        raise OSError("Not enough free space. Select fewer files or choose another destination.")
    return enc.restore(plan.archive, root, password, selected=selected, **options)
