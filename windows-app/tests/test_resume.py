import tempfile
import unittest
from pathlib import Path
from adha_pro.core.resume import download

class ResumeTests(unittest.TestCase):
    def test_pause_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,dst = Path(tmp)/"source",Path(tmp)/"target"
            src.write_bytes(b"a"*1048576+b"b"*1048576)
            events=[]
            with self.assertRaises(InterruptedError):
                download(src,dst,lambda a,b:events.append(a),lambda:bool(events and events[-1]>0))
            partial=dst.with_name("target.adha-part")
            self.assertEqual(partial.stat().st_size,1048576)
            self.assertFalse(dst.exists())
            events.clear()
            download(src,dst,lambda a,b:events.append(a))
            self.assertEqual(events[0],1048576)
            self.assertEqual(src.read_bytes(),dst.read_bytes())
            self.assertFalse(partial.exists())
            with self.assertRaises(FileExistsError):
                download(src,dst)
    def test_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,dst=Path(tmp)/"source",Path(tmp)/"target"
            src.write_bytes(b"abc")
            dst.with_name("target.adha-part").write_bytes(b"x")
            with self.assertRaises(ValueError):
                download(src,dst)
            self.assertFalse(dst.exists())
