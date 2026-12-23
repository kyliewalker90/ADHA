import tempfile
import unittest
import zipfile
from pathlib import Path
from adha_pro.core.models import Station, Device
from adha_pro.database.store import LogStore
from adha_pro.diagnostics.support import export_support

class SupportTests(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logs = LogStore(root / "adha.sqlite")
            station = Station()
            station.devices.append(Device("mtp","Pixel","","","","SERIAL123","","18d1","",""))
            logs.add("connection","SERIAL123 connected")
            with self.assertLogs(level="ERROR"):
                logs.add("error","password=private")
            (root/"application.log").write_text("SERIAL123")
            (root/"private.adhaenc").write_bytes(b"private")
            dest = root/"support.zip"
            export_support(dest,station,logs,root)
            with zipfile.ZipFile(dest) as z:
                self.assertNotIn("private.adhaenc",z.namelist())
                self.assertNotIn("SERIAL123",z.read("events.json").decode())
                self.assertNotIn("password=private",z.read("events.json").decode())
                self.assertNotIn("SERIAL123",z.read("application.log").decode())

    def test_export_review_and_optional_raw_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logs = LogStore(root / "adha.sqlite")
            station = Station()
            station.devices.append(Device("adb", "phone", "", "", "", "SECRET-SERIAL", "", "", "", "", "device"))
            logs.add("activity", "username=C:/Users/Private token=PLANTEDTOKEN123")
            (root / "application.log").write_text("C:/Users/Private SECRET-SERIAL", encoding="utf-8")
            dest = root / "reviewed.zip"
            export_support(dest, station, logs, root, include_logs=False)
            with zipfile.ZipFile(dest) as archive:
                self.assertNotIn("application.log", archive.namelist())
                event_text = archive.read("events.json").decode("utf-8")
                for secret in ("C:/Users/Private", "SECRET-SERIAL", "PLANTEDTOKEN123"):
                    self.assertNotIn(secret, event_text)
