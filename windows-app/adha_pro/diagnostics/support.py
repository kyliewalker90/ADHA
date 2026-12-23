import json
import platform
import re
import sys
import zipfile
from dataclasses import asdict
from pathlib import Path
from datetime import datetime, timezone


def redact_text(text, *, secrets=(), redact=True):
    if not redact:
        return text
    text = str(text)
    for value in sorted(set(str(item) for item in secrets if item), key=len, reverse=True):
        text = text.replace(value, "[redacted]")
    text = re.sub(r"(?i)\b(?:serial(?:number)?|device(?:_?id)?|username|token|api[_-]?key|password|secret)\b\s*[:=]\s*[^\s,;]+",
                  lambda match: match.group(0).split(":")[0].split("=")[0] + "=[redacted]",
                  text)
    text = re.sub(r"(?i)(password|token|secret|api[_-]?key)\s*[:=]\s*[^\s,;]+", r"\1=[redacted]", text)
    text = re.sub(r"(?i)\b[A-Z0-9][A-Z0-9_-]{11,}\b", "[redacted]", text)
    return text


def review_export(station, logs, data_dir, *, include_logs=True):
    return {
        "contents": (
            "environment.json",
            "usb-hardware.json",
            "station.json",
            "events.json",
            *(("startup-error.log", "application.log", "application.log.1") if include_logs else ()),
            "README.txt",
        ),
        "redaction": "Identifiers and detected private paths are redacted; raw logs remain best-effort.",
        "raw_logs_included": bool(include_logs),
        "device_serials": "removed",
        "backups_included": False,
        "customer_contact_included": False,
    }

def export_support(destination, station, logs, data_dir, redact=True, include_logs=True):
    report = asdict(station)
    secrets = [str(Path.home()), str(data_dir), getattr(report["env"], "computer_name", "")]
    if isinstance(report.get("env"), dict):
        secrets.append(report["env"].get("computer_name", ""))
    for device in station.devices:
        if device.serial and len(device.serial) >= 3:
            secrets.append(device.serial)
    if redact:
        for device in report["devices"]:
            device["serial"] = "[redacted]"
        report["env"]["computer_name"] = "[redacted]"
    def clean(text):
        return redact_text(text, secrets=secrets, redact=redact)
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("environment.json", json.dumps({"created":datetime.now(timezone.utc).isoformat(),"platform":platform.platform(),"python":sys.version,"redacted":redact}, indent=2))
        try:
            from .usb_details import details
            hardware = details()
        except Exception:
            hardware = [{"collection": "unavailable", "reason": "USB hardware collection failed"}]
        z.writestr("usb-hardware.json", clean(json.dumps(hardware, indent=2)))
        z.writestr("station.json", clean(json.dumps(report, indent=2)))
        z.writestr("events.json", json.dumps([{**dict(row), "message":clean(row["message"])} for row in logs.recent(5000)], indent=2))
        if include_logs:
            for name in ("startup-error.log", "application.log", "application.log.1"):
                p = Path(data_dir) / name
                if p.is_file():
                    with p.open("rb") as f:
                        f.seek(max(0,p.stat().st_size-2*1024*1024))
                        z.writestr(name, clean(f.read().decode("utf-8",errors="replace")))
        z.writestr("README.txt", "Review all files before sharing. Automated redaction is best effort; logs may contain personal paths or identifiers. No backup archives are included.")
    return str(destination)
