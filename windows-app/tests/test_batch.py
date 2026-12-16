import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adha_pro.core import resume
from adha_pro.core.batch import BatchJobs, WrongStorageError


class BatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "phone"
        self.destination = self.root / "destination"
        self.source.mkdir()
        self.destination.mkdir()
        self.db = self.root / "queue.sqlite"
        self.jobs = BatchJobs(self.db)

    def put(self, name, data):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_pause_restart_and_only_original_resumes(self):
        self.put("a", b"first")
        content = b"x" * (resume.CHUNK * 2 + 1)
        self.put("folder/b", content)
        batch = self.jobs.enqueue(self.source, ["a", "folder/b"], self.destination)
        paused = False

        def progress(done, total):
            nonlocal paused
            if done >= len(b"first") + resume.CHUNK:
                paused = True

        self.jobs.run(batch, self.source, progress, lambda: paused)
        self.assertEqual([r["state"] for r in self.jobs.entries(batch)], ["completed", "paused"])
        self.assertEqual(self.jobs.entries(batch)[1]["bytes_done"], resume.CHUNK)
        before = (self.destination / "a").stat().st_mtime_ns
        self.jobs = BatchJobs(self.db)
        wrong = self.root / "wrong"
        wrong.mkdir()
        (wrong / "folder").mkdir()
        (wrong / "folder/b").write_bytes(content)
        with self.assertRaises(WrongStorageError):
            self.jobs.run(batch, wrong)
        self.assertFalse((self.destination / "folder/b").exists())
        self.jobs.run(batch)  # Explicit resume reopens the recorded storage.
        self.assertEqual((self.destination / "folder/b").read_bytes(), content)
        self.assertEqual((self.destination / "a").stat().st_mtime_ns, before)
        self.assertEqual(self.jobs.recent()[0]["state"], "completed")

    def test_independent_retry_and_completed_files_untouched(self):
        self.put("a", b"alpha")
        self.put("b", b"beta")
        self.put("c", b"gamma")
        batch = self.jobs.enqueue(self.source, ["a", "b", "c"], self.destination)
        (self.source / "b").write_bytes(b"BAD!")
        (self.source / "c").unlink()
        self.jobs.run(batch, self.source)
        rows = self.jobs.entries(batch)
        self.assertEqual([r["state"] for r in rows], ["completed", "failed", "failed"])
        self.assertEqual((self.destination / "a").read_bytes(), b"alpha")
        self.assertIn("changed", rows[1]["note"])
        self.put("b", b"beta")
        self.put("c", b"gamma")
        self.jobs.run(batch, self.source, item_id=rows[1]["id"])
        self.assertEqual([r["state"] for r in self.jobs.entries(batch)], ["completed", "completed", "failed"])
        self.assertEqual((self.destination / "b").read_bytes(), b"beta")
        self.assertFalse((self.destination / "c").exists())

    def test_no_overwrite_or_publish_unverified_candidate(self):
        self.put("a", b"source")
        batch = self.jobs.enqueue(self.source, ["a"], self.destination)
        output = self.destination / "a"
        output.write_bytes(b"existing")
        self.jobs.run(batch, self.source)
        self.assertEqual(output.read_bytes(), b"existing")
        self.assertEqual(self.jobs.entries(batch)[0]["state"], "failed")
        output.unlink()
        def wrong_download(source, staged, progress, cancelled):
            staged.write_bytes(b"wrong!")
        with patch.object(resume, "download", side_effect=wrong_download):
            self.jobs.run(batch, self.source)
        self.assertFalse(output.exists())
        self.assertEqual(self.jobs.entries(batch)[0]["state"], "failed")

    def test_paths_and_overlapping_queued_destinations(self):
        self.put("sub/a", b"queued")
        with self.assertRaises(ValueError):
            self.jobs.enqueue(self.source, ["../outside"], self.destination)
        self.jobs.enqueue(self.source, ["sub/a"], self.destination)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.jobs.enqueue(self.source, ["sub/a"], self.destination)

    def test_recovers_running_row_after_restart(self):
        self.put("a", b"queued")
        batch = self.jobs.enqueue(self.source, ["a"], self.destination)
        self.jobs._set(self.jobs.entries(batch)[0], "running", done=3)
        fresh = BatchJobs(self.db)
        [row] = fresh.entries(batch)
        self.assertEqual((row["state"], row["bytes_done"]), ("interrupted", 3))
        fresh.run(batch, self.source)
        self.assertEqual((self.destination / "a").read_bytes(), b"queued")

    def test_refuses_substitute_destination(self):
        self.put("a", b"queued")
        batch = self.jobs.enqueue(self.source, ["a"], self.destination)
        self.destination.rename(self.root / "other")
        self.destination.mkdir()
        with self.assertRaisesRegex(ValueError, "original destination"):
            self.jobs.run(batch, self.source)
        self.assertFalse((self.destination / "a").exists())

    def test_existing_verified_output_reconciles_a_lost_checkpoint(self):
        self.put("a", b"verified")
        batch = self.jobs.enqueue(self.source, ["a"], self.destination)
        existing = self.destination / "a"
        existing.write_bytes(b"verified")
        with patch.object(resume, "download") as download:
            self.jobs.run(batch, self.source)
        download.assert_not_called()
        self.assertEqual(self.jobs.entries(batch)[0]["state"], "completed")
        self.assertEqual(existing.read_bytes(), b"verified")

    def test_rejects_source_symlink_without_creating_destination(self):
        self.put("a", b"content")
        alias = self.source / "alias"
        try:
            alias.symlink_to(self.source / "a")
        except OSError:
            self.skipTest("File symlinks not available for this account")
        with self.assertRaises(ValueError):
            self.jobs.enqueue(self.source, ["alias"], self.destination)
        self.assertEqual(list(self.destination.iterdir()), [])
