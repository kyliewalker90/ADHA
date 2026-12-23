"""Explicit before/action/after repair outcome classification."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RepairOutcome:
    status: str
    before: str
    action: str
    after: str
    detail: str


def classify_repair(installer_status: str, before: object, after: object,
                   target: str, action: str = "") -> RepairOutcome:
    """Never call success fixed if a target binding or problem code is not healed."""
    package_status = (installer_status or "").casefold()
    before_binding = getattr(before, "binding", None) or "unknown"
    after_binding = getattr(after, "binding", None) or "unknown"
    before_code = getattr(before, "problem_code", None)
    after_code = getattr(after, "problem_code", None)

    before_text = f"binding {before_binding}; problem code {before_code if before_code is not None else 'unknown'}"
    after_text = f"binding {after_binding}; problem code {after_code if after_code is not None else 'unknown'}"
    if package_status not in {"success", "installed", "completed"}:
        status = "installer failed"
        detail = "The package did not complete successfully; no verified repair result."
    elif after_binding in ("unknown", None) or after_code is None:
        status = "unverified"
        detail = "The post-repair binding or problem-code rescan did not complete."
    elif target and target.casefold() not in after_binding.casefold():
        status = "no observed change" if after_binding == before_binding and after_code == before_code else "regression"
        detail = "The repair did not leave the expected binding."
    elif after_code not in (0, None) and after_code != before_code:
        status = "no observed change"
        detail = "The binding is present but the problem code did not improve."
    elif after_code == 0 and (before_code not in (0, None) or before_binding != after_binding):
        status = "verified improvement"
        detail = "A fresh rescan verified the target binding and cleared its problem code."
    elif after_binding == before_binding and after_code == before_code:
        status = "no observed change"
        detail = "The fresh rescan matches the before evidence."
    else:
        status = "unverified"
        detail = "Post-repair evidence is incomplete or ambiguous."
    return RepairOutcome(status, before_text, action or "selected signed package", after_text, detail)
