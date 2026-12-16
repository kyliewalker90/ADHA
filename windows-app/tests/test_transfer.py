import tempfile
import unittest
from pathlib import Path
from adha_pro.core.storage import copy_new

class TransferTests(unittest.TestCase):
    def test_copy_cancel_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"source"
            dst = Path(tmp)/"destination"
            src.write_bytes(b"x" * (2*1024*1024+1))
            progress = []
            with self.assertRaises(InterruptedError):
                copy_new(src,dst,lambda done,total: progress.append((done,total)),lambda: bool(progress))
            self.assertFalse(dst.exists())
            copy_new(src,dst,lambda done,total: progress.append((done,total)))
            self.assertEqual(progress[-1],(src.stat().st_size,src.stat().st_size))
            self.assertEqual(src.read_bytes(),dst.read_bytes())
            with self.assertRaises(FileExistsError):
                copy_new(src,dst)
