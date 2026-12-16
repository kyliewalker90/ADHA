"""Versioned streaming encrypted backups; no plaintext staging on backup."""
import os
import hashlib
import json
import struct
from pathlib import Path
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import scrypt
from .storage import storage_path, FOLDERS, digest

MAGIC = b"ADHAENC1"
CHUNK = 1024 * 1024

def key_for(password, salt):
    if not password:
        raise ValueError("Password required")
    return scrypt(password.encode("utf-8"), salt, 32, N=2**17, r=8, p=1)

def write_record(out, key, header, index, data):
    nonce = os.urandom(12)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    cipher.update(header + struct.pack(">Q", index))
    ciphertext, tag = cipher.encrypt_and_digest(data)
    out.write(struct.pack(">I", len(ciphertext)) + nonce + tag + ciphertext)

def read_record(inp, key, header, index):
    def exact(n):
        data = inp.read(n)
        if len(data) != n:
            raise ValueError("Truncated encrypted backup")
        return data
    size = struct.unpack(">I", exact(4))[0]
    if size > CHUNK + 65536:
        raise ValueError("Invalid record size")
    nonce, tag = exact(12), exact(16)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    cipher.update(header + struct.pack(">Q", index))
    return cipher.decrypt_and_verify(exact(size), tag)

def create(source, archive, password, progress=lambda msg: None, cancelled=lambda: False, folders=FOLDERS, bytes_progress=lambda done,total: None):
    source, archive = storage_path(source), Path(archive)
    if not source.is_dir():
        raise ValueError("Select shared storage")
    if archive.resolve().is_relative_to(source.resolve()):
        raise ValueError("Backup must be outside source storage")
    header = MAGIC + os.urandom(16)
    key = key_for(password, header[8:])
    files = []
    total = 0
    for name in FOLDERS:
        folder = source / name
        if name not in folders or folder.is_symlink() or not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            if cancelled():
                raise InterruptedError("Backup cancelled")
            if path.is_file() and not path.is_symlink():
                size = path.stat().st_size
                files.append((path, size))
                total += size
    transferred = 0
    count = index = 0
    created = False
    try:
        with archive.open("xb") as out:
            created = True
            out.write(header)
            for path, size in files:
                if cancelled():
                    raise InterruptedError("Backup cancelled")
                progress(str(path.relative_to(source)))
                meta = json.dumps({"path":path.relative_to(source).as_posix(),"size":size}).encode()
                write_record(out,key,header,index,b"M"+meta)
                index += 1
                with path.open("rb") as inp:
                    remaining = size
                    while remaining:
                        if cancelled():
                            raise InterruptedError("Backup cancelled")
                        block = inp.read(min(CHUNK,remaining))
                        if not block:
                            raise IOError("Source changed during backup")
                        write_record(out,key,header,index,b"D"+block)
                        index += 1
                        remaining -= len(block)
                        transferred += len(block)
                        bytes_progress(transferred,total)
                    if inp.read(1):
                        raise IOError("Source changed during backup")
                count += 1
            if not count:
                raise ValueError("No shared files found")
            write_record(out,key,header,index,b"E")
        return count
    except Exception:
        if created:
            archive.unlink(missing_ok=True)
        raise

def linked_path(root, rel):
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            return True
    return False


def _walk(inp, key, header, target=None, progress=lambda msg: None, cancelled=lambda: False, folders=FOLDERS, bytes_progress=lambda done,total: None, total=0, *, inspect_file=None, selected=None):
    index = copied = skipped = count = 0
    seen = set()
    while True:
        if cancelled():
            raise InterruptedError("Operation cancelled")
        record = read_record(inp,key,header,index)
        index += 1
        bytes_progress(inp.tell(),total)
        if record == b"E":
            if inp.read(1):
                raise ValueError("Unexpected trailing data")
            return copied, skipped, count
        if not record.startswith(b"M"):
            raise ValueError("Invalid file record")
        meta = json.loads(record[1:])
        rel = Path(meta["path"])
        if rel.anchor or any(':' in part or part.endswith((' ','.')) or Path(part).is_reserved() for part in rel.parts) or ".." in rel.parts or len(rel.parts)<2 or rel.parts[0] not in FOLDERS or rel in seen:
            raise ValueError("Unsafe or duplicate path")
        seen.add(rel)
        remaining = meta["size"]
        if type(remaining) is not int or remaining < 0:
            raise ValueError("Invalid file size")
        progress(str(rel))
        include = rel.parts[0] in folders and (selected is None or rel in selected)
        dst = target / rel if target is not None and include else None
        out = None
        created = False
        expected = hashlib.sha256()
        try:
            if dst is not None:
                if linked_path(target, rel) or not dst.resolve().is_relative_to(target.resolve()):
                    raise ValueError("Unsafe destination path")
                dst.parent.mkdir(parents=True, exist_ok=True)
                try:
                    out = dst.open("xb")
                    created = True
                except FileExistsError:
                    skipped += 1
            while remaining:
                if cancelled():
                    raise InterruptedError("Operation cancelled")
                block = read_record(inp,key,header,index)
                index += 1
                if not block.startswith(b"D") or not 0 < len(block)-1 <= remaining:
                    raise ValueError("Invalid data record")
                if out is not None:
                    out.write(block[1:])
                if out is not None or inspect_file is not None:
                    expected.update(block[1:])
                remaining -= len(block)-1
                bytes_progress(inp.tell(),total)
            if out is not None:
                finished, out = out, None
                finished.close()
                if digest(dst) != expected.hexdigest():
                    raise IOError("Restored file checksum mismatch")
                copied += 1
            if inspect_file is not None and include:
                inspect_file(rel, meta["size"], expected.hexdigest())
            count += 1
        except Exception as failure:
            if out is not None:
                try:
                    out.close()
                except Exception:
                    # A portable device can fail both the write and the close.
                    # Still attempt cleanup, and keep the original failure.
                    pass
            if created:
                try:
                    dst.unlink(missing_ok=True)
                except (OSError, ValueError):
                    raise OSError(
                        "Restore stopped and an incomplete file may remain. "
                        "Check the destination before retrying."
                    ) from failure
            raise

def _open_header(inp, password):
    header = inp.read(24)
    if len(header) != 24 or not header.startswith(MAGIC):
        raise ValueError("Not an ADHA encrypted backup")
    return header, key_for(password, header[8:])

def verify(archive, password, progress=lambda msg: None, cancelled=lambda: False, bytes_progress=lambda done,total: None):
    with Path(archive).open("rb") as inp:
        header, key = _open_header(inp, password)
        return _walk(inp, key, header, progress=progress, cancelled=cancelled,
                     bytes_progress=bytes_progress, total=os.fstat(inp.fileno()).st_size)[2]

def create_verified(source, archive, password, *, folders=FOLDERS, cancelled=lambda: False,
                    bytes_progress=lambda done, total: None, phase=lambda text: None):
    count = create(source, archive, password, folders=folders,
                   cancelled=cancelled, bytes_progress=bytes_progress)
    phase("Checking the saved backup")
    try:
        saved = verify(archive, password, cancelled=cancelled, bytes_progress=bytes_progress)
        if saved != count:
            raise ValueError("Backup file count changed")
    except InterruptedError as exc:
        raise InterruptedError("Backup saved. Verification cancelled. Verify before use.") from exc
    except Exception as exc:
        raise ValueError("Saved backup failed verification. Keep your originals and retry.") from exc
    return count


def restore(archive, target, password, progress=lambda msg: None, cancelled=lambda: False, folders=FOLDERS, bytes_progress=lambda done,total: None, *, selected=None):
    target = storage_path(target)
    if not target.is_dir():
        raise ValueError("Select shared storage")
    # Two authenticated passes on the same open file, without plaintext staging.
    with Path(archive).open("rb") as inp:
        header, key = _open_header(inp, password)
        size = os.fstat(inp.fileno()).st_size
        pending = dict(selected) if selected is not None else None

        def check_entry(path, length, checksum):
            if pending.pop(path, None) != (length, checksum):
                raise ValueError("Backup contents changed. Preview again.")

        _walk(inp, key, header, progress=lambda p: progress("Verifying: " + p),
              cancelled=cancelled, bytes_progress=lambda done,total: bytes_progress(done,2*size),
              total=size, folders=folders, selected=selected,
              inspect_file=check_entry if pending is not None else None)
        if pending:
            raise ValueError("Files missing from backup. Preview again.")
        inp.seek(24)
        copied, skipped, _ = _walk(inp,key,header,target,progress,cancelled,folders,lambda done,total: bytes_progress(size+done,2*size),size,selected=selected)
    return copied, skipped
