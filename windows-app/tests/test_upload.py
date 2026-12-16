"""Tests for staged upload safety using disposable, mounted-path stand-ins."""
import errno
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adha_pro.core import upload


class UploadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source"
        self.content = b"a" * (2 * 1024 * 1024) + b"last"
        self.source.write_bytes(self.content)
        self.dest = self.root / "target"

    def require_staging(self):
        if not upload._supports_staging(self.root):
            self.skipTest("Test filesystem does not support safe staging")

    def pause(self):
        self.require_staging()
        with self.assertRaisesRegex(InterruptedError, "Upload paused"):
            ticks = []
            upload.upload(
                self.source,
                self.dest,
                progress=lambda done, total: ticks.append(done),
                cancelled=lambda: bool(ticks and ticks[-1] > 0),
            )
        self.assertFalse(self.dest.exists())
        stage, = self.root.glob(".adha-upload-*")
        return stage

    def test_pause_retains_partial_and_resume_verifies_and_cleans_up(self):
        stage = self.pause()
        data = stage / "verified.adha-part"
        self.assertEqual(data.stat().st_size, 1024 * 1024)
        ticks = []
        self.assertEqual(upload.upload(self.source, self.dest, lambda done, total: ticks.append(done)), self.dest)
        self.assertEqual(ticks[0], 1024 * 1024)
        self.assertEqual(self.dest.read_bytes(), self.content)
        self.assertFalse(stage.exists())

    def test_different_source_with_same_prefix_cannot_resume(self):
        self.pause()
        new_source = self.root / "other"
        new_source.write_bytes(self.content[:-4] + b"else")
        with self.assertRaisesRegex(ValueError, "differs from the original"):
            upload.upload(new_source, self.dest)
        self.assertFalse(self.dest.exists())

    def test_corrupted_existing_prefix_is_not_published(self):
        stage = self.pause()
        data = stage / "verified.adha-part"
        with data.open("r+b") as f:
            f.write(b"wrong")
        with self.assertRaisesRegex(ValueError, "Partial file differs"):
            upload.upload(self.source, self.dest)
        self.assertFalse(self.dest.exists())
        self.assertTrue(data.exists())

    def test_late_destination_collision_leaves_existing_file_untouched(self):
        self.require_staging()

        def creates_destination(done, total):
            if done == total:
                with self.dest.open("xb") as f:
                    f.write(b"preexisting")

        with self.assertRaises(FileExistsError):
            upload.upload(self.source, self.dest, progress=creates_destination)
        self.assertEqual(self.dest.read_bytes(), b"preexisting")
        stage, = self.root.glob(".adha-upload-*")
        self.assertEqual((stage / "verified").read_bytes(), self.content)
        self.dest.unlink()
        upload.upload(self.source, self.dest)
        self.assertEqual(self.dest.read_bytes(), self.content)
        self.assertFalse(stage.exists())

    def test_unsupported_provider_falls_back_before_staging(self):
        with patch.object(upload, "_publish", side_effect=OSError(errno.EXDEV, "no safe publish")):
            upload.upload(self.source, self.dest)
        self.assertEqual(self.dest.read_bytes(), self.content)
        self.assertFalse(list(self.root.glob(".adha-upload-*")))

    def test_no_fallback_after_staging(self):
        stage = self.pause()
        with patch.object(upload, "_supports_staging", return_value=False), \
                patch.object(upload, "copy_new") as copy, \
                self.assertRaisesRegex(OSError, "Staged data was retained"):
            upload.upload(self.source, self.dest)
        copy.assert_not_called()
        self.assertTrue(stage.exists())
        self.assertFalse(self.dest.exists())

    def test_active_upload_lock_prevents_concurrent_resume(self):
        stage = self.pause()
        with upload._lock(stage / "lock"):
            with self.assertRaisesRegex(OSError, "Another upload"):
                upload.upload(self.source, self.dest)
        self.assertFalse(self.dest.exists())
        upload.upload(self.source, self.dest)
        self.assertEqual(self.dest.read_bytes(), self.content)

    def test_native_provider_uses_unchanged_one_shot_copy(self):
        native = object()
        with patch.object(upload, "storage_path", return_value=native), \
                patch.object(upload, "_supports_staging") as probe, \
                patch.object(upload, "copy_new") as copy:
            self.assertIs(upload.upload(self.source, native), native)
        probe.assert_not_called()
        self.assertEqual(copy.call_args.args[:2], (self.source, native))

    def test_existing_destination_never_changes(self):
        self.dest.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            upload.upload(self.source, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"existing")
        self.assertFalse(list(self.root.glob(".adha-upload-*")))
