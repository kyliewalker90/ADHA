import tempfile
import unittest
from pathlib import Path
from adha_pro.core.storage import backup, restore

class StorageTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "phone"
            (source / "DCIM").mkdir(parents=True)
            (source / "DCIM" / "photo.jpg").write_bytes(b"photo")
            dest = root / "backup"
            self.assertEqual(backup(source, dest), 1)
            target = root / "restored"
            target.mkdir()
            self.assertEqual(restore(dest, target), (1, 0))
            self.assertEqual((target / "DCIM" / "photo.jpg").read_bytes(), b"photo")
            self.assertEqual(restore(dest, target), (0, 1))
            (dest / "files" / "DCIM" / "photo.jpg").write_bytes(b"bad")
            with self.assertRaises(ValueError):
                restore(dest, target)
