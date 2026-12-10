import tempfile
import unittest
from pathlib import Path
from adha_pro.core.encrypted_backup import create, restore, verify

class EncryptedBackupTests(unittest.TestCase):
    def test_roundtrip_and_authentication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "phone"
            (source / "DCIM").mkdir(parents=True)
            data = b"private photo contents" * 100000
            (source / "DCIM" / "secret.jpg").write_bytes(data)
            archive = root / "backup.adhaenc"
            password = "test password long enough"
            self.assertEqual(create(source, archive, password), 1)
            raw = archive.read_bytes()
            self.assertNotIn(b"secret.jpg", raw)
            self.assertNotIn(b"private photo contents", raw)
            target = root / "target"
            target.mkdir()
            with self.assertRaises(ValueError):
                restore(archive, target, "wrong password")
            self.assertEqual(list(target.iterdir()), [])
            for broken in (raw[:-1], raw + b"x", raw[:100] + bytes([raw[100]^1]) + raw[101:]):
                bad = root / "bad.adhaenc"
                bad.write_bytes(broken)
                with self.assertRaises(ValueError):
                    restore(bad, target, password)
                self.assertEqual(list(target.iterdir()), [])
            self.assertEqual(restore(archive, target, password), (1,0))
            self.assertEqual((target/"DCIM"/"secret.jpg").read_bytes(), data)
            self.assertEqual(restore(archive, target, password), (0,1))

    def test_cancel_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "phone"
            (source / "Documents").mkdir(parents=True)
            (source / "Documents" / "empty").touch()
            archive = root / "backup.adhaenc"
            password = "long test password"
            with self.assertRaises(InterruptedError):
                create(source, archive, password, cancelled=lambda: True)
            self.assertFalse(archive.exists())
            self.assertEqual(create(source, archive, password), 1)
            self.assertEqual(verify(archive, password), 1)
            target = root / "target"
            target.mkdir()
            with self.assertRaises(InterruptedError):
                restore(archive, target, password, cancelled=lambda: True)
            self.assertEqual(list(target.iterdir()), [])
