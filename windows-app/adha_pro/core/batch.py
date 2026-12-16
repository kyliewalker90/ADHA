"""Persistent, explicitly resumed, verified downloads to local storage."""
import hashlib
import os
import re
import sqlite3
import stat
import time
import uuid
from contextlib import closing, contextmanager
from pathlib import Path

from . import resume
from .storage import storage_path


class WrongStorageError(ValueError):
    """The selected source does not match the queued source."""


def _linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def _native_path(path):
    path = Path(path).absolute()
    for component in (*reversed(path.parents), path):
        if _linked(component):
            raise ValueError("Linked folders are not supported in queued transfers.")
    return path.resolve()


def _identity(root):
    if isinstance(root, Path):
        root = _native_path(root)
        info = root.stat()
        if not stat.S_ISDIR(info.st_mode) or not info.st_ino:
            raise WrongStorageError("The selected storage has no stable folder identity.")
        return root, f"folder:{info.st_dev}:{info.st_ino}"
    if os.name == "nt":
        from .portable import Portable
        if isinstance(root, Portable) and root.key and root.is_dir():
            return root, f"wpd:{root}"
    raise WrongStorageError("Reconnect and select the original storage. Its identity could not be verified.")


def _relative(value):
    raw = os.fspath(value)
    if isinstance(value, Path):
        raw = value.as_posix()
    path = Path(raw)
    if (not path.parts or path.anchor or "\\" in raw
            or any(x in {"..", "."} or ":" in x or "\0" in x or
                   x.endswith((" ", ".")) or re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", x, re.I)
                   or x.casefold().startswith(".adha-batch-") for x in path.parts)):
        raise ValueError("Select a safe relative file path from the source.")
    return path


def _child(root, relative):
    path = root
    for part in relative.parts:
        path = path / part
        if _linked(path):
            raise ValueError("Linked files and folders cannot be used in queued transfers.")
    return path


def _hash_file(path, cancelled):
    if _linked(path) or not path.is_file():
        raise FileNotFoundError("A queued file is no longer available.")
    h = hashlib.sha256()
    length = 0
    with path.open("rb") as stream:
        while True:
            if cancelled():
                raise InterruptedError("Transfer paused.")
            block = stream.read(resume.CHUNK)
            if not block:
                return length, h.hexdigest()
            length += len(block)
            h.update(block)


def _note(exc):
    if isinstance(exc, ValueError):
        # This module and resume.download raise curated messages for unsafe
        # and changed sources. Don't persist raw OS error strings or paths.
        return str(exc)
    from .transfer_checks import classify_error
    return classify_error(exc).note


class BatchJobs:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path = self.path.with_name(self.path.name + ".lock")
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS batch (
                    id INTEGER PRIMARY KEY, source TEXT NOT NULL, identity TEXT NOT NULL,
                    destination TEXT NOT NULL, destination_identity TEXT NOT NULL, stage TEXT NOT NULL UNIQUE);
                CREATE TABLE IF NOT EXISTS batch_file (
                    id INTEGER PRIMARY KEY, batch_id INTEGER NOT NULL REFERENCES batch(id),
                    relative TEXT NOT NULL, target_key TEXT NOT NULL, size INTEGER NOT NULL,
                    checksum TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'queued',
                    note TEXT NOT NULL DEFAULT '', bytes_done INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(batch_id, relative));
            """)
        try:
            with self._lease(), self._db() as db:
                db.execute("UPDATE batch_file SET state='interrupted', note='The previous session ended.' "
                           "WHERE state='running'")
        except BlockingIOError:
            pass

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    @contextmanager
    def _lease(self):
        # Only one worker may use its staging files, even if the UI opens twice.
        with self.lock_path.open("a+b") as handle:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError as exc:
                    raise BlockingIOError("Another queued transfer is active.") from exc
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            # Closing the file releases its kernel lock, even after an exception.
            yield

    def enqueue(self, root, files, destination, cancelled=lambda: False):
        root, identity = _identity(storage_path(root))
        destination = _native_path(destination)
        if not destination.is_dir():
            raise ValueError("Select an existing local destination folder.")
        _, destination_identity = _identity(destination)
        manifest = []
        keys = set()
        for name in files:
            rel = _relative(name)
            target = _child(destination, rel)
            key = str(target).casefold()
            if key in keys or any(key.startswith(k + os.sep) or k.startswith(key + os.sep) for k in keys):
                raise ValueError("Queued destinations overlap.")
            keys.add(key)
            source = _child(root, rel)
            if isinstance(source, Path) and source == target:
                raise ValueError("Source and destination must be different.")
            size, checksum = _hash_file(source, cancelled)
            manifest.append((rel.as_posix(), key, size, checksum))
        if not manifest:
            raise ValueError("Select at least one source file.")
        if _identity(root)[1] != identity:
            raise WrongStorageError("The source storage changed while building the queue.")
        if cancelled():
            raise InterruptedError("Queue creation cancelled.")
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            for (existing,) in db.execute("SELECT target_key FROM batch_file WHERE state != 'completed'"):
                if any(k == existing or k.startswith(existing + os.sep) or existing.startswith(k + os.sep)
                       for k in keys):
                    raise ValueError("A queued transfer already uses an overlapping destination.")
            # Completed rows keep their history, but must not reserve a path forever.
            cursor = db.execute("INSERT INTO batch(source,identity,destination,destination_identity,stage) VALUES(?,?,?,?,?)",
                                (str(root), identity, str(destination), destination_identity, uuid.uuid4().hex))
            batch_id = cursor.lastrowid
            db.executemany(
                "INSERT INTO batch_file(batch_id,relative,target_key,size,checksum) VALUES(?,?,?,?,?)",
                [(batch_id, *item) for item in manifest])
        return batch_id

    def recent(self):
        with self._db() as db:
            rows = db.execute("""
                SELECT b.id, b.source, b.destination,
                       COUNT(*) total, SUM(f.state='completed') completed,
                       SUM(f.state='failed') failed, SUM(f.size) total_bytes,
                       SUM(CASE WHEN f.state='completed' THEN f.size ELSE 0 END) completed_bytes,
                       SUM(f.bytes_done) bytes_done,
                       CASE WHEN SUM(f.state='running') THEN 'running'
                            WHEN SUM(f.state='completed')=COUNT(*) THEN 'completed'
                            WHEN SUM(f.state='failed') THEN 'failed'
                            WHEN SUM(f.state='interrupted') THEN 'interrupted'
                            WHEN SUM(f.state='paused') THEN 'paused'
                            ELSE 'queued' END state
                FROM batch b JOIN batch_file f ON f.batch_id=b.id
                GROUP BY b.id ORDER BY b.id DESC LIMIT 200
            """)
            return [dict(row) for row in rows]

    def entries(self, batch_id):
        with self._db() as db:
            rows = db.execute("SELECT id, relative, state, note, size, bytes_done "
                              "FROM batch_file WHERE batch_id=? ORDER BY id", (batch_id,))
            return [dict(row) for row in rows]

    def _set(self, row, state, note="", done=None):
        with self._db() as db:
            db.execute("UPDATE batch_file SET state=?, note=?, bytes_done=COALESCE(?,bytes_done) WHERE id=?",
                       (state, note, done, row["id"]))

    def run(self, batch_id, root=None, progress=lambda done,total: None, cancelled=lambda: False, *, item_id=None):
        with self._lease():
            return self._run(batch_id, root, progress, cancelled, item_id)

    def _run(self, batch_id, root, progress, cancelled, item_id):
        with self._db() as db:
            batch = db.execute("SELECT * FROM batch WHERE id=?", (batch_id,)).fetchone()
            rows = list(db.execute("SELECT * FROM batch_file WHERE batch_id=? ORDER BY id", (batch_id,)))
        if batch is None or (item_id is not None and not any(r["id"] == item_id for r in rows)):
            raise ValueError("The queued transfer was not found.")
        try:
            root, identity = _identity(storage_path(batch["source"] if root is None else root))
        except (OSError, ValueError) as exc:
            raise WrongStorageError("Reconnect and select the original storage before resuming.") from exc
        if identity != batch["identity"]:
            raise WrongStorageError("This is not the original source storage. Its queue was left unchanged.")
        destination = _native_path(batch["destination"])
        if not destination.is_dir() or _identity(destination)[1] != batch["destination_identity"]:
            raise ValueError("Reconnect the original destination folder before resuming.")
        todo = [r for r in rows if r["state"] != "completed" and (item_id is None or item_id == r["id"])]
        if not todo:
            return "The selected files were already verified; nothing was written."
        stage = _child(destination, Path(".adha-batch-" + batch["stage"]))
        # Staging is per batch, so partial prefixes never leak across jobs.
        if not stage.exists():
            stage.mkdir(mode=0o700)
        total = sum(r["size"] for r in todo)
        finished = attempted = 0
        for row in todo:
            try:
                still_original = _identity(root)[1] == identity
            except (OSError, ValueError):
                still_original = False
            if not still_original:
                self._set(row, "interrupted", "Source storage disconnected. Reconnect the original storage.")
                break
            if cancelled():
                self._set(row, "paused", "Transfer paused.")
                break
            if _identity(destination)[1] != batch["destination_identity"]:
                raise ValueError("The destination folder changed. Reconnect the original folder.")
            self._set(row, "running")
            last_checkpoint = 0
            last_done = None
            def tick(done, _total):
                nonlocal last_checkpoint, last_done
                last_done = done
                now = time.monotonic()
                if done == _total or now - last_checkpoint >= 0.5:
                    self._set(row, "running", done=done)
                    last_checkpoint = now
                progress(attempted + done, total)
            try:
                self._copy(row, root, destination, stage, tick, cancelled)
            except InterruptedError:
                self._set(row, "paused", "Transfer paused. The prefix will be rechecked.", done=last_done)
                break
            except (OSError, ValueError) as exc:
                self._set(row, "failed", _note(exc), done=last_done)
            else:
                self._set(row, "completed", done=row["size"])
                finished += 1
            attempted += row["size"]
        try:
            stage.rmdir()
        except OSError:
            pass  # Keep any partial data for a later explicit retry.
        items = self.entries(batch_id)
        pending = sum(item["state"] != "completed" for item in items)
        return f"Verified {finished} of {len(todo)} selected files; {pending} still queued in this batch."

    @staticmethod
    def _copy(row, root, destination, stage, progress, cancelled):
        relative = _relative(row["relative"])
        source = _child(root, relative)
        final = _child(destination, relative)
        expected = (row["size"], row["checksum"])
        if final.exists():
            # May already have been published just before a crash.
            if _hash_file(final, cancelled) != expected:
                raise FileExistsError("A different destination file exists.")
            progress(row["size"], row["size"])
            return
        # Verify the original content, not only the pathname or length.
        if _hash_file(source, cancelled) != expected:
            raise ValueError("The source file changed after it was queued.")
        candidate = _child(stage, Path(str(row["id"])))
        if not candidate.exists():
            resume.download(source, candidate, progress, cancelled)
        if _hash_file(candidate, cancelled) != expected:
            candidate.unlink()
            raise ValueError("The staged file did not match the queued checksum. Retry the original source.")
        if cancelled():
            raise InterruptedError("Transfer paused.")
        final.parent.mkdir(parents=True, exist_ok=True)
        final = _child(destination, relative)
        if os.name == "nt":
            candidate.rename(final)   # Windows rename fails if destination exists.
        else:
            os.link(candidate, final) # Atomic no-replace publication.
            candidate.unlink()
