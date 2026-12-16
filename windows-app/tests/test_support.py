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
