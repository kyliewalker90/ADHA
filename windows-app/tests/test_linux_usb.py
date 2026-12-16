import os
import tempfile
import unittest
from pathlib import Path
from adha_pro.diagnostics.probes import _linux_usb_devices

class LinuxUSBTests(unittest.TestCase):
    def test_service_modes_and_missing_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for index, (vid, pid) in enumerate([("0e8d", "2000"), ("05c6", "9008"), ("04e8", "1234"), ("ffff", "ffff")]):
                folder = root / f'1-{index + 1}'
                folder.mkdir()
                for name, value in {"idVendor": vid, "idProduct": pid, "busnum": "1", "devnum": str(index+1)}.items():
                    (folder / name).write_text(value)
            devices = _linux_usb_devices(root, root / "nonexistent")
            self.assertEqual([d.mode for d in devices], ["mtk-preloader", "edl", "usb"])
            self.assertTrue(all(d.state == "USB access unavailable" for d in devices))

    def test_empty_bus(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_linux_usb_devices(Path(tmp)), [])


class ToolParsingTests(unittest.TestCase):
    def test_adb_states(self):
        from adha_pro.diagnostics.probes import _parse_adb
        devices = _parse_adb("List of devices attached\nabc device model:Pixel\ndef unauthorized\nghi no permissions\njkl offline\n")
        self.assertEqual([d.state for d in devices], ["device", "unauthorized", "USB access unavailable", "offline"])

    def test_fastboot_unknown_usb_ids(self):
        from adha_pro.diagnostics.probes import _parse_fastboot
        device, = _parse_fastboot("abc fastboot")
        self.assertEqual((device.vid, device.pid), ("", ""))


class PixelMTPTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "Linux sysfs interface names require a colon in the directory name")
    def test_google_mtp_without_adb(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            phone = root / "1-2"
            phone.mkdir()
            for key, value in {"idVendor":"18d1", "idProduct":"abcd", "product":"Pixel 11", "busnum":"1", "devnum":"2"}.items():
                (phone / key).write_text(value)
            interface = root / "1-2:1.0"
            interface.mkdir()
            for key, value in {"bInterfaceClass":"06", "bInterfaceSubClass":"01", "bInterfaceProtocol":"01"}.items():
                (interface / key).write_text(value)
            device, = _linux_usb_devices(root, root / "missing")
            self.assertEqual(device.mode, "mtp")
            self.assertEqual(device.name, "Pixel 11")
            self.assertIn("USB access unavailable", device.state)

    def test_google_usb_without_mtp_descriptor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "idVendor").write_text("18d1")
            phone = root / "1-2"
            phone.mkdir()
            (phone / "idVendor").write_text("18d1")
            (phone / "idProduct").write_text("1234")
            device, = _linux_usb_devices(root)
            self.assertEqual(device.mode, "usb")
