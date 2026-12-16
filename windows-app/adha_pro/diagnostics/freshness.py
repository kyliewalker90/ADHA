"""Track which diagnostic evidence can support current readiness claims."""
from dataclasses import dataclass
from datetime import datetime
from time import monotonic

MAX_AGE_SECONDS = 90


@dataclass(frozen=True)
class ScanEvidence:
    sampled_at: datetime | None = None
    monotonic_at: float | None = None
    failed: bool = False

    @classmethod
    def success(cls):
        return cls(datetime.now().astimezone(), monotonic())

    def with_failure(self):
        return ScanEvidence(self.sampled_at, self.monotonic_at, failed=True)

    def status(self, now=None):
        if self.failed:
            return "failed"
        if self.monotonic_at is None:
            return "not_scanned"
        age = (monotonic() if now is None else now) - self.monotonic_at
        return "stale" if not 0 <= age <= MAX_AGE_SECONDS else "current"

    def label(self, now=None):
        status = self.status(now)
        shown = self.sampled_at.strftime("%H:%M:%S %Z") if self.sampled_at else None
        if status == "failed":
            return "Latest scan failed." + (f" Last successful scan: {shown}." if shown else "")
        if status == "not_scanned":
            return "No completed scan yet."
        if status == "stale":
            return f"Last scan at {shown} is stale. Scan again before acting."
        return f"Scan completed at {shown}."
