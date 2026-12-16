import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adha_pro.core.models import Driver, Environment, Station
from adha_pro.diagnostics import health_baseline as health


def driver(category, status="installed", version="1.2.3", signature="signed"):
    return Driver(
        category, "Private workstation driver name", version, "Private vendor",
        "1999-09-09", signature, status, "C:/Users/Kylie/private.inf", "USB\\VID_0010&PID_0003",
    )


def station(drivers=(), *, platform="Windows", **settings):
    fields = dict(
        os_name=platform + " 11 private build", computer_name="private workstation",
        python_installed=True, python_on_path=True, python_version="3.12.10",
        platform_tools_installed=True, platform_tools_on_path=True, platform_tools_version="1.0.41",
        adb_responds=True, fastboot_responds=True, java_installed=True,
        java_version='openjdk version "17.0.8"', libusb_ok=True, usbdk_service="running",
    )
    fields.update(settings)
    return Station(
        drivers=list(drivers), extra_adb=["secret adb device"], unsigned_extras=["private vendor"],
        devices=[object()], env=Environment(**fields),
    )


class HealthBaselineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name, "health-baseline.json")

    def test_safe_capture_and_roundtrip(self):
        current = health.capture(station([
            driver("adb"), driver("fastboot", signature="private secret"),
            driver("Unknown hardware id", version="99.99"),
        ], java_version='openjdk version "17.0.8" C:/Users/private'))
        health.save(self.path, current)
        self.assertEqual(health.load(self.path), current)
        raw = self.path.read_text("utf-8")
        for rejected in ("private", "VID", "PID", "workstation", "99.99", "1.2.3", "17.0.8\" C:"):
            self.assertNotIn(rejected.casefold(), raw.casefold())
        self.assertEqual(set(dict(current.drivers)), {"adb", "fastboot"})
        self.assertEqual(dict(current.drivers)["fastboot"].signature, "unknown")
        self.assertEqual(dict(current.tools)["java"].version, "17.0.8")
        self.assertEqual(dict(current.tools)["python"].version, "3.12.10")

    def test_report_added_removed_changed_and_worsened_readiness(self):
        before = health.capture(station([
            driver("adb"), driver("fastboot", "missing"), driver("mtk-preloader", "outdated"),
        ]))
        after = health.capture(station([
            driver("adb", "missing"), driver("fastboot"), driver("mtk-preloader", "conflict", signature="invalid"),
        ], python_on_path=False, adb_responds=False))
        report = health.compare(before, after)
        self.assertIn("Added: Fastboot driver (installed).", report.drivers)
        self.assertIn("Removed or no longer detected: ADB driver (reported missing).", report.drivers)
        self.assertTrue(any("Changed: MediaTek Preloader" in msg for msg in report.drivers))
        self.assertTrue(any("Worsened: MediaTek Preloader" in msg for msg in report.issues))
        self.assertTrue(any("New issue: Python" in msg for msg in report.issues))
        self.assertTrue(any("New issue: ADB" in msg for msg in report.issues))

    def test_missing_coverage_is_not_removal(self):
        before = health.capture(station([driver("adb"), driver("fastboot")]))
        for snapshot in (
            health.capture(station([driver("fastboot")])),
            health.capture(station([driver("adb", "missing"), driver("fastboot", "missing")])),
            health.capture(station([])),
            health.capture(station([driver("adb", "missing"), driver("fastboot")]), inventory_available=False),
            health.capture(station([driver("adb", "missing"), driver("adb"), driver("fastboot")])),
        ):
            with self.subTest(snapshot=snapshot):
                report = health.compare(before, snapshot)
                self.assertEqual(report.drivers, ())
                self.assertTrue(report.notes)
        report = health.compare(before, health.capture(station([driver("adb")], platform="Linux")))
        self.assertEqual(report.drivers, ())
        self.assertTrue(report.notes)

    def test_actual_versions_compare_only_when_both_known(self):
        before = health.capture(station([driver("adb", version="1.2.0")], platform="Linux"))
        changed = health.capture(station([driver("adb", version="1.2.1")], platform="Linux"))
        report = health.compare(before, changed)
        self.assertEqual(report.drivers, ("Changed: ADB driver (version 1.2.0 → 1.2.1).",))
        unknown = health.capture(station([driver("adb", version="C:/Users/Kylie"), driver("odd")], platform="Linux"))
        self.assertEqual(health.compare(before, unknown).drivers, ())

    def test_create_replace_and_delete_are_separate(self):
        before = health.capture(station([driver("adb")]))
        after = health.capture(station([driver("fastboot")]))
        self.assertIsNone(health.load(self.path))
        health.save(self.path, before)
        with self.assertRaises(FileExistsError):
            health.save(self.path, after)
        self.assertEqual(health.load(self.path), before)
        health.save(self.path, after, replace=True)
        self.assertEqual(health.load(self.path), after)
        health.delete(self.path)
        self.assertIsNone(health.load(self.path))
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_replace_failure_preserves_original_and_removes_staging_file(self):
        before = health.capture(station([driver("adb")]))
        after = health.capture(station([driver("fastboot")]))
        health.save(self.path, before)
        with patch.object(health.os, "replace", side_effect=PermissionError("not allowed")):
            with self.assertRaises(PermissionError):
                health.save(self.path, after, replace=True)
        self.assertEqual(health.load(self.path), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_strict_schema_rejects_unknown_fields_statuses_and_times(self):
        health.save(self.path, health.capture(station([driver("adb")])))
        valid = json.loads(self.path.read_text("utf-8"))
        for path, value in [
            (("schema",), True),
            (("schema",), 2),
            (("captured_at",), "2026-02-31T00:00:00+00:00"),
            (("captured_at",), "2026-01-01T00:00:00"),
            (("captured_at",), "9999-01-01T00:00:00+00:00"),
            (("platform",), ["Windows"]),
            (("inventory_available",), False),
            (("drivers", "adb", "status"), []),
            (("drivers", "adb", "serial"), "1234"),
            (("drivers", "adb", "version"), "C:/Users/Kylie"),
            (("tools", "Unknown tool"), {"status": "ready", "version": ""}),
        ]:
            with self.subTest(path=path, value=value):
                draft = json.loads(json.dumps(valid))
                record = draft
                for field in path[:-1]:
                    record = record[field]
                record[path[-1]] = value
                self.path.write_text(json.dumps(draft), "utf-8")
                with self.assertRaises(ValueError):
                    health.load(self.path)
        self.path.write_text('{"schema":1,"schema":1}', "utf-8")
        with self.assertRaises(ValueError):
            health.load(self.path)
        self.path.write_bytes(b" " * (health.MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "too large"):
            health.load(self.path)

    def test_symlink_not_read_or_modified(self):
        outside = self.path.with_name("not-a-baseline")
        outside.write_bytes(b"unrelated")
        try:
            self.path.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable for this user")
        state = health.capture(station([driver("adb")]))
        for action in (
            lambda: health.load(self.path),
            lambda: health.save(self.path, state),
            lambda: health.save(self.path, state, replace=True),
            lambda: health.delete(self.path),
        ):
            with self.assertRaisesRegex(ValueError, "regular file"):
                action()
        self.assertEqual(outside.read_bytes(), b"unrelated")
        self.assertTrue(self.path.is_symlink())

    def test_capture_demands_a_completed_scan(self):
        with self.assertRaisesRegex(ValueError, "Run a readiness scan"):
            health.capture(Station())
