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

    def test_google_without_file_transfer(self):
        from adha_pro.diagnostics.probes import _google_usb_devices
        ids = [r"USB\VID_18D1&PID_4EE7\ABC",r"USB\VID_18D1&PID_4EE7&MI_00\child",
               r"USB\VID_1234&PID_4EE7\other"]
        devices = list(_google_usb_devices(ids, []))
        self.assertEqual([(d.mode,d.pid,d.serial) for d in devices],[("usb","4EE7","ABC")])
        self.assertEqual(list(_google_usb_devices(ids,devices)),[])
        self.assertEqual(list(_google_usb_devices([],[])),[])

    def test_google_with_storage(self):
        from adha_pro.diagnostics.probes import _google_usb_devices
        path = r"USB\VID_18D1&PID_4EE1\ABC"
        entity = SimpleNamespace(Name="Pixel",PNPClass="WPD",DeviceID=path,Present=True)
        mtp = _windows_devices(SimpleNamespace(Win32_PnPEntity=lambda:[entity]))
        self.assertEqual(list(_google_usb_devices([path],mtp)),[])
