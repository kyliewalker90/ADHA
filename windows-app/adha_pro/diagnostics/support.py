import json
import platform
import re
import sys
import zipfile
from dataclasses import asdict
from pathlib import Path
from datetime import datetime, timezone

def export_support(destination, station, logs, data_dir, redact=True):
    report = asdict(station)
    secrets = [str(Path.home()), str(data_dir)]
    for device in station.devices:
        if device.serial and len(device.serial) >= 3:
            secrets.append(device.serial)
    if redact:
        for device in report["devices"]:
            device["serial"] = "[redacted]"
        report["env"]["computer_name"] = "[redacted]"
    def clean(text):
        if not redact:
            return text
        for value in sorted(set(secrets), key=len, reverse=True):
            if value:
                text = text.replace(value, "[redacted]")
        return re.sub(r"(?i)(password|token|secret|api[_-]?key)\s*[:=]\s*[^\s,;]+", r"\1=[redacted]", text)
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("environment.json", json.dumps({"created":datetime.now(timezone.utc).isoformat(),"platform":platform.platform(),"python":sys.version,"redacted":redact}, indent=2))
        from .usb_details import details
        z.writestr("usb-hardware.json", clean(json.dumps(details(), indent=2)))
        z.writestr("station.json", clean(json.dumps(report, indent=2)))
        z.writestr("events.json", json.dumps([{**dict(row), "message":clean(row["message"])} for row in logs.recent(5000)], indent=2))
        for name in ("startup-error.log", "application.log", "application.log.1"):
            p = Path(data_dir) / name
            if p.is_file():
                with p.open("rb") as f:
                    f.seek(max(0,p.stat().st_size-2*1024*1024))
                    z.writestr(name, clean(f.read().decode("utf-8",errors="replace")))
        z.writestr("README.txt", "Review all files before sharing. Automated redaction is best effort; logs may contain personal paths or identifiers. No backup archives are included.")
    return str(destination)
