"""Bounded, opt-in local connection-transition flight recorder."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import tempfile

MAX_EVENTS = 2000
MAX_BYTES = 512 * 1024
EVENT_TYPES = {"usb", "transport", "authorization", "diagnostic", "marker", "sampling"}


@dataclass(frozen=True)
class RecorderEvent:
    timestamp: str
    kind: str
    state: str
    detail: str = ""


class FlightRecorder:
    def __init__(self, path: Path, *, max_events: int = MAX_EVENTS):
        self.path = Path(path)
        self.max_events = max(1, min(max_events, MAX_EVENTS))
        self.events = []
        self.recording = False
        self._load()

    def _load(self):
        try:
            info = self.path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
                raise ValueError("Flight recorder file is unsafe or too large.")
            raw = json.loads(self.path.read_text("utf-8"))
            if raw.get("schema") != 1 or not isinstance(raw.get("events"), list):
                raise ValueError("Unrecognized flight recorder format.")
            for row in raw["events"][-self.max_events:]:
                if set(row) != {"timestamp", "kind", "state", "detail"}:
                    raise ValueError("Invalid flight recorder event.")
                event = RecorderEvent(**row)
                if event.kind not in EVENT_TYPES:
                    raise ValueError("Invalid flight recorder event type.")
                self.events.append(event)
        except FileNotFoundError:
            pass

    def start(self):
        self.recording = True

    def stop(self):
        self.recording = False

    def record(self, kind: str, state: str, detail: str = ""):
        if not self.recording:
            return None
        if kind not in EVENT_TYPES:
            raise ValueError("Unknown flight recorder event type.")
        event = RecorderEvent(datetime.now(timezone.utc).isoformat(timespec="seconds"), kind, state, detail[:500])
        self.events.append(event)
        if len(self.events) > self.max_events:
            self.events = self.events[-self.max_events:]
        self.save()
        return event

    def marker(self, text: str):
        return self.record("marker", "technician", text.strip()[:500])

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw = {"schema": 1, "events": [asdict(item) for item in self.events]}
        text = json.dumps(raw, sort_keys=True, indent=2) + "\n"
        if len(text.encode("utf-8")) > MAX_BYTES:
            raise ValueError("Flight recorder disk limit reached.")
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent,
                                         prefix=".adha-flight-", delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, self.path)

    def clear(self):
        self.stop()
        self.events = []
        if self.path.exists():
            self.path.unlink()
