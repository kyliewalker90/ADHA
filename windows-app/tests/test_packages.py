from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from adha_pro.installers.packages import (
    DRIVER_PACKAGE,
    PACKAGE_INFS,
    PackageInstaller,
    bundle_dir,
    format_install_result,
    signature_blocked,
)
from adha_pro.diagnostics.probes import classify_drivers
from adha_pro.installers.mtktool import mtk_invocation
from adha_pro.installers.signing import ensure_catalog_file


class LocalPackageTests(unittest.TestCase):
    def test_bundle_contains_the_infs(self) -> None:
        root = bundle_dir()
        self.assertTrue((root / "mediatek" / "usbvcom.inf").is_file())
        self.assertTrue((root / "mediatek" / "usb2ser_Win7.inf").is_file())
        self.assertIn("USB\\VID_0E8D&PID_2000", (root / "mediatek" / "usb2ser_Win7.inf").read_text(encoding="utf-8"))
        self.assertIn("USB\\VID_05C6&PID_9008", (root / "qualcomm" / "qcusbser.inf").read_text(encoding="utf-8"))
        self.assertIn("USB\\VID_04E8&PID_685D", (root / "samsung" / "ssudbus.inf").read_text(encoding="utf-8"))
        self.assertIn("USB\\VID_18D1&PID_4EE0", (root / "google" / "android_winusb.inf").read_text(encoding="utf-8"))
        self.assertTrue((root / "google" / "amd64" / "winusbcoinstaller2.dll").is_file())
        msi = root / "usbdk" / "UsbDk_1.0.22_x64.msi"
        self.assertTrue(msi.is_file())
        self.assertGreater(msi.stat().st_size, 1_000_000)

    def test_copy_local_stages_both_packages(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            installer = PackageInstaller(root / "repo", root / "tools")
            for package_id, inf in (
                ("mediatek", "usb2ser_Win7.inf"),
                ("qualcomm", "qcusbser.inf"),
                ("vcom", "usbvcom.inf"),
                ("samsung", "ssudbus.inf"),
                ("usbdk", "UsbDk_1.0.22_x64.msi"),
                ("google-usb", "android_winusb.inf"),
            ):
                ok, note = installer.copy_local(package_id)
                self.assertTrue(ok, note)
                self.assertTrue(any((root / "repo").rglob(inf)))
            self.assertTrue((root / "repo" / "google" / "amd64" / "winusbcoinstaller2.dll").is_file())
            self.assertEqual(PACKAGE_INFS["mediatek"], ("usbvcom.inf", "usb2ser_Win7.inf"))
            self.assertEqual(DRIVER_PACKAGE["samsung"], "samsung")
            self.assertEqual(DRIVER_PACKAGE["usbdk"], "usbdk")
            self.assertEqual(DRIVER_PACKAGE["mtk-preloader"], "vcom")

    def test_unsigned_inf_is_explained(self) -> None:
        raw = "usbvcom.inf: exit 3758096943\nThe third-party INF does not contain digital signature information."
        self.assertTrue(signature_blocked(raw))
        ok, note = format_install_result(False, raw)
        self.assertFalse(ok)
        self.assertIn("not signed", note)
        self.assertIn("press 7", note)

    def test_catalog_directive_is_added_once(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            inf = Path(folder) / "usbvcom.inf"
            inf.write_text("[Version]\nDriverVer=11/02/2025,3.0.1632.0\n\n[Strings]\n", encoding="ascii")
            self.assertEqual(ensure_catalog_file(inf), "usbvcom.cat")
            self.assertEqual(ensure_catalog_file(inf), "usbvcom.cat")
            self.assertEqual(inf.read_text(encoding="ascii").lower().count("catalogfile="), 1)

    def test_store_inf_name_counts_as_installed(self) -> None:
        sample = "Original Name:     usbvcom.inf\nProvider Name:     ADHA Local\nOriginal Name:     usb2ser_Win7.inf\n"
        drivers = {item.id: item for item in classify_drivers(sample, "usbser.sys")}
        self.assertEqual(drivers["mtk-vcom"].status, "installed")
        self.assertEqual(drivers["mtk-vcom"].inf, "usbvcom.inf")
        self.assertEqual(drivers["mtk-preloader"].status, "installed")
        self.assertEqual(drivers["qualcomm"].status, "missing")

    def test_mtkclient_is_bundled(self) -> None:
        args, root, env = mtk_invocation(["printgpt"])
        self.assertTrue(str(args[1]).endswith("mtk.py"))
        self.assertEqual(args[2], "printgpt")
        self.assertTrue((root / "mtkclient").is_dir())
        self.assertIn(str(root), env["PYTHONPATH"])


if __name__ == "__main__":
    unittest.main()
