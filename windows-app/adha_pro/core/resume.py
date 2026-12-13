"""Resumable copies to local storage. Never overwrite a completed destination."""
import stat
import os
from pathlib import Path
from .storage import storage_path, digest

CHUNK = 1024 * 1024

def download(source, destination, progress=lambda done,total: None, cancelled=lambda: False):
    source, destination = storage_path(source), Path(destination)
    if source.is_symlink() or not source.is_file():
        raise ValueError("Select a regular source file")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".adha-part")
    total = source.stat().st_size
    if partial.is_symlink():
        raise ValueError("Unsafe partial file")
    flags = getattr(os,"O_BINARY",0) | os.O_RDWR | os.O_CREAT | getattr(os,"O_NOFOLLOW",0)
    fd = os.open(partial, flags, 0o600)
    with os.fdopen(fd,"r+b") as out, source.open("rb") as inp:
        if not stat.S_ISREG(os.fstat(out.fileno()).st_mode) or os.fstat(out.fileno()).st_nlink != 1:
            raise ValueError("Unsafe partial file")
        if os.name == "posix":
            import fcntl
            fcntl.flock(out.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        offset = os.fstat(out.fileno()).st_size
        if offset > total:
            raise ValueError("Partial file exceeds source size; remove it before retrying")
        # Authenticate the existing prefix against the current source.
        remaining = offset
        while remaining:
            if cancelled():
                raise InterruptedError("Paused; partial download retained")
            n = min(CHUNK,remaining)
            if inp.read(n) != out.read(n):
                raise ValueError("Partial file differs from source; remove it before retrying")
            remaining -= n
        done = offset
        progress(done,total)
        while done < total:
            if cancelled():
                raise InterruptedError("Paused; partial download retained")
            block = inp.read(min(CHUNK,total-done))
            if not block:
                raise IOError("Source changed or disconnected")
            out.write(block)
            done += len(block)
            progress(done,total)
        if inp.read(1):
            raise IOError("Source grew during download")
        out.flush()
        os.fsync(out.fileno())
        if digest(source) != digest(partial):
            raise IOError("Download checksum mismatch; partial file retained")
        # Keep the exclusive lock until publication is complete.
        if os.name == "nt":
            out.close()
            partial.rename(destination)
            return destination
        os.link(partial,destination)
        partial.unlink()
    return destination
