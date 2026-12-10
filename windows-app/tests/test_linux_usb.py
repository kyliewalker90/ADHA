import tempfile
import unittest
from pathlib import Path
from adha_pro.diagnostics.probes import _linux_usb_devices

class LinuxUSBTests(unittest.TestCase):
    def test_service_modes_and_missing_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for index, (vid, pid) in enumerate([("0e8d", "2000"), ("05c6", "9008"), ("04e8", "1234"), ("ffff", "ffff")]):
                folder = root / str(index)
                folder.mkdir()
                for name, value in {"idVendor": vid, "idProduct": pid, "busnum": "1", "devnum": str(index+1)}.items():
                    (folder / name).write_text(value)
            devices = _linux_usb_devices(root, root / "nonexistent")
            self.assertEqual([d.mode for d in devices], ["mtk-preloader", "edl", "usb"])
            self.assertTrue(all(d.state == "USB access unavailable" for d in devices))

    def test_empty_bus(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_linux_usb_devices(Path(tmp)), [])
