from pathlib import Path
import os
import shutil
import hashlib
import json
from datetime import datetime, timezone

FOLDERS = ("DCIM", "Pictures", "Movies", "Music", "Download", "Documents", "Recordings")

def mounts():
    root = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "gvfs" if hasattr(os, "getuid") else None
    return sorted(p for p in root.glob("mtp:*") if p.is_dir()) if root else []

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def copy_new(src, dst, bytes_progress=lambda done,total: None, cancelled=lambda: False):
    if src.is_symlink() or not src.is_file():
        raise ValueError("Only regular files are supported")
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(str(dst))
    created = False
    try:
        with src.open("rb") as inp, dst.open("xb") as out:
            created = True
            total = src.stat().st_size
            done = 0
            while True:
                if cancelled():
                    raise InterruptedError("Transfer cancelled")
                block = inp.read(1024*1024)
                if not block:
                    break
                out.write(block)
                done += len(block)
                bytes_progress(done,total)
            if done != total:
                raise IOError("Source size changed during transfer")
        if digest(src) != digest(dst):
            raise IOError("File verification failed")
    except Exception:
        if created:
            dst.unlink(missing_ok=True)
        raise

def backup(source, destination, progress=lambda msg: None):
    source, destination = storage_path(source), Path(destination)
    if not source.is_dir():
        raise ValueError("Select a mounted storage directory")
    if destination.resolve().is_relative_to(source.resolve()):
        raise ValueError("Backup must be outside source storage")
    destination.mkdir(parents=True, exist_ok=False)
    entries = []
    for name in FOLDERS:
        folder = source / name
        if not folder.is_dir() or folder.is_symlink():
            continue
        for p in sorted(folder.rglob("*")):
            if p.is_symlink() or not p.is_file():
                continue
            rel = p.relative_to(source)
            progress(str(rel))
            copy_new(p, destination / "files" / rel)
            entries.append({"path": rel.as_posix(), "sha256": digest(destination / "files" / rel), "size": p.stat().st_size})
    if not entries:
        raise ValueError("No shared-storage files found; select the internal storage folder")
    (destination / "manifest.json").write_text(json.dumps({"version":1,"created":datetime.now(timezone.utc).isoformat(),"files":entries}, indent=2))
    return len(entries)

def restore(backup_dir, target, progress=lambda msg: None):
    backup_dir, target = Path(backup_dir), storage_path(target)
    if not target.is_dir():
        raise ValueError("Select a mounted storage directory")
    manifest = json.loads((backup_dir / "manifest.json").read_text())
    if manifest.get("version") != 1:
        raise ValueError("Unsupported backup format")
    plan = []
    for item in manifest["files"]:
        rel = Path(item["path"])
        if rel.anchor or any(':' in part or part.endswith((' ','.')) or Path(part).is_reserved() for part in rel.parts) or ".." in rel.parts or not rel.parts or rel.parts[0] not in FOLDERS:
            raise ValueError("Unsafe backup path")
        src, dst = backup_dir / "files" / rel, target / rel
        if not src.resolve().is_relative_to((backup_dir / "files").resolve()) or not dst.resolve().is_relative_to(target.resolve()):
            raise ValueError("Unsafe linked path")
        if digest(src) != item["sha256"]:
            raise ValueError("Backup checksum mismatch: " + str(rel))
        plan.append((src,dst,rel))
    copied = skipped = 0
    for src,dst,rel in plan:
        progress(str(rel))
        try:
            copy_new(src,dst)
            copied += 1
        except FileExistsError:
            skipped += 1
    return copied, skipped

def storage_path(value):
    if os.name == 'nt':
        if isinstance(value,str) and value.startswith('mtp://'):
            from .portable import reopen
            return reopen(value)
        if not isinstance(value,(str,Path)) and hasattr(value,'directory'):
            return value
    return Path(value)
