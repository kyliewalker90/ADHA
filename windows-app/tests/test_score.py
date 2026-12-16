import tempfile
import unittest
from pathlib import Path

from adha_pro.core.models import Device, Driver, Environment, Station
from adha_pro.core.score import evaluate, readiness_label
from adha_pro.database.store import LogStore
from adha_pro.reports.exporters import write_pdf


def driver(driver_id: str, name: str, status: str = "installed", signature: str = "signed", binding: str = "ok") -> Driver:
    return Driver(driver_id, name, "1", "Vendor", "2026-01-01", signature, status, "x.inf", binding)


class ScoreTests(unittest.TestCase):
    def test_labels(self) -> None:
        self.assertEqual(readiness_label(95), "Few host issues detected")
        self.assertEqual(readiness_label(75), "Minor Issues")
        self.assertEqual(readiness_label(50), "Driver Problems")
        self.assertEqual(readiness_label(25), "Serious Conflicts")

    def test_standard_user_and_optional_java_do_not_lower_host_score(self) -> None:
        env = Environment(os_name="Windows", python_installed=True, python_on_path=True,
                          platform_tools_installed=True, platform_tools_on_path=True, libusb_ok=True)
        result = evaluate(Station(env=env))
        self.assertEqual(result.score, 100)
        self.assertNotIn("Flash", result.label)

    def test_generic_preloader_warning(self) -> None:
        station = Station(
            drivers=[
                driver("mtk-preloader", "MediaTek Preloader", "conflict", "invalid", "USB Serial Device (usbser.sys)")
            ],
            devices=[Device("mtk-preloader", "Redmi", "23021", "Xiaomi", "14", "x", "unknown", "0E8D", "2000", "COM3")],
            env=Environment(python_installed=True, python_on_path=True, platform_tools_installed=True, platform_tools_on_path=True, is_admin=True, libusb_ok=True, java_installed=True, usbdk_service="running"),
        )
        result = evaluate(station)
        self.assertTrue(any(item.title.startswith("MediaTek Preloader device is currently assigned") for item in result.conflicts))

    def test_multiple_adb_warning(self) -> None:
        station = Station(
            drivers=[driver("adb", "ADB Driver")],
            extra_adb=["Samsung Android ADB Interface", "ClockworkMod Android Interface"],
            env=Environment(python_installed=True, python_on_path=True, platform_tools_installed=True, platform_tools_on_path=True, is_admin=True, libusb_ok=True, java_installed=True, usbdk_service="running"),
        )
        result = evaluate(station)
        self.assertTrue(any("Multiple ADB interfaces" in item.title for item in result.conflicts))

    def test_pdf_and_sqlite(self) -> None:
        station = Station(env=Environment(is_admin=True, libusb_ok=True, python_installed=True, python_on_path=True, platform_tools_installed=True, platform_tools_on_path=True, java_installed=True))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "report.pdf"
            write_pdf(pdf, station)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF-1.4"))
            store = LogStore(root / "adha.sqlite")
            store.add("activity", "scan")
            store.add("install", "platform-tools")
            rows = store.recent()
            self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
