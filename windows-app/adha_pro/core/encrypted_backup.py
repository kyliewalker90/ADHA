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
    files = [p for name in FOLDERS if name in folders and (source/name).is_dir() and not (source/name).is_symlink() for p in sorted((source/name).rglob("*")) if p.is_file() and not p.is_symlink()]
    total = sum(p.stat().st_size for p in files)
    transferred = 0
    count = index = 0
    created = False
    try:
        with archive.open("xb") as out:
            created = True
            out.write(header)
            for name in FOLDERS:
                if name not in folders:
                    continue
                folder = source / name
                if not folder.is_dir() or folder.is_symlink():
                    continue
                for path in sorted(folder.rglob("*")):
                    if path.is_symlink() or not path.is_file():
                        continue
                    if cancelled():
                        raise InterruptedError("Backup cancelled")
                    progress(str(path.relative_to(source)))
                    size = path.stat().st_size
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

def _walk(inp, key, header, target=None, progress=lambda msg: None, cancelled=lambda: False, folders=FOLDERS, bytes_progress=lambda done,total: None, total=0):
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
        dst = target / rel if target is not None and rel.parts[0] in folders else None
        out = None
        created = False
        expected = hashlib.sha256()
        try:
            if dst is not None:
                if not dst.resolve().is_relative_to(target.resolve()):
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
                    expected.update(block[1:])
                remaining -= len(block)-1
                bytes_progress(inp.tell(),total)
            if out is not None:
                out.close()
                out = None
                if digest(dst) != expected.hexdigest():
                    raise IOError("Restored file checksum mismatch")
                copied += 1
            count += 1
        except Exception:
            if out is not None:
                out.close()
            if created:
                dst.unlink(missing_ok=True)
            raise

def _open_header(inp, password):
    header = inp.read(24)
    if len(header) != 24 or not header.startswith(MAGIC):
        raise ValueError("Not an ADHA encrypted backup")
    return header, key_for(password, header[8:])

def verify(archive, password, progress=lambda msg: None, cancelled=lambda: False):
    with Path(archive).open("rb") as inp:
        header, key = _open_header(inp, password)
        return _walk(inp,key,header,progress=progress,cancelled=cancelled)[2]

def restore(archive, target, password, progress=lambda msg: None, cancelled=lambda: False, folders=FOLDERS, bytes_progress=lambda done,total: None):
    target = storage_path(target)
    if not target.is_dir():
        raise ValueError("Select shared storage")
    # Two authenticated passes on the same open file, without plaintext staging.
    with Path(archive).open("rb") as inp:
        header, key = _open_header(inp, password)
        size = os.fstat(inp.fileno()).st_size
        _walk(inp,key,header,progress=lambda p: progress("Verifying: "+p),cancelled=cancelled,bytes_progress=lambda done,total: bytes_progress(done,2*size),total=size)
        inp.seek(24)
        copied, skipped, _ = _walk(inp,key,header,target,progress,cancelled,folders,lambda done,total: bytes_progress(size+done,2*size),size)
    return copied, skipped
