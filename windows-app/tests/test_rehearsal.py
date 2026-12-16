import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from adha_pro.core import encrypted_backup, rehearsal


class RehearsalTests(unittest.TestCase):
    password = "a long test password"

    @classmethod
    def setUpClass(cls):
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.root = Path(work.name)
        cls.source = cls.root / "source"
        cls.archive = cls.root / "backup.adhaenc"
        cls.files = {
            Path("DCIM/picture.jpg"): b"one file to copy",
            Path("Documents/empty.txt"): b"",
        }
        for path, payload in cls.files.items():
            full = cls.source / path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_bytes(payload)
        encrypted_backup.create(cls.source, cls.archive, cls.password)

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.untouched = self.scratch / "existing.txt"
        self.untouched.write_bytes(b"unrelated")

    def run_rehearsal(self, **options):
        return rehearsal.rehearse(
            self.archive, self.password, scratch_parent=self.scratch, **options
        )

    def assert_clean(self):
        self.assertEqual(list(self.scratch.iterdir()), [self.untouched])
        self.assertEqual(self.untouched.read_bytes(), b"unrelated")

    def test_real_restore_reads_back_hashes_and_cleans_up(self):
        checked = []
        real_inspect = rehearsal._inspect_file

        def inspect(path, cancelled):
            self.assertEqual(path.parents[2], self.scratch)
            self.assertTrue(path.parents[1].name.startswith("adha-rehearsal-"))
            checked.append(path.relative_to(path.parents[1]))
            return real_inspect(path, cancelled)

        with patch.object(rehearsal, "_inspect_file", side_effect=inspect):
            receipt = self.run_rehearsal()
        self.assertEqual(set(checked), set(self.files))
        self.assertEqual(receipt, rehearsal.Receipt(2, sum(map(len, self.files.values()))))
        self.assertNotIn("picture.jpg", repr(receipt))
        self.assert_clean()
        for path, payload in self.files.items():
            self.assertEqual((self.source / path).read_bytes(), payload)

    def test_selected_folders_and_no_matching_files(self):
        self.assertEqual(
            self.run_rehearsal(folders=("Documents",)), rehearsal.Receipt(1, 0)
        )
        self.assertEqual(self.run_rehearsal(folders=("Music",)), rehearsal.Receipt(0, 0))
        self.assert_clean()

    def test_wrong_password_and_insufficient_space_never_stage_plaintext(self):
        with patch.object(rehearsal.tempfile, "TemporaryDirectory") as stage:
            with self.assertRaises(ValueError):
                rehearsal.rehearse(self.archive, "wrong", scratch_parent=self.scratch)
            with patch.object(rehearsal.shutil, "disk_usage", return_value=SimpleNamespace(free=0)):
                with self.assertRaisesRegex(OSError, "Not enough free space"):
                    self.run_rehearsal()
            stage.assert_not_called()
        self.assert_clean()

    def test_cancel_during_actual_restore_cleans_staged_data(self):
        staged = False

        def progress(_, __):
            nonlocal staged
            if any(self.scratch.glob("adha-rehearsal-*/DCIM/picture.jpg")):
                staged = True

        with self.assertRaises(InterruptedError):
            self.run_rehearsal(bytes_progress=progress, cancelled=lambda: staged)
        self.assertTrue(staged)
        self.assert_clean()

    def test_independent_readback_detects_corruption_and_cleans_up(self):
        restore = encrypted_backup.restore

        def changed(archive, target, password, **options):
            result = restore(archive, target, password, **options)
            photo = target / "DCIM/picture.jpg"
            photo.write_bytes(b"x" * photo.stat().st_size)
            return result

        with patch.object(encrypted_backup, "restore", side_effect=changed):
            with self.assertRaisesRegex(OSError, "did not match"):
                self.run_rehearsal()
        self.assert_clean()

    def test_cleanup_failure_warns_that_plaintext_may_remain(self):
        real_cleanup = rehearsal.tempfile.TemporaryDirectory.cleanup

        def cleanup_then_signal_error(scratch):
            real_cleanup(scratch)
            raise PermissionError("file locked")

        with patch.object(rehearsal.tempfile.TemporaryDirectory, "cleanup", cleanup_then_signal_error):
            with self.assertRaisesRegex(OSError, "may contain plaintext"):
                self.run_rehearsal()
        self.assert_clean()


class RehearsalActionTests(unittest.TestCase):
    def test_desktop_action_requires_consent_before_password_or_job(self):
        from adha_pro.ui import recovery

        app = SimpleNamespace(_storage_busy=False, _storage_job=Mock())
        with patch.object(recovery.messagebox, "askyesno", return_value=False) as consent:
            with patch.object(recovery.simpledialog, "askstring") as password:
                recovery.launch_rehearsal(app, "backup.adhaenc")
        self.assertIn("decrypted copies", consent.call_args.args[1])
        password.assert_not_called()
        app._storage_job.assert_not_called()

    def test_desktop_action_dispatches_restore_worker_and_only_reports_counts(self):
        from adha_pro.ui import recovery

        app = SimpleNamespace(
            _storage_busy=False, _storage_job=Mock(), _cancel_transfer=Mock(),
            _bytes_progress=Mock(), _job_phase=Mock(),
        )
        with patch.object(recovery.messagebox, "askyesno", return_value=True):
            with patch.object(recovery.simpledialog, "askstring", return_value="secret"):
                recovery.launch_rehearsal(app, "backup.adhaenc", folders=("DCIM",))
        title, worker = app._storage_job.call_args.args
        self.assertEqual(title, "Restore rehearsal")
        with patch.object(rehearsal, "rehearse", return_value=rehearsal.Receipt(1, 16)) as run:
            self.assertEqual(worker(), "Trial-restored and verified 1 file (16 B). Temporary files removed.")
        self.assertEqual(run.call_args.args, ("backup.adhaenc", "secret"))
        self.assertEqual(run.call_args.kwargs["folders"], ("DCIM",))
