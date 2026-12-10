"""Versioned streaming encrypted backups; no plaintext staging on backup."""
import os
import json
import struct
import tempfile
from pathlib import Path
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import scrypt
from .storage import FOLDERS, copy_new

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

def create(source, archive, password):
    source, archive = Path(source), Path(archive)
    if not source.is_dir():
        raise ValueError("Select shared storage")
    if archive.resolve().is_relative_to(source.resolve()):
        raise ValueError("Backup must be outside source storage")
    header = MAGIC + os.urandom(16)
    key = key_for(password, header[8:])
    count = index = 0
    created = False
    try:
        with archive.open("xb") as out:
            created = True
            out.write(header)
            for name in FOLDERS:
                folder = source / name
                if not folder.is_dir() or folder.is_symlink():
                    continue
                for path in sorted(folder.rglob("*")):
                    if path.is_symlink() or not path.is_file():
                        continue
                    size = path.stat().st_size
                    meta = json.dumps({"path":path.relative_to(source).as_posix(),"size":size}).encode()
                    write_record(out,key,header,index,b"M"+meta)
                    index += 1
                    with path.open("rb") as inp:
                        remaining = size
                        while remaining:
                            block = inp.read(min(CHUNK,remaining))
                            if not block:
                                raise IOError("Source changed during backup")
                            write_record(out,key,header,index,b"D"+block)
                            index += 1
                            remaining -= len(block)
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

def restore(archive, target, password):
    target = Path(target)
    if not target.is_dir():
        raise ValueError("Select shared storage")
    copied = skipped = 0
    # Authenticate the entire archive before writing to the phone.
    with tempfile.TemporaryDirectory(prefix="adha-restore-") as tmp, Path(archive).open("rb") as inp:
        root = Path(tmp)
        header = inp.read(24)
        if len(header) != 24 or not header.startswith(MAGIC):
            raise ValueError("Not an ADHA encrypted backup")
        key = key_for(password, header[8:])
        index = 0
        paths = []
        seen = set()
        while True:
            record = read_record(inp,key,header,index)
            index += 1
            if record == b"E":
                if inp.read(1):
                    raise ValueError("Unexpected trailing data")
                break
            if not record.startswith(b"M"):
                raise ValueError("Invalid file record")
            meta = json.loads(record[1:])
            rel = Path(meta["path"])
            if rel.is_absolute() or ".." in rel.parts or len(rel.parts)<2 or rel.parts[0] not in FOLDERS or rel in seen:
                raise ValueError("Unsafe or duplicate path")
            seen.add(rel)
            remaining = meta["size"]
            if type(remaining) is not int or remaining < 0:
                raise ValueError("Invalid file size")
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                while remaining:
                    block = read_record(inp,key,header,index)
                    index += 1
                    if not block.startswith(b"D") or not 0 < len(block)-1 <= remaining:
                        raise ValueError("Invalid data record")
                    out.write(block[1:])
                    remaining -= len(block)-1
            paths.append(rel)
        for rel in paths:
            if not (target/rel).resolve().is_relative_to(target.resolve()):
                raise ValueError("Unsafe destination path")
        for rel in paths:
            try:
                copy_new(root/rel,target/rel)
                copied += 1
            except FileExistsError:
                skipped += 1
    return copied, skipped
