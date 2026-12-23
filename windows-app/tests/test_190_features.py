from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from adha_pro.core.apps import (
    application_details,
    list_applications,
    parse_application_inventory,
    require_application_selection,
)
from adha_pro.core.developer_sessions import (
    DeveloperProfiles,
    launch_session,
    parse_command_line,
    plan_session,
)
from adha_pro.core.operation_guard import OperationBusy, OperationTracker
from adha_pro.core.reboot import observe_reboot
from adha_pro.diagnostics.adb_recovery import (
    reconnect_device,
    start_server,
    stop_server,
)
from adha_pro.diagnostics.project_toolchain import (
    assess_project,
    inspect_project,
)
from adha_pro.diagnostics.toolchain import Java, SDK, SDKPackage, ToolchainInventory
from adha_pro.diagnostics.wireless_pairing import (
    WirelessIdentityChanged,
    WirelessPairingError,
    WirelessPairingManager,
    normalize_endpoint,
)
from adha_pro.diagnostics.workflow_readiness import evaluate_workflows
from adha_pro.diagnostics.freshness import ScanEvidence
from adha_pro.core.models import Environment, Station
from adha_pro.plugins.builtins import register_builtins
from adha_pro.plugins.contracts import PluginCategory, PluginError


class ProjectToolchainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "gradle/wrapper").mkdir(parents=True)

    def test_static_metadata_and_versioned_compatibility(self):
        (self.root / "gradle/wrapper/gradle-wrapper.properties").write_text(
            "distributionUrl=https\\://services.gradle.org/distributions/gradle-8.9-bin.zip",
            encoding="utf-8",
        )
        (self.root / "build.gradle.kts").write_text(
            'plugins { id("com.android.application") version "8.7.3" }\n'
            "android { compileSdk = 35; buildToolsVersion = \"35.0.0\" }\n",
            encoding="utf-8",
        )
        requirements = inspect_project(self.root)
        self.assertEqual(
            (requirements.compile_sdk, requirements.build_tools, requirements.gradle, requirements.agp),
            (35, "35.0.0", "8.9", "8.7.3"),
        )
        inventory = ToolchainInventory(
            (),
            SDK(self.root, "fixture", (
                SDKPackage("platforms;android-35", None),
                SDKPackage("build-tools;35.0.0", None),
            )),
            Java(self.root, "fixture", None, "17.0.1", 17, True),
            (),
        )
        result = assess_project(requirements, inventory)
        self.assertTrue(result.compatible)
        self.assertEqual(result.matrix_version, "2026.1")

    def test_incompatible_and_dynamic_metadata_stay_explicit(self):
        (self.root / "gradle/wrapper/gradle-wrapper.properties").write_text(
            "distributionUrl=https://services.gradle.org/distributions/gradle-7.5-bin.zip",
            encoding="utf-8",
        )
        (self.root / "build.gradle").write_text(
            "android { compileSdk = providers.gradleProperty('api').get().toInteger() }\n"
            "buildscript { dependencies { classpath 'com.android.tools.build:gradle:8.7.3' } }\n",
            encoding="utf-8",
        )
        requirements = inspect_project(self.root)
        self.assertIsNone(requirements.compile_sdk)
        self.assertIn("compile SDK", requirements.dynamic)
        inventory = ToolchainInventory(
            (), SDK(self.root, "fixture", ()),
            Java(self.root, "fixture", None, "11", 11, True), (),
        )
        result = assess_project(requirements, inventory)
        self.assertFalse(result.compatible)
        self.assertTrue(any(state == "unknown" for _, state, _ in result.checks))
        supplied = inspect_project(self.root, compile_sdk=35)
        self.assertEqual(supplied.compile_sdk, 35)
        self.assertIn("user-supplied", supplied.source)

    def test_does_not_read_symlinked_build_scripts(self):
        outside = self.root / "outside.gradle"
        outside.write_text("android { compileSdk = 35 }", encoding="utf-8")
        try:
            (self.root / "build.gradle").symlink_to(outside)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.assertIsNone(inspect_project(self.root).compile_sdk)


class ApplicationInventoryTests(unittest.TestCase):
    def test_selected_package_cannot_be_reused_after_device_changes(self):
        application = parse_application_inventory(
            "package:/data/app/base.apk=com.example.app versionCode:1\n",
            "package:com.example.app\n",
        )[0]
        self.assertIs(
            require_application_selection(application, "DEVICE-A", "DEVICE-A"),
            application,
        )
        with self.assertRaisesRegex(ValueError, "belongs to another device"):
            require_application_selection(application, "DEVICE-A", "DEVICE-B")

    def test_parses_user_system_versions_and_search_safe_package_names(self):
        applications = parse_application_inventory(
            "package:/data/app/base.apk=com.example.user versionCode:14\n"
            "package:/system/app/core.apk=com.android.core versionCode:7\n"
            "package:invalid name\n",
            "package:com.example.user\n",
        )
        self.assertEqual(
            [(item.package, item.version_code, item.classification) for item in applications],
            [
                ("com.android.core", 7, "system"),
                ("com.example.user", 14, "user"),
            ],
        )

    def test_uses_selected_executable_serial_and_static_details(self):
        calls = []

        def resolver(_name):
            return Path("C:/chosen/adb.exe"), "selected"

        def runner(args, timeout):
            calls.append(args)
            if "dumpsys" in args:
                return 0, "  versionName=1.2.3\n"
            return 0, "package:/data/app/base.apk\npackage:/data/app/split_config.en.apk\n"

        version, paths = application_details(
            "SERIAL-1", "com.example.app", resolver=resolver, runner=runner
        )
        self.assertEqual(version, "1.2.3")
        self.assertEqual(len(paths), 2)
        self.assertTrue(all(call[0] == "C:\\chosen\\adb.exe" for call in calls))
        with self.assertRaises(ValueError):
            application_details("SERIAL-1", "com.example;app", resolver=resolver, runner=runner)

    def test_inventory_uses_only_the_chosen_serial(self):
        calls = []

        def resolver(_name):
            return Path("/tools/adb"), "selected"

        def runner(args, timeout):
            calls.append(args)
            if "-3" in args:
                return 0, "package:com.example.user\n"
            return 0, "package:/data/app/base.apk=com.example.user versionCode:4\n"

        results = list_applications("DEVICE-A", runner=runner, resolver=resolver)
        self.assertEqual(results[0].classification, "user")
        self.assertTrue(all(args[2] == "DEVICE-A" for args in calls))
        self.assertTrue(all("DEVICE-B" not in args for args in calls))


class OperationAndAdbTests(unittest.TestCase):
    def test_exclusive_host_control_waits_for_active_device_work(self):
        tracker = OperationTracker()
        lease = tracker.begin("transfer")
        with self.assertRaises(OperationBusy):
            tracker.begin("adb-server-stop", exclusive=True)
        lease.release()
        with tracker.begin("adb-server-stop", exclusive=True):
            with self.assertRaises(OperationBusy):
                tracker.begin("device-command")
        self.assertFalse(tracker.busy)

    def test_server_control_requires_ack_and_proves_executable_ownership(self):
        tracker = OperationTracker()
        path = Path("C:/chosen/adb.exe")
        running = []
        calls = []

        def resolver(_name):
            return path, "selected"

        def runner(args, timeout):
            calls.append(args)
            if args[-1] == "version":
                return 0, "Android Debug Bridge version 1.0.41"
            if args[-1] == "start-server":
                running[:] = [path]
                return 0, "started"
            if args[-1] == "kill-server":
                running.clear()
                return 0, ""
            return 0, ""

        process_executables = lambda: tuple(running)
        with self.assertRaisesRegex(ValueError, "Explicitly confirm"):
            stop_server(
                tracker=tracker, acknowledge_disruption=False,
                resolver=resolver, runner=runner, process_executables=process_executables,
            )
        result = start_server(
            tracker=tracker, resolver=resolver, runner=runner,
            process_executables=process_executables,
        )
        self.assertIn("selected tool", result.evidence.ownership)
        stopped = stop_server(
            tracker=tracker, acknowledge_disruption=True,
            resolver=resolver, runner=runner, process_executables=process_executables,
        )
        self.assertEqual(stopped.status, "stopped")
        self.assertTrue(any(call[-1] == "kill-server" for call in calls))

    def test_reconnect_is_serial_scoped(self):
        calls = []
        result = reconnect_device(
            "DEVICE-7",
            tracker=OperationTracker(),
            resolver=lambda _name: (Path("/tools/adb"), "selected"),
            runner=lambda args, timeout: (calls.append(args) or (0, "reconnected")),
        )
        self.assertEqual(result.status, "requested")
        self.assertEqual(calls[0], [str(Path("/tools/adb")), "-s", "DEVICE-7", "reconnect"])


class RebootObservationTests(unittest.TestCase):
    def test_requires_transport_transition_and_same_serial_reacquisition(self):
        route = type(
            "Route", (), {"tool": "adb", "state": "device", "serial": "A", "targets": ("system",)}
        )()
        ticks = {"now": 0}
        responses = iter(("A device", "", "A device"))

        def run(args, timeout):
            return 0, next(responses)

        result = observe_reboot(
            route, "system", timeout=5, interval=1,
            run=run, resolve=lambda _mode: Path("/tools/adb"),
            clock=lambda: ticks["now"],
            wait=lambda delay: ticks.__setitem__("now", ticks["now"] + delay),
        )
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.elapsed_seconds, 2)

    def test_different_serial_never_completes_and_can_time_out(self):
        route = type(
            "Route", (), {"tool": "adb", "state": "device", "serial": "A", "targets": ("system",)}
        )()
        ticks = {"now": 0}
        result = observe_reboot(
            route, "system", timeout=2, interval=1,
            run=lambda args, timeout: (0, "B device"),
            resolve=lambda _mode: Path("/tools/adb"),
            clock=lambda: ticks["now"],
            wait=lambda delay: ticks.__setitem__("now", ticks["now"] + delay),
        )
        self.assertEqual(result.status, "timed_out")
        self.assertIn("different connected phone", result.detail)

    def test_fastbootd_requires_userspace_evidence(self):
        route = type(
            "Route", (), {
                "tool": "adb", "state": "device", "serial": "A",
                "targets": ("fastboot",), "userspace": "no",
            }
        )()
        calls = []

        def run(args, timeout):
            calls.append(args)
            if args[1] == "devices":
                return 0, "A fastboot"
            return 0, "is-userspace: yes"

        result = observe_reboot(route, "fastboot", timeout=2, run=run,
                                resolve=lambda _mode: Path("/tools/fastboot"))
        self.assertEqual(result.status, "completed")
        self.assertTrue(any("is-userspace" in args for args in calls))


class DeveloperSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "project"
        self.sdk = self.root / "sdk"
        self.jdk_a = self.root / "jdk-a"
        self.jdk_b = self.root / "jdk-b"
        for folder in (self.project, self.sdk, self.jdk_a / "bin", self.jdk_b / "bin"):
            folder.mkdir(parents=True, exist_ok=True)
        for home in (self.jdk_a, self.jdk_b):
            java = home / "bin" / ("java.exe" if os.name == "nt" else "java")
            java.write_text("# fixture", encoding="utf-8")
            java.chmod(0o755)

    def test_profiles_run_two_jdks_with_process_only_environment(self):
        profiles = DeveloperProfiles(self.root / "profiles.json")
        first = profiles.save("JDK A", self.project, sdk_dir=self.sdk, jdk_dir=self.jdk_a)
        second = profiles.save("JDK B", self.project, sdk_dir=self.sdk, jdk_dir=self.jdk_b)
        self.assertEqual(len(profiles.list()), 2)
        original_env = {"PATH": "/usr/bin", "JAVA_HOME": "/old"}
        plan_a = plan_session(
            first, ("java", "-version"), base_env=original_env, windows=os.name == "nt"
        )
        plan_b = plan_session(
            second, ("java", "-version"), base_env=original_env, windows=os.name == "nt"
        )
        self.assertTrue(os.path.samefile(
            plan_a.environment["PATH"].split(os.pathsep)[0], self.jdk_a / "bin"
        ))
        self.assertTrue(os.path.samefile(
            plan_b.environment["PATH"].split(os.pathsep)[0], self.jdk_b / "bin"
        ))
        self.assertEqual(original_env, {"PATH": "/usr/bin", "JAVA_HOME": "/old"})
        self.assertTrue(plan_a.conflicts)
        popen = Mock(return_value="process")
        with self.assertRaisesRegex(ValueError, "acknowledge"):
            launch_session(plan_a, popen=popen)
        self.assertEqual(
            launch_session(plan_a, confirm_conflicts=True, popen=popen), "process"
        )
        args, kwargs = popen.call_args
        self.assertTrue(os.path.samefile(
            args[0][0], self.jdk_a / "bin" / ("java.exe" if os.name == "nt" else "java")
        ))
        self.assertEqual(args[0][1:], ["-version"])
        self.assertFalse(kwargs["shell"])
        self.assertTrue(os.path.samefile(kwargs["cwd"], self.project))

    def test_command_parser_and_paths(self):
        self.assertEqual(parse_command_line('java -version', windows=False), ("java", "-version"))
        with self.assertRaises(ValueError):
            plan_session(None, ("java",))
        with self.assertRaises(ValueError):
            parse_command_line("java 'unfinished", windows=False)


class WirelessPairingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "wireless.json"
        self.calls = []
        self.identity = "DEVICE-ONE"

        def resolver(_name):
            return Path("/tools/adb"), "selected"

        def runner(args, timeout):
            self.calls.append(args)
            if "getprop" in args:
                return 0, self.identity
            return 0, "ok"

        self.manager = WirelessPairingManager(self.path, resolver=resolver, runner=runner)

    def test_explicit_pair_connect_disconnect_never_persists_code_or_serial(self):
        result = self.manager.pair("192.0.2.1:37123", "123456", "192.0.2.1:5555")
        self.assertIn("not saved", result)
        self.manager.connect("192.0.2.1:5555")
        self.manager.disconnect("192.0.2.1:5555")
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("123456", raw)
        self.assertNotIn("DEVICE-ONE", raw)
        self.assertEqual(self.manager.list()[0].connected, False)
        self.assertEqual(self.calls[0][-2:], ["192.0.2.1:37123", "123456"])
        self.assertEqual(self.calls[-1][-2:], ["disconnect", "192.0.2.1:5555"])

    def test_changed_identity_disconnects_until_explicit_confirmation(self):
        self.manager.pair("host.local:37000", "654321", "host.local:5555")
        self.manager.connect("host.local:5555")
        previous = self.manager.list()[0].trusted_identity
        self.identity = "DEVICE-TWO"
        with self.assertRaises(WirelessIdentityChanged):
            self.manager.connect("host.local:5555")
        self.assertEqual(self.calls[-1][-2:], ["disconnect", "host.local:5555"])
        self.manager.connect("host.local:5555", confirm_identity_change=True)
        self.assertNotEqual(previous, self.manager.list()[0].trusted_identity)

    def test_rejects_bad_endpoint_code_and_unpaired_connect(self):
        for value in ("host:0", "host:65536", "127.0.0.1", "host:1;command"):
            with self.subTest(value=value), self.assertRaises(WirelessPairingError):
                normalize_endpoint(value)
        with self.assertRaises(WirelessPairingError):
            self.manager.pair("host:1234", "12a456", "host:5678")
        with self.assertRaises(WirelessPairingError):
            self.manager.connect("host:5678")


class ReadinessAndPluginTests(unittest.TestCase):
    def test_workflow_readiness_is_independent_and_evidence_scoped(self):
        station = Station(
            env=Environment(
                platform_tools_installed=False, adb_responds=False, java_installed=False
            )
        )
        ready = evaluate_workflows(
            station, ScanEvidence.success(), file_access_verified=True
        )
        states = {item.workflow: item.status for item in ready}
        self.assertEqual(states["File access"], "ready")
        self.assertEqual(states["Development"], "blocked")
        self.assertIsNotNone(ready[0].sampled_at)
        stale = evaluate_workflows(station, ScanEvidence().with_failure())
        self.assertTrue(all(item.status == "unknown" for item in stale))

    def test_driver_health_requires_explicit_current_evidence(self):
        station = Station()
        unknown = evaluate_workflows(
            station, ScanEvidence.success(), driver_health_state="not-a-state"
        )
        self.assertEqual(unknown[0].status, "unknown")
        verified = evaluate_workflows(
            station, ScanEvidence.success(), driver_health_state="verified"
        )
        self.assertEqual(verified[0].status, "ready")
        blocked = evaluate_workflows(
            station, ScanEvidence.success(), driver_health_state="blocked"
        )
        self.assertEqual(blocked[0].status, "blocked")

    def test_missing_station_keeps_development_evidence_unknown(self):
        assessments = evaluate_workflows(None, ScanEvidence.success())
        development = next(item for item in assessments if item.workflow == "Development")
        self.assertEqual(development.status, "unknown")

    def test_service_mode_requires_observed_service_interface(self):
        from adha_pro.core.models import Device

        no_device = evaluate_workflows(
            Station(), ScanEvidence.success(), service_mode_verified=True
        )
        service = next(item for item in no_device if item.workflow == "Service mode")
        self.assertEqual(service.status, "unknown")
        observed = evaluate_workflows(
            Station(devices=[Device(
                "mtk-preloader", "MediaTek", "", "", "", "", "", "", "", "", "accessible"
            )]),
            ScanEvidence.success(),
            service_mode_verified=True,
        )
        service = next(item for item in observed if item.workflow == "Service mode")
        self.assertEqual(service.status, "ready")

    def test_all_six_builtin_adapters_register_through_trusted_host(self):
        with tempfile.TemporaryDirectory() as temp:
            class FakeServices:
                data_dir = Path(temp)
                tools_dir = Path(temp)

            class FakeApp:
                station = Station()
                services = FakeServices()

            registry = register_builtins(FakeApp())
            categories = {item.category for item in registry.list_registered()}
            self.assertEqual(categories, set(PluginCategory))
            self.assertEqual(
                registry.invoke("adha.vendor-device-provider", "enumerate"), ()
            )
            evidence = registry.invoke(
                "adha.evidence-json", "serialize", {"result": "unknown"}, 1
            )
            self.assertEqual(
                registry.invoke("adha.evidence-json", "parse", evidence, 1),
                {"result": "unknown"},
            )
            finding = registry.invoke(
                "adha.diagnostic-rules", "evaluate",
                {"station": Station(), "workflow": "adb"}, 1,
            )
            self.assertEqual(finding[0]["workflow"], "adb")
            bench = registry.invoke(
                "adha.bench-operations", "inspect_connection", "missing"
            )
            self.assertEqual(bench.status, "unknown")
            from adha_pro.core.casebook import Casebook
            casebook = Casebook(Path(temp) / "repair-cases")
            case = casebook.create("fixture", "approved")
            registry.invoke(
                "adha.bench-operations", "record_marker", case.case_id, "cable changed"
            )
            self.assertEqual(len(casebook.load(case.case_id).notes), 1)
            self.assertIsInstance(
                registry.invoke("adha.toolchain-provider", "inspect"), tuple
            )
            observation = registry.invoke(
                "adha.hardware-checkup", "record_observation",
                "usb-cable", "pass", "manual observation",
            )
            self.assertEqual(observation.source, "technician_reported")
            with self.assertRaises(PluginError):
                registry.invoke("adha.hardware-checkup", "flash", "device")



if __name__ == "__main__":
    unittest.main()
