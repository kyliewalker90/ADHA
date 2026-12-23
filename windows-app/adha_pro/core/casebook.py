"""Local repair jobs and case-scoped evidence links."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import tempfile
import zipfile


@dataclass(frozen=True)
class RepairCase:
    case_id: str
    symptom: str
    authorization: str
    notes: tuple[str, ...]
    evidence: tuple[str, ...]
    actions: tuple[str, ...]
    checklist: tuple[tuple[str, bool], ...]
    status: str
    created_at: str
    updated_at: str


class Casebook:
    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def create(self, symptom: str, authorization: str) -> RepairCase:
        if not symptom.strip():
            raise ValueError("A reported symptom is required.")
        if authorization not in {"approved", "declined"}:
            raise ValueError("Work authorization must be approved or declined.")
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        case = RepairCase(secrets.token_hex(8), symptom.strip()[:2000],
                          authorization, (), (), (), (), "open", stamp, stamp)
        self.save(case)
        return case

    def save(self, case: RepairCase):
        raw = asdict(case)
        raw["notes"] = list(case.notes)
        raw["evidence"] = list(case.evidence)
        raw["actions"] = list(case.actions)
        raw["checklist"] = [list(item) for item in case.checklist]
        path = self.directory / f"{case.case_id}.json"
        text = json.dumps(raw, sort_keys=True, indent=2) + "\n"
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.directory,
                                         prefix=".adha-case-", delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        return path

    def load(self, case_id: str) -> RepairCase:
        if not case_id or not all(ch in "0123456789abcdef" for ch in case_id) or len(case_id) != 16:
            raise ValueError("Unknown repair case ID.")
        path = self.directory / f"{case_id}.json"
        raw = json.loads(path.read_text("utf-8"))
        raw["notes"] = tuple(raw.get("notes", []))
        raw["evidence"] = tuple(raw.get("evidence", []))
        raw["actions"] = tuple(raw.get("actions", []))
        raw["checklist"] = tuple(tuple(item) for item in raw.get("checklist", []))
        return RepairCase(**raw)

    def update(self, case: RepairCase, *, notes=(), evidence=(), actions=(), checklist=(), status=None) -> RepairCase:
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        updated = RepairCase(case.case_id, case.symptom, case.authorization,
                             tuple(notes) if notes else case.notes,
                             tuple(evidence) if evidence else case.evidence,
                             tuple(actions) if actions else case.actions,
                             tuple(checklist) if checklist else case.checklist,
                             status or case.status, case.created_at, stamp)
        self.save(updated)
        return updated

    def close(self, case: RepairCase) -> RepairCase:
        if not all(done for _, done in case.checklist):
            raise ValueError("Complete every closeout checklist item before closing.")
        return self.update(case, status="closed")

    def delete(self, case_id: str):
        case = self.load(case_id)
        (self.directory / f"{case.case_id}.json").unlink()

    def export(self, case_id: str, destination: Path) -> str:
        case = self.load(case_id)
        destination = Path(destination)
        with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(f"{case.case_id}.json", json.dumps(asdict(case), indent=2))
            archive.writestr("README.txt",
                             "Local repair case export. Customer contact information is not collected. "
                             "Linked evidence IDs refer only to this case.")
        return str(destination)
