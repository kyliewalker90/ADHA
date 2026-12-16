"""Explicitly resumable uploads on path-backed providers that can publish safely."""
import errno
import hashlib
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .resume import download
from .storage import copy_new, storage_path

_UNSUPPORTED = {getattr(errno, name) for name in ("EXDEV", "ENOSYS", "ENOTSUP", "EOPNOTSUPP", "EPERM")
                if hasattr(errno, name)}
_STAGE_PREFIX = ".adha-upload-"


def _publish(payload, destination):
    if os.name == "nt":
        # On Windows os.rename fails when the destination already exists.
        payload.rename(destination)
    elif os.name == "posix":
        # Linking is atomic, does not replace files, and requires the same volume.
        os.link(payload, destination)
    else:
        raise OSError(errno.ENOSYS, "Safe publication is not supported")


def _supports_staging(parent):
    """Check publication semantics before putting any user data on the provider."""
    try:
        with tempfile.TemporaryDirectory(prefix=".adha-upload-probe-", dir=parent) as temp:
            probe = Path(temp)
            one, two = probe / "a", probe / "b"
            with one.open("xb") as f:
                f.flush()
                os.fsync(f.fileno())
            two.touch(exist_ok=False)
            try:
                _publish(one, two)
            except FileExistsError:
                pass
            else:
                raise OSError("Destination did not refuse to replace an existing file")
            two.unlink()
            _publish(one, two)
        return True
    except OSError as exc:
        if exc.errno not in _UNSUPPORTED and getattr(exc, "winerror", None) not in (1, 17, 50):
            raise
        return False


def _paused():
    return InterruptedError("Upload paused. Select the same file and destination to resume.")


def _sha256(path, cancelled):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            if cancelled():
                raise _paused()
            data = stream.read(1024 * 1024)
            if not data:
                return result.hexdigest()
            result.update(data)


@contextmanager
def _lock(path):
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        details = os.fstat(fd)
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or path.is_symlink():
            raise ValueError("Unsafe upload staging lock")
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise OSError("Another upload is using this staging area. Retry when it stops.") from exc
        yield
    finally:
        os.close(fd)


def upload(source, destination, progress=lambda done, total: None, cancelled=lambda: False):
    """Pause an upload without publishing a partial final file, when supported.

    Re-selection of the same source and target is deliberate. Native MTP and
    filesystems without no-replace publication use the existing one-shot copy.
    """
    src, destination = Path(source), storage_path(destination)
    if not isinstance(destination, Path):
        copy_new(src, destination, progress, cancelled)
        return destination
    dst = destination
    if src.is_symlink() or not src.is_file():
        raise ValueError("Select a regular source file")
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(str(dst))
    if not dst.parent.is_dir():
        raise OSError("Reconnect or select an existing upload destination.")

    name_id = hashlib.sha256(os.fsencode(os.path.normcase(dst.name))).hexdigest()[:32]
    stage = dst.parent / (_STAGE_PREFIX + name_id)
    if stage.is_symlink():
        raise ValueError("Unsafe upload staging directory")
    if not _supports_staging(dst.parent):
        if stage.exists():
            raise OSError("Cannot safely resume on this destination. Staged data was retained.")
        copy_new(src, dst, progress, cancelled)
        return dst

    # Hash the entire source before touching staged payloads. A different file
    # with the same prefix must not take over an interrupted upload.
    expected = _sha256(src, cancelled)
    stage.mkdir(mode=0o700, exist_ok=True)
    if stage.is_symlink() or not stage.is_dir() or getattr(stage, "is_junction", lambda: False)():
        raise ValueError("Unsafe upload staging directory")
    manifest, lock, data = stage / "source.sha256", stage / "lock", stage / "verified"
    with _lock(lock):
        if dst.exists() or dst.is_symlink():
            raise FileExistsError(str(dst))
        if manifest.is_symlink() or data.is_symlink():
            raise ValueError("Unsafe upload staging file")
        if not manifest.exists():
            partial = data.with_name(data.name + ".adha-part")
            if data.exists() or partial.exists() or partial.is_symlink():
                raise ValueError("Upload staging has no source marker. No staged files were modified.")
        try:
            with manifest.open("x", encoding="ascii") as marker:
                marker.write(expected + "\n")
                marker.flush()
                os.fsync(marker.fileno())
        except FileExistsError:
            if not manifest.is_file():
                raise ValueError("Unsafe upload staging marker")
            with manifest.open("r", encoding="ascii") as marker:
                if marker.read(66) != expected + "\n":
                    raise ValueError("The source differs from the original upload. Select the original file.")
        if not data.exists():
            try:
                download(src, data, progress, cancelled)
            except InterruptedError as exc:
                raise _paused() from exc
        if data.is_symlink() or not data.is_file():
            raise ValueError("Unsafe verified upload staging file")
        if _sha256(data, cancelled) != expected or _sha256(src, cancelled) != expected:
            raise OSError("Upload checksum mismatch. Staged data was retained.")
        if cancelled():
            raise _paused()
        _publish(data, dst)
        # A crash after publishing can leave harmless staged copies; never
        # remove a successfully published file if staging cleanup fails.
        for entry in (data, manifest):
            try:
                entry.unlink(missing_ok=True)
            except OSError:
                pass

    try:
        lock.unlink(missing_ok=True)
        stage.rmdir()
    except OSError:
        pass
    return dst
