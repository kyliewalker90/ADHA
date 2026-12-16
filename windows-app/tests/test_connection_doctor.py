from dataclasses import asdict
import unittest
from unittest.mock import patch

from adha_pro.core.models import Device, Station
from adha_pro.diagnostics import probes
from adha_pro.diagnostics.connection_doctor import diagnose


def device(mode, state="", serial="private-serial"):
    return Device(mode, "private-device-name", "private-model", "vendor", "", serial,
                  "", "", "", "private-path", state)


class ConnectionDoctorTests(unittest.TestCase):
    def check(self, devices=(), workflow="adb", checks=None, platform="linux"):
        station = Station(devices=list(devices), connection_checks=(
            {"adb": "ok", "fastboot": "ok"} if checks is None else checks))
        return diagnose(station, workflow, platform)

    def test_no_scan_disconnected_and_tool_failures_are_distinct(self):
        self.assertEqual(self.check(checks={}).state, "not_checked")
        self.assertEqual(self.check().state, "disconnected")
        self.assertEqual(self.check(checks={"adb": "missing", "fastboot": "ok"}).state, "tool_missing")
        self.assertEqual(self.check(checks={"adb": "failed", "fastboot": "ok"}).state, "tool_failed")

    def test_adb_distinguishes_normal_and_alternate_states(self):
        states = {"device": "authorized", "unauthorized": "unauthorized", "offline": "offline",
                  "recovery": "recovery", "sideload": "sideload"}
        for state, expected in states.items():
            with self.subTest(state=state):
                finding = self.check([device("adb", state)])
                self.assertEqual(finding.state, expected)
                self.assertEqual(finding.ready, state == "device")

    def test_mtp_not_proof_available_and_adb_not_required(self):
        detected = self.check([device("mtp")], "files", {"adb": "missing", "fastboot": "missing"})
        self.assertEqual(detected.state, "mtp_only")
        self.assertFalse(detected.ready)
        self.assertIn("ADB executable was not found.", detected.evidence)
        self.assertIn("not required", " ".join(detected.next_steps))
        self.assertEqual(self.check([device("adb", "device")], "files").state, "no_file_transfer")

    def test_fastboot_transport_is_not_flashing_approval(self):
        finding = self.check([device("fastboot", "fastboot")], "fastboot")
        self.assertEqual(finding.state, "fastboot")
        self.assertTrue(finding.ready)
        self.assertIn("does not verify", " ".join(finding.next_steps))
        self.assertFalse(self.check([device("fastboot", "fastboot")], "files").ready)

    def test_multiple_relevant_targets_and_duplicate_interfaces(self):
        one = device("adb", "device")
        self.assertEqual(self.check([one, one]).state, "authorized")
        finding = self.check([one, device("adb", "unauthorized", "another-private-device")])
        self.assertEqual(finding.state, "multiple_targets")
        self.assertFalse(finding.ready)
        self.assertNotIn("another-private-device", str(asdict(finding)))
        self.assertNotIn("private-path", str(asdict(finding)))
        self.assertNotIn("private-device-name", str(asdict(finding)))

    def test_permissions_steps_match_platform(self):
        linux = self.check([device("adb", "USB access unavailable")])
        self.assertEqual(linux.state, "usb_access_denied")
        self.assertIn("udev", " ".join(linux.next_steps))
        windows = self.check(workflow="fastboot", checks={"fastboot": "access_denied"}, platform="win32")
        self.assertEqual(windows.state, "usb_access_denied")
        self.assertIn("signed", " ".join(windows.next_steps))
        self.assertNotIn("udev", " ".join(windows.next_steps))

    def test_usb_only_and_service_mode_never_report_ready(self):
        self.assertEqual(self.check([device("usb")], "files").state, "usb_only")
        self.assertEqual(self.check([device("edl")], "fastboot").state, "service_mode")

    def test_exact_probes_redact_subprocess_errors_and_track_each_tool(self):
        with patch.object(probes, "platform_tool", side_effect=["/opt/vetted/adb", None]), \
                patch.object(probes, "run_cmd", return_value=(1, "error: permission denied for private-serial")) as run, \
                patch.object(probes.sys, "platform", "linux"), patch.object(probes, "_linux_usb_devices", return_value=[]):
            evidence = {}
            self.assertEqual(probes.device_probe(connection_checks=evidence), [])
        self.assertEqual(evidence, {"adb": "access_denied", "fastboot": "missing"})
        run.assert_called_once_with(["/opt/vetted/adb", "devices", "-l"])

    def test_environment_version_resolves_same_effective_binary_as_probe(self):
        with patch.object(probes, "platform_tool", side_effect=["bundled-adb", "bundled-fastboot"]), \
                patch.object(probes.shutil, "which", return_value=None), \
                patch.object(probes, "run_cmd", return_value=(0, "version 1.2")) as run:
            env = probes.environment_probe()
        self.assertTrue(env.platform_tools_installed)
        self.assertTrue(env.adb_responds)
        self.assertTrue(env.fastboot_responds)
        self.assertFalse(env.platform_tools_on_path)
        self.assertEqual([call.args[0] for call in run.call_args_list[:2]],
                         [["bundled-adb", "version"], ["bundled-fastboot", "--version"]])

    def test_fastboot_ignores_unknown_serial_permission_placeholder(self):
        self.assertEqual(probes._parse_fastboot("???????????? fastboot"), [])
        result = self.check([device("fastboot", "fastboot")], "fastboot", {"fastboot": "access_denied"})
        self.assertEqual(result.state, "usb_access_denied")
        self.assertFalse(result.ready)
