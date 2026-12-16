import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adha_pro.core import encrypted_backup as enc, recovery as r


class PreviewTests(unittest.TestCase):
    password = "a long test password"

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.source = cls.root / "source"
        cls.archive = cls.root / "original.adhaenc"
        for name, data in {"DCIM/a.jpg": b"left", "DCIM/b.jpg": b"right",
                           "Music/empty.mp3": b"", "Documents/notes.txt": b"abc"}.items():
            path = cls.source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        enc.create(cls.source, cls.archive, cls.password)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dst = Path(temp.name)

    def test_browse_without_destination(self):
        plan = r.preview(self.archive, self.password)
        self.assertEqual(len(plan.entries), 4)
        self.assertEqual(len(plan.find(".JPG", "DCIM")), 2)
        self.assertEqual(plan.find("empty")[0].size, 0)
        self.assertNotIn("empty.mp3", repr(plan))
        with self.assertRaises(ValueError):
            r.recover(plan, [Path("DCIM/a.jpg")], self.password)

    def test_no_writes_and_same_length_conflict(self):
        (self.dst / "DCIM").mkdir()
        (self.dst / "DCIM/a.jpg").write_bytes(b"lost")
        (self.dst / "DCIM/b.jpg").write_bytes(b"right")
        (self.dst / "Music").touch()
        plan = r.preview(self.archive, self.password, self.dst)
        self.assertEqual(plan.find("a.jpg")[0].state, r.DIFFERENT)
        self.assertEqual(plan.find("b.jpg")[0].state, r.SAME)
        self.assertEqual(plan.find("empty")[0].state, r.BLOCKED)
        self.assertEqual(plan.find(state=r.MISSING)[0].path, Path("Documents/notes.txt"))
        self.assertFalse((self.dst / "Documents").exists())
        with self.assertRaises(ValueError):
            r.recover(plan, {Path("DCIM/a.jpg")}, self.password)
        self.assertEqual((self.dst / "DCIM/a.jpg").read_bytes(), b"lost")

    def test_restore_selection_and_late_collision(self):
        plan = r.preview(self.archive, self.password, self.dst)
        paths = {e.path for e in plan.find(category="DCIM")}
        (self.dst / "DCIM").mkdir()
        (self.dst / "DCIM/a.jpg").write_bytes(b"keep")
        self.assertEqual(r.recover(plan, paths, self.password), (1, 1))
        self.assertEqual((self.dst / "DCIM/a.jpg").read_bytes(), b"keep")
        self.assertEqual((self.dst / "DCIM/b.jpg").read_bytes(), b"right")
        self.assertFalse((self.dst / "Documents").exists())

    def test_only_one_zero_byte_file(self):
        with patch.object(r, "_free", return_value=None):
            plan = r.preview(self.archive, self.password, self.dst, folders=("Music",))
            self.assertIsNone(plan.free)
            self.assertEqual(len(plan.entries), 1)
            self.assertEqual(r.recover(plan, {plan.entries[0].path}, self.password), (1, 0))
        self.assertEqual((self.dst / "Music/empty.mp3").read_bytes(), b"")

    def test_space_rechecked_before_write(self):
        plan = r.preview(self.archive, self.password, self.dst)
        with patch.object(r, "_free", return_value=1), self.assertRaisesRegex(OSError, "free space"):
            r.recover(plan, {Path("Documents/notes.txt")}, self.password)
        self.assertEqual(list(self.dst.iterdir()), [])

    def test_another_valid_archive_with_same_password_cannot_replace_selected_file(self):
        from dataclasses import replace
        plan = r.preview(self.archive, self.password, self.dst)
        other = self.dst / "another"
        (other / "DCIM").mkdir(parents=True)
        (other / "DCIM/a.jpg").write_bytes(b"oops")
        alternate = self.dst / "alternate.adhaenc"
        enc.create(other, alternate, self.password)
        with self.assertRaisesRegex(ValueError, "changed"):
            r.recover(replace(plan, archive=alternate), [Path("DCIM/a.jpg")], self.password)
        self.assertFalse((self.dst / "DCIM").exists())

    def test_tampering_prevents_even_a_filtered_preview(self):
        damaged = self.dst / "broken.adhaenc"
        damaged.write_bytes(self.archive.read_bytes()[:-1])
        with patch.object(r, "_compare") as compare:
            with self.assertRaises(ValueError):
                r.preview(damaged, self.password, self.dst, folders=("DCIM",))
            with self.assertRaises(ValueError):
                r.preview(self.archive, "wrong password", self.dst)
            compare.assert_not_called()

    def test_cancel_during_verification_preserves_completed_archive(self):
        archive = self.dst / "saved.adhaenc"
        phases = []
        with self.assertRaisesRegex(InterruptedError, "Backup saved"):
            enc.create_verified(self.source, archive, self.password,
                                phase=phases.append, cancelled=lambda: bool(phases))
        self.assertEqual(enc.verify(archive, self.password), 4)
        with self.assertRaises(InterruptedError):
            r.preview(archive, self.password, cancelled=lambda: True)

    def test_readback_and_progress(self):
        archive = self.dst / "saved.adhaenc"
        updates = []
        count = enc.create_verified(self.source, archive, self.password,
                                    bytes_progress=lambda done, total: updates.append((done, total)))
        self.assertEqual(count, 4)
        self.assertEqual(updates[-1], (archive.stat().st_size,) * 2)

    def _interrupted_output(self, path, write_error=None):
        from unittest.mock import Mock
        open_path = Path.open
        stream = Mock()

        def open_file(obj, mode="r", *args, **kwargs):
            handle = open_path(obj, mode, *args, **kwargs)
            if obj != path or mode != "xb":
                return handle

            def write(data):
                if write_error is not None:
                    handle.write(data[:1])
                    raise write_error
                return handle.write(data)

            def close():
                handle.close()
                raise OSError("device rejected close")

            stream.write.side_effect = write
            stream.close.side_effect = close
            return stream

        return stream, patch.object(Path, "open", open_file)

    def test_failed_close_removes_new_file_without_retrying_close(self):
        target = self.dst / "DCIM/a.jpg"
        plan = r.preview(self.archive, self.password, self.dst)
        stream, mock_open = self._interrupted_output(target)
        with mock_open, self.assertRaisesRegex(OSError, "device rejected close"):
            r.recover(plan, [Path("DCIM/a.jpg")], self.password)
        stream.close.assert_called_once()
        self.assertFalse(target.exists())

    def test_failed_close_during_cancellation_does_not_prevent_cleanup(self):
        target = self.dst / "DCIM/a.jpg"
        plan = r.preview(self.archive, self.password, self.dst)
        stream, mock_open = self._interrupted_output(target, InterruptedError("cancelled mid-write"))
        with mock_open, self.assertRaisesRegex(InterruptedError, "cancelled mid-write"):
            r.recover(plan, [Path("DCIM/a.jpg")], self.password)
        stream.close.assert_called_once()
        self.assertFalse(target.exists())

    def test_disconnected_destination_warns_if_cleanup_cannot_be_verified(self):
        target = self.dst / "DCIM/a.jpg"
        target.parent.mkdir()
        untouched = target.parent / "b.jpg"
        untouched.write_bytes(b"existing")
        plan = r.preview(self.archive, self.password, self.dst)
        stream, mock_open = self._interrupted_output(target, OSError("connection lost"))
        unlink_path = Path.unlink

        def unlink_file(obj, *args, **kwargs):
            if obj == target:
                raise OSError("device disappeared")
            return unlink_path(obj, *args, **kwargs)

        with mock_open, patch.object(Path, "unlink", unlink_file):
            with self.assertRaisesRegex(OSError, "an incomplete file may remain") as raised:
                r.recover(plan, [Path("DCIM/a.jpg")], self.password)
        stream.close.assert_called_once()
        self.assertEqual(str(raised.exception.__cause__), "connection lost")
        self.assertEqual(target.read_bytes(), b"l")
        self.assertEqual(untouched.read_bytes(), b"existing")
