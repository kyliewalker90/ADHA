import tempfile
import unittest
import zipfile
from pathlib import Path

from adha_pro.core.casebook import Casebook
from adha_pro.core.repair import classify_repair
from adha_pro.diagnostics.device_interfaces import map_interfaces
from adha_pro.diagnostics.flight_recorder import FlightRecorder
from adha_pro.diagnostics import health_baseline
from adha_pro.core.models import Device, Station


class OneEightFiveModuleTests(unittest.TestCase):
    def test_interface_map_keeps_two_devices_separate(self):
        station = Station(devices=[
            Device("adb", "Pixel", "", "", "", "SERIAL-A", "", "", "", "", "device"),
            Device("adb", "Galaxy", "", "", "", "SERIAL-B", "", "", "", "", "unauthorized"),
            Device("mtp", "Galaxy MTP", "", "", "", "SERIAL-B", "", "", "", "", ""),
        ])
        findings = map_interfaces(station)
        self.assertEqual(len(findings), 3)
        self.assertEqual({item.serial_key for item in findings}, {"serial-a", "serial-b"})
        self.assertIn("MTP/file transfer", {item.interface for item in findings})

    def test_repair_is_not_fixed_by_installer_success_alone(self):
        before = type("Evidence", (), {"binding": "wrong", "problem_code": 28})()
        wrong = type("Evidence", (), {"binding": "wrong", "problem_code": 28})()
        outcome = classify_repair("success", before, wrong, "ADB")
        self.assertEqual(outcome.status, "no observed change")
        fixed = type("Evidence", (), {"binding": "ADB composite", "problem_code": 0})()
        outcome = classify_repair("success", before, fixed, "ADB")
        self.assertEqual(outcome.status, "verified improvement")
        unknown = type("Evidence", (), {"binding": "unknown", "problem_code": None})()
        self.assertEqual(classify_repair("success", before, unknown, "ADB").status, "unverified")

    def test_flight_recorder_bounds_orders_and_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorder = FlightRecorder(Path(tmp) / "flight.json", max_events=3)
            recorder.start()
            recorder.record("usb", "arrival")
            recorder.marker("changed cable")
            recorder.record("authorization", "authorized")
            recorder.record("diagnostic", "rescan")
            self.assertEqual(len(recorder.events), 3)
            recorder.stop()
            self.assertIsNone(recorder.record("usb", "removal"))
            reopened = FlightRecorder(recorder.path)
            self.assertEqual([row.kind for row in reopened.events],
                             ["marker", "authorization", "diagnostic"])
            reopened.clear()
            self.assertFalse(reopened.path.exists())

    def test_casebook_resumes_exports_and_isolates_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book = Casebook(root / "cases")
            case = book.create("Intermittent ADB disconnect", "approved")
            case = book.update(case, notes=("switched port",),
                               evidence=("baseline-1", "flight-1"),
                               actions=("reinstalled signed package",),
                               checklist=(("fresh rescan", True),))
            reopened = book.load(case.case_id)
            self.assertEqual(reopened.notes, ("switched port",))
            destination = root / "case.zip"
            book.export(case.case_id, destination)
            with zipfile.ZipFile(destination) as archive:
                self.assertIn(f"{case.case_id}.json", archive.namelist())
                self.assertNotIn("other-case", archive.read(f"{case.case_id}.json").decode())
            closed = book.close(reopened)
            self.assertEqual(closed.status, "closed")

    def test_named_baselines_are_separate_and_corrupt_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = health_baseline.Baseline(
                "2026-12-20T00:00:00+00:00", "Windows", False, (), (
                    ("adb", health_baseline.ToolHealth("ready", "35.0.1")),))
            after = health_baseline.Baseline(
                "2026-12-21T00:00:00+00:00", "Windows", False, (), (
                    ("adb", health_baseline.ToolHealth("not responding")),))
            first = health_baseline.save_named(root, "Before repair", before)
            health_baseline.save_named(root, "After repair", after)
            self.assertEqual(health_baseline.load_named(root, "Before repair"), before)
            self.assertEqual(len(health_baseline.list_named(root)), 2)
            (root / "health-baselines" / "bad.json").write_text("{bad")
            self.assertEqual(len(health_baseline.list_named(root)), 2)
            self.assertTrue(health_baseline.delete_named(root, "Before repair"))
            self.assertIsNone(health_baseline.load_named(root, "Before repair"))
            self.assertTrue(first.parent.name == "health-baselines")
