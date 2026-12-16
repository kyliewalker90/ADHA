import json
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from adha_pro.diagnostics import driver_health as health


def node(code=0, *, name="Android ADB Interface", pnp="AndroidUsbDeviceClass", present=True,
         instance=r"USB\VID_18D1&PID_4EE7&MI_01\PRIVATE-SERIAL", service="PRIVATE-SERVICE"):
    return SimpleNamespace(Name=name, DeviceID=instance, PNPClass=pnp, Present=present,
                           ConfigManagerErrorCode=code, Service=service,
                           Status="PRIVATE-STATUS")


class DriverHealthTests(unittest.TestCase):
    def test_reports_expected_codes_and_safe_guidance(self):
        for code, title in {
            10: "failed to start", 28: "matching driver", 31: "did not load",
            39: "could not load", 43: "reported a problem", 48: "blocked", 52: "signature",
        }.items():
            with self.subTest(code=code):
                result = health.from_entities([node(code)])
                self.assertEqual(result.state, "problems")
                problem, = result.problems
                self.assertEqual(problem.code, code)
                self.assertIn(title, problem.title)
                self.assertTrue(problem.action)
        self.assertIn("Keep driver-signature enforcement enabled",
                      health.from_entities([node(52)]).problems[0].action)

    def test_ignores_non_android_or_disconnected_nodes(self):
        result = health.from_entities([
            node(39, name="USB HID Keyboard", pnp="HIDClass"),
            node(28, name="MTP USB Device", pnp="WPD",
                 instance=r"USB\VID_04A9&PID_1234\CAMERA"),
            node(28, name="Android ADB Interface", instance=r"ROOT\FAKE\0000"),
            node(52, present=False),
        ])
        self.assertEqual(result.state, "none_detected")
        self.assertEqual(result.observed, 0)
        self.assertEqual(result.problems, ())

    def test_classifies_android_mtp_and_distinct_fastboot(self):
        result = health.from_entities([
            node(28, name="Pixel MTP", pnp="WPD", instance=r"USB\VID_18D1&PID_4EE1\ONE"),
            node(10, name="Android Bootloader Interface",
                 instance=r"USB\VID_18D1&PID_4EE0\TWO"),
        ])
        self.assertEqual({p.interface for p in result.problems},
                         {"Android file transfer", "Android Fastboot"})

    def test_renamed_samsung_file_transfer_reports_health_and_problems(self):
        for code, state in ((0, "ok"), (43, "problems"), (None, "unknown")):
            with self.subTest(code=code):
                phone = node(code, name="Workshop phone", pnp="Wpd", service="WUDFWpdMtp",
                             instance=r"usb\vid_04e8&pid_6860&mi_00\PRIVATE-PHONE")
                client = SimpleNamespace(Win32_PnPEntity=lambda: [phone, phone])
                result = health.scan_windows(client)
                self.assertEqual((result.state, result.observed), (state, 1))
                self.assertEqual(result.unverified, int(code is None))
                if code == 43:
                    problem, = result.problems
                    self.assertEqual((problem.interface, problem.code), ("Android file transfer", 43))
                else:
                    self.assertEqual(result.problems, ())
                report = json.dumps(result.as_dict())
                for secret in ("Workshop phone", "PRIVATE-PHONE", "04e8", "6860", "WUDFWpdMtp"):
                    self.assertNotIn(secret.casefold(), report.casefold())

    def test_samsung_fallback_requires_mtp_binding_and_does_not_count_siblings(self):
        result = health.from_entities([
            node(43, name="Workshop phone", pnp="WPD", service="WUDFWpdMtp",
                 instance=r"USB\VID_04E8&PID_6860\GONE", present=False),
            node(28, name="USB composite device", pnp="USB", service="dg_ssudbus",
                 instance=r"USB\VID_04E8&PID_6860\COMPOSITE"),
            node(28, name="Samsung USB modem", pnp="Modem", service="Modem",
                 instance=r"USB\VID_04E8&PID_6860&MI_01\MODEM"),
            node(28, name="Portable device", pnp="WPD", service=None,
                 instance=r"USB\VID_04E8&PID_6860\OTHER-WPD"),
            node(28, name="MTP Camera", pnp="WPD", service="WUDFWpdMtp",
                 instance=r"USB\VID_04A9&PID_1234\CAMERA"),
        ])
        self.assertEqual((result.state, result.observed, result.problems), ("none_detected", 0, ()))

    def test_missing_pnp_class_still_reports_an_explicit_phone_name(self):
        result = health.from_entities([
            node(28, name="Pixel 11", pnp=None),
            node(28, name="USB Composite Device", pnp=None,
                 instance=r"USB\VID_18D1&PID_4EE1\COMPOSITE"),
        ])
        self.assertEqual(result.observed, 1)
        self.assertEqual(result.problems[0].interface, "Android USB interface")
        self.assertEqual(result.problems[0].code, 28)

    def test_counts_same_issue_without_disclosing_identifiers(self):
        first = node(52, name="ADB Private owner")
        second = node(52, name="ADB Private owner", instance=r"USB\VID_18D1&PID_4EE7\OTHER")
        report = health.from_entities([first, first, second])
        self.assertEqual(report.observed, 2)
        self.assertEqual(report.problems[0].count, 2)
        support = json.dumps(report.as_dict())
        for value in ("PRIVATE-SERIAL", "PRIVATE-SERVICE", "PRIVATE-STATUS", "Private owner",
                      "OTHER", "VID_", "PID_"):
            self.assertNotIn(value, support)

    def test_empty_unknown_and_healthy_are_distinct(self):
        self.assertEqual(health.from_entities([]).state, "none_detected")
        self.assertEqual(health.from_entities(None).state, "unavailable")
        self.assertEqual(health.from_entities([node()]).state, "ok")
        for entity in (node(None), node(-1), node(True), node(present=None), node("0")):
            result = health.from_entities([entity])
            self.assertEqual(result.state, "unknown")
            self.assertEqual(result.unverified, 1)
        self.assertEqual(health.from_entities([node(29)]).problems[0].code, 29)

    def test_failed_query_is_unavailable_and_exception_stays_private(self):
        def query():
            raise OSError("PRIVATE-USER-PATH")

        report = health.scan_windows(SimpleNamespace(Win32_PnPEntity=query))
        self.assertEqual(report.state, "unavailable")
        self.assertNotIn("PRIVATE", json.dumps(report.as_dict()))

    def test_timeout_does_not_start_another_query(self):
        release = Event()
        called = Event()
        finished = Event()
        attempts = []

        def query():
            attempts.append(1)
            called.set()
            try:
                release.wait(1)
                return [node()]
            finally:
                finished.set()

        client = SimpleNamespace(Win32_PnPEntity=query)
        with patch.object(health, "_SCAN", health.Lock()) as lock:
            try:
                self.assertEqual(health.scan_windows(client, timeout=0.01).state, "unavailable")
                self.assertTrue(called.wait(1))
                self.assertEqual(health.scan_windows(client, timeout=0.01).state, "unavailable")
                self.assertEqual(attempts, [1])
            finally:
                release.set()
                self.assertTrue(finished.wait(1))
                self.assertTrue(lock.acquire(timeout=1))
                lock.release()
