import sys
import unittest
from types import SimpleNamespace
from adha_pro.diagnostics.probes import _windows_devices

class WindowsDeviceTests(unittest.TestCase):
    def test_mtp_without_adb(self):
        item = SimpleNamespace(Name="Pixel", PNPClass="WPD", DeviceID=r"USB\VID_18D1&PID_4EE1\ABC",Present=True)
        client = SimpleNamespace(Win32_PnPEntity=lambda:[item])
        devices = _windows_devices(client)
        self.assertEqual([(d.mode,d.vid,d.pid) for d in devices],[("mtp","18D1","4EE1")])
        item.Present = False
        self.assertEqual(_windows_devices(client),[])

    @unittest.skipUnless(sys.platform=="win32","Windows provider")
    def test_boundaries(self):
        from adha_pro.core.portable import Portable
        root = Portable(SimpleNamespace(name="Internal"),"Pixel","key")
        self.assertEqual((root/"DCIM"/"photo.jpg").parent.parent,root)
        for name in ("../outside","C:/outside","DCIM/photo:stream","NUL","oops."):
            with self.assertRaises(ValueError):
                root / name
