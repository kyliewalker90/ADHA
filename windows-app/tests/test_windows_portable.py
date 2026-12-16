import sys
import unittest
from unittest.mock import patch, MagicMock
import hashlib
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


@unittest.skipUnless(sys.platform == "win32", "Windows provider")
class PortableProviderTests(unittest.TestCase):
    def test_reopen_root_uses_filter_overload(self):
        from adha_pro.core import portable
        folder = SimpleNamespace(name="Internal storage")
        info = SimpleNamespace(id="test-usb", name="Demo phone")
        key = hashlib.sha256(info.id.encode()).hexdigest()[:20]
        with patch.object(portable, "DeviceInformation") as devices, \
                patch.object(portable, "StorageDevice") as storage, \
                patch.object(portable, "wait", side_effect=lambda result: result):
            devices.find_all_async.return_value = [info]
            storage.get_device_selector.return_value = "test-filter"
            storage.from_id.return_value.get_folders_async.return_value = [folder]
            self.assertIs(portable.reopen(f"mtp://{key}/Internal storage").folder, folder)
            devices.find_all_async.assert_called_once_with("test-filter", [])
            devices.find_all_async.return_value = []
            with self.assertRaises(OSError):
                portable.reopen(f"mtp://{key}/Internal storage")

    def test_unavailable_metadata_uses_stream_size(self):
        from adha_pro.core import portable
        file = portable.Portable(SimpleNamespace(name="Storage"), "Phone", "key") / "test"
        with patch.object(file, "item") as item, patch.object(file, "open") as stream:
            item.return_value.get_basic_properties_async.side_effect = OSError(0, "WPD", None, -2147467259)
            stream.return_value.__enter__.return_value.stream.size = 42
            self.assertEqual(file.stat().st_size, 42)
            stream.assert_called_once_with("rb")

    def test_stale_handle_requires_matching_readback(self):
        from adha_pro.core import portable
        from io import BytesIO
        from winrt.windows.storage.streams import InMemoryRandomAccessStream
        for contents, code, success in [(b"sample", -2147023728, True),
                                        (b"broken", -2147023728, False),
                                        (b"sample", -2147024891, False)]:
            with self.subTest(code=code, success=success):
                destination = MagicMock()
                destination.open.return_value = BytesIO(contents)
                file = MagicMock()
                stream = InMemoryRandomAccessStream()
                with patch.object(portable, "wait", return_value=stream):
                    out = portable.Stream(file, True, destination)
                out.write(b"sample")
                out.stream = MagicMock(wraps=stream)
                out.stream.flush_async.side_effect = OSError(0, "provider error", None, code)
                if success:
                    out.close()
                    destination.open.assert_called_once_with("rb")
                else:
                    with self.assertRaises(OSError):
                        out.close()
                out.stream.close.assert_called_once()
