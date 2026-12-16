from __future__ import annotations

import json
from html import escape
from pathlib import Path

from adha_pro.core.intelligence import analyze
from adha_pro.core.models import Station
from adha_pro.core.score import evaluate


def build_payload(station: Station) -> dict[str, object]:
    result = evaluate(station)
    advice = analyze(station)
    return {
        "product": "Android Driver Health Auditor Pro",
        "score": result.score,
        "label": result.label,
        "factors": [{"label": label, "delta": delta} for label, delta in result.factors],
        "computer": station.env.__dict__,
        "drivers": [driver.__dict__ for driver in station.drivers],
        "devices": [device.__dict__ for device in station.devices],
        "conflicts": [conflict.__dict__ for conflict in result.conflicts],
        "advice": [item.__dict__ for item in advice],
    }


def write_json(path: Path, station: Station) -> None:
    path.write_text(json.dumps(build_payload(station), indent=2), encoding="utf-8")


def write_html(path: Path, station: Station) -> None:
    payload = build_payload(station)
    conflicts = payload["conflicts"]
    items = "".join(f"<li>{escape(str(item['title']))}</li>" for item in conflicts) if isinstance(conflicts, list) else ""
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>ADHA report</title>
<style>body{{font-family:Segoe UI,sans-serif;margin:32px;color:#1a1d21}} table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid #d8dce1;text-align:left;padding:6px}}</style>
</head><body>
<h1>Android Driver Health Auditor Pro</h1>
<p>Host health {payload["score"]} · {escape(str(payload["label"]))}</p>
<h2>Conflicts</h2><ul>{items or "<li>None</li>"}</ul>
<pre>{escape(json.dumps(payload, indent=2))}</pre>
</body></html>"""
    path.write_text(html, encoding="utf-8")


def write_pdf(path: Path, station: Station) -> None:
    payload = build_payload(station)
    lines = [
        "Android Driver Health Auditor Pro",
        f"Host health {payload['score']} {payload['label']}",
        "",
    ]
    for label, delta in evaluate(station).factors:
        lines.append(f"{delta}  {label}")
    lines.append("")
    for conflict in evaluate(station).conflicts:
        lines.append(conflict.title)
    if len(lines) < 3:
        lines.append("No deductions.")
    path.write_bytes(_simple_pdf(lines))


def _simple_pdf(lines: list[str]) -> bytes:
    pages: list[list[str]] = [lines[index : index + 46] for index in range(0, max(len(lines), 1), 46)]
    objects: list[bytes] = []

    def add(data: bytes) -> int:
        objects.append(data)
        return len(objects)

    catalog_id = add(b"")
    pages_id = add(b"")
    page_ids: list[int] = []
    font_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    content_ids: list[int] = []
    for page in pages:
        stream = _page_stream(page)
        content_ids.append(add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"))
    for content_id in content_ids:
        page_ids.append(
            add(
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
                f"/Contents {content_id} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>".encode()
            )
        )
    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>".encode()
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
    return _assemble(objects)


def _page_stream(lines: list[str]) -> bytes:
    commands = ["BT", "/F1 11 Tf", "50 750 Td", "14 TL"]
    for line in lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        safe = "".join(char if 32 <= ord(char) < 127 else "?" for char in safe)
        commands.append(f"({safe}) Tj")
        commands.append("T*")
    commands.append("ET")
    return "\n".join(commands).encode("latin-1", errors="replace")


def _assemble(objects: list[bytes]) -> bytes:
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode())
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return bytes(output)
