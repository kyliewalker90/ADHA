from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from adha_pro.core.models import Device, Environment, Station
from adha_pro.diagnostics.freshness import MAX_AGE_SECONDS, ScanEvidence
from adha_pro.main import main
from adha_pro.ui.readiness import render_readiness


class ReadinessIntegrationTests(unittest.TestCase):
    def test_scan_evidence_expires_and_failure_is_not_current(self):
        evidence = ScanEvidence(datetime(2026, 1, 1, tzinfo=timezone.utc), 10)
        self.assertEqual(ScanEvidence().status(0), "not_scanned")
        self.assertEqual(evidence.status(11), "current")
        self.assertEqual(evidence.status(10 + MAX_AGE_SECONDS + 1), "stale")
        self.assertEqual(evidence.status(9), "stale")
        self.assertEqual(evidence.with_failure().status(11), "failed")
        self.assertIn("Last successful scan", evidence.with_failure().label(11))

    def test_readiness_offers_scan_but_does_not_interpret_stale_evidence(self):
        app = SimpleNamespace(_host=object(), _scan_evidence=ScanEvidence(), _scan_busy=False,
                              _doctor_workflow="adb", scan=lambda: None)
        module = "adha_pro.ui.readiness"
        with patch(module + "._card"), patch(module + "._line") as line, \
                patch(module + ".ctk.CTkFrame"), patch(module + ".ctk.CTkButton"), \
                patch(module + ".ctk.CTkOptionMenu"), \
                patch("adha_pro.diagnostics.connection_doctor.diagnose") as diagnose:
            render_readiness(app)
            diagnose.assert_not_called()
        self.assertTrue(any("Start with a fresh scan" in call.args[1] for call in line.call_args_list))

    def test_cli_reports_workflow_without_station_serial(self):
        station = Station(
            devices=[Device("adb", "Private display name", "", "", "", "PRIVATE-SERIAL", "",
                            "", "", "", "device")],
            env=Environment(os_name="Linux", adb_responds=True),
            connection_checks={"adb": "ok"},
        )
        out = StringIO()
        with patch("sys.argv", ["adha-pro", "--doctor", "adb"]), \
                patch("adha_pro.diagnostics.probes.scan_station", return_value=(station, "raw private note")), \
                patch("adha_pro.main._pywin32_dlls"), patch("adha_pro.main.os.umask"), redirect_stdout(out):
            self.assertEqual(main(), 0)
        self.assertEqual(json.loads(out.getvalue())["state"], "authorized")
        self.assertNotIn("PRIVATE-SERIAL", out.getvalue())
        self.assertNotIn("Private display name", out.getvalue())
        self.assertNotIn("raw private note", out.getvalue())

    def test_cli_unknown_argument_does_not_scan(self):
        out = StringIO()
        with patch("sys.argv", ["adha-pro", "--doctor", "unknown"]), \
                patch("adha_pro.diagnostics.probes.scan_station") as scan, \
                patch("adha_pro.main._pywin32_dlls"), patch("adha_pro.main.os.umask"), redirect_stderr(out):
            self.assertEqual(main(), 2)
        self.assertIn("adb|fastboot|files", out.getvalue())
        scan.assert_not_called()


if __name__ == "__main__":
    unittest.main()
