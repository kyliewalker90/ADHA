"""Read-only readiness workspace and explicit local baseline controls."""
from __future__ import annotations

import os
import threading
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

WORKFLOWS = {"ADB development": "adb", "Fastboot visibility": "fastboot", "USB file access": "files"}
DISPLAY = {key: label for label, key in WORKFLOWS.items()}
GOOD = ("#176b59", "#5eead4")
CAUTION = ("#8a4c00", "#f6bd69")


def _line(parent, text, *, color=None, bold=False):
    options = {"text_color": color} if color is not None else {}
    if bold:
        options["font"] = ctk.CTkFont(size=17, weight="bold")
    ctk.CTkLabel(parent, text=text, wraplength=730, justify="left", **options).pack(
        anchor="w", padx=12, pady=3)


def _card(parent):
    frame = ctk.CTkFrame(parent, corner_radius=12, fg_color=("#ffffff", "#16243a"))
    frame.pack(fill="x", pady=(0, 10))
    return frame


def render_evidence_summary(app, *, compact=False):
    from adha_pro.diagnostics.workflow_readiness import evaluate_workflows
    import time
    from adha_pro.core.intelligence import mtk_ready

    section = _card(app._host)
    _line(section, "Evidence readiness", bold=True)
    station = getattr(app, "station", None)
    mtk_checks = (
        mtk_ready(station)
        if station is not None and app._scan_evidence.status() == "current"
        else ()
    )
    service_mode_verified = bool(mtk_checks) and all(ok for _, ok, _ in mtk_checks)
    mtp_at = getattr(app, "_mtp_access_at", None)
    driver_at = getattr(app, "_driver_health_at", None)
    file_access_verified = bool(
        getattr(app, "_mtp_access_verified", False)
        and mtp_at is not None
        and 0 <= time.monotonic() - mtp_at <= 90
    )
    driver_health_state = getattr(app, "_driver_health_state", "unknown")
    if driver_at is None or not 0 <= time.monotonic() - driver_at <= 90:
        driver_health_state = "unknown"
    assessments = evaluate_workflows(
        station,
        app._scan_evidence,
        driver_health_state=driver_health_state,
        file_access_verified=file_access_verified,
        service_mode_verified=service_mode_verified,
    )
    for assessment in assessments:
        detail = ", ".join(f"{label}: {state}" for label, state in assessment.prerequisites)
        _line(
            section,
            f"{assessment.workflow} · {assessment.status.upper()} · {detail}",
            color=GOOD if assessment.status == "ready" else CAUTION,
        )
        if not compact:
            _line(section, "; ".join(assessment.coverage))
            _line(
                section,
                f"Evidence age: {assessment.age_seconds if assessment.age_seconds is not None else 'unknown'}s "
                f"· sampled {assessment.sampled_at or 'not recorded'}",
            )
    buttons = ctk.CTkFrame(section, fg_color="transparent")
    buttons.pack(anchor="w", padx=12, pady=7)
    ctk.CTkButton(
        buttons, text="Open workflow readiness",
        command=lambda: app.show("Developer readiness"), width=170,
    ).pack(side="left", padx=(0, 8))
    ctk.CTkButton(
        buttons, text="Repair casebook",
        command=lambda: app.show("Repair casebook"), width=135,
    ).pack(side="left")
    _line(
        section,
        "2.0 Evidence replay and remote bench exchange are planned foundations, not available execution features.",
    )


def render_readiness(app):
    render_evidence_summary(app)
    overview = _card(app._host)
    _line(overview, "Connection Doctor", bold=True)
    _line(overview, "Select the task you need. Detection is not permission to modify a device.")
    evidence = app._scan_evidence
    if app._scan_busy:
        _line(overview, "Scan in progress. " + evidence.label())
    else:
        _line(overview, evidence.label())

    def select(label):
        app._doctor_workflow = WORKFLOWS[label]
        app.show("Developer readiness")

    actions = ctk.CTkFrame(overview, fg_color="transparent")
    actions.pack(anchor="w", padx=12, pady=8)
    options = ctk.CTkOptionMenu(actions, values=list(WORKFLOWS), command=select, width=190)
    options.set(DISPLAY[app._doctor_workflow])
    options.pack(side="left")
    ctk.CTkButton(actions, text="Scan now", command=app.scan, width=100).pack(side="left", padx=8)
    if evidence.status() == "current":
        finding = app.plugins.invoke(
            "adha.diagnostic-rules", "evaluate",
            {"station": app.station, "workflow": app._doctor_workflow}, 2,
        )[0]
        ready = finding["state"] == "ready"
        _line(overview, finding["title"], bold=True, color=GOOD if ready else CAUTION)
        for value in filter(None, finding["evidence"].split(" | ")):
            _line(overview, value)
        for index, value in enumerate(filter(None, finding["next_steps"].split(" | ")), 1):
            _line(overview, f"{index}. {value}")
    else:
        _line(overview, "Start with a fresh scan. ADHA will not mark this workflow ready using old or missing evidence.",
              color=CAUTION)

    tooling = _card(app._host)
    _line(tooling, "Developer tools", bold=True)
    _line(tooling, "See which ADB and Fastboot copies are selected, then check your Android SDK and Java layout.")
    ctk.CTkButton(tooling, text="Inspect toolchain…", command=lambda: open_toolchain(app)).pack(
        anchor="w", padx=12, pady=8)

    drivers = _card(app._host)
    _line(drivers, "Driver health", bold=True)
    _line(drivers, "Save a local baseline to see evidence changes after a driver update or USB troubleshooting.")
    ctk.CTkButton(drivers, text="Compare driver baseline…", command=lambda: open_baseline(app)).pack(
        anchor="w", padx=12, pady=8)
    if os.name == "nt":
        ctk.CTkButton(drivers, text="Check Windows device problems…",
                      command=lambda: open_driver_codes(app)).pack(anchor="w", padx=12, pady=(0, 8))


def _viewer(app, title):
    window = ctk.CTkToplevel(app)
    window.title(title)
    window.geometry("760x550")
    window.transient(app)
    options = ctk.CTkFrame(window, fg_color="transparent")
    options.pack(fill="x", padx=12, pady=(10, 0))
    output = ctk.CTkTextbox(window, wrap="word")
    output.pack(fill="both", expand=True, padx=12, pady=12)

    def display(text):
        if not window.winfo_exists():
            return
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", text)
        output.configure(state="disabled")

    return window, options, display


def open_toolchain(app):
    from adha_pro.diagnostics.toolchain import format_inventory, inspect_toolchain

    window, form, display = _viewer(app, "Android developer toolchain")
    java = ctk.CTkEntry(form, placeholder_text="Required Java (optional)", width=195)
    java.pack(side="left", padx=(0, 6))
    api = ctk.CTkEntry(form, placeholder_text="Required API level (optional)", width=210)
    api.pack(side="left", padx=(0, 6))

    def value(widget):
        text = widget.get().strip()
        if not text:
            return None
        if not text.isascii() or not text.isdecimal() or len(text) > 3 or int(text) < 1:
            raise ValueError
        return int(text)

    def inspect():
        try:
            required_java, required_api = value(java), value(api)
        except ValueError:
            messagebox.showerror("Toolchain", "Enter positive whole numbers or leave either field blank.",
                                 parent=window)
            return
        button.configure(state="disabled")
        display("Inspecting files and environment. ADHA does not run discovered executables or install anything here.")

        def complete(result):
            if window.winfo_exists():
                display(result)
                button.configure(state="normal")

        def work():
            managed = app.services.tools_dir / "platform-tools" if os.name == "nt" else None
            packaged = Path(__file__).resolve().parents[2] / "platform-tools" if os.name == "nt" else None
            try:
                result = inspect_toolchain(managed, bundled_platform_tools=packaged,
                                           required_java=required_java, required_sdk_platform=required_api)
                text = format_inventory(result, include_paths=True)
                provider_tools = app.plugins.invoke(
                    "adha.toolchain-provider", "inspect"
                )
                if provider_tools:
                    text += "\n\nNative provider records:\n" + "\n".join(
                        f"{tool.name}: {tool.version or 'version unknown'} · {tool.path}"
                        for tool in provider_tools
                    )
            except (ValueError, OSError):
                text = "ADHA could not complete the inspection. Check the SDK and Java directories, then retry."
            app.after(0, lambda: complete(text))

        threading.Thread(target=work, daemon=True).start()

    button = ctk.CTkButton(form, text="Inspect", width=110, command=inspect)
    button.pack(side="left")

    def inspect_project():
        from tkinter import filedialog
        from adha_pro.diagnostics.project_toolchain import assess_project, inspect_project

        folder = filedialog.askdirectory(title="Choose Android project root", parent=window)
        if not folder:
            return
        button.configure(state="disabled")
        display(
            "Reading bounded Android project metadata only. Gradle scripts and build configuration are never executed."
        )

        def work_project():
            try:
                requirements = inspect_project(folder)
                managed = app.services.tools_dir / "platform-tools"
                packaged = Path(__file__).resolve().parents[2] / "platform-tools"
                inventory = inspect_toolchain(
                    managed if managed.is_dir() else None,
                    bundled_platform_tools=packaged if packaged.is_dir() else None,
                )
                compatibility = assess_project(requirements, inventory)
                states = {"compatible": "MEETS KNOWN MINIMUM", "incompatible": "GAP FOUND", "unknown": "UNKNOWN"}
                lines = [
                    f"Compatibility matrix {compatibility.matrix_version}",
                    f"Project requirements: compile SDK {requirements.compile_sdk or 'unknown'} · "
                    f"Build-tools {requirements.build_tools or 'unknown'} · Gradle {requirements.gradle or 'unknown'} · "
                    f"AGP {requirements.agp or 'unknown'}",
                    "",
                ]
                lines.extend(
                    f"{states[state]} · {name}: {detail}"
                    for name, state, detail in compatibility.checks
                )
                lines.extend(("", "Only static metadata was inspected; compatibility is not a build or firmware-safety guarantee."))
                text = "\n".join(lines)
            except (OSError, ValueError) as exc:
                text = f"Project metadata could not be inspected: {exc}"
            app.after(0, lambda: complete(text))

        threading.Thread(target=work_project, daemon=True).start()

    ctk.CTkButton(form, text="Inspect project…", width=125, command=inspect_project).pack(side="left", padx=6)
    inspect()


def open_driver_codes(app):
    from adha_pro.diagnostics.driver_health import scan_windows

    window, _, display = _viewer(app, "Windows device problem codes")
    display("Reading Windows Device Manager evidence for currently present Android interfaces…")

    def work():
        try:
            result = scan_windows()
            names = {
                "problems": "Windows reported problems on Android interfaces.",
                "ok": "No problem code was reported on the checked interfaces.",
                "unknown": "Windows did not return enough evidence to judge driver health.",
                "none_detected": "No recognized Android interfaces were reported in this scan.",
                "unavailable": "Windows driver health evidence is unavailable.",
            }
            lines = [names.get(result.state, names["unknown"])]
            if result.unverified:
                lines.append(f"Unverified interfaces: {result.unverified}.")
            for problem in result.problems:
                lines.extend(("", f"{problem.interface} · Code {problem.code}: {problem.title}"
                              f" ({problem.count} interface(s))", problem.action))
            lines.extend(("", "A problem code is evidence, not proof of its cause. Keep driver signing enabled."))
            text = "\n".join(lines)
        except (ValueError, OSError):
            text = "Windows did not return a completed problem-code scan."
            state = "unknown"
        else:
            state = (
                "blocked" if result.state == "problems"
                else "verified" if result.state == "ok" and not result.unverified
                else "unknown"
            )
        def complete():
            import time
            app._driver_health_state = state
            app._driver_health_at = time.monotonic()
            display(text)
            if app._title.cget("text") in {"Dashboard", "Developer readiness"}:
                app.show(app._title.cget("text"))
        app.after(0, complete)

    threading.Thread(target=work, daemon=True).start()


def open_baseline(app):
    from adha_pro.diagnostics import health_baseline

    window, controls, display = _viewer(app, "Driver health baseline")
    path = app.services.data_dir / "driver-health-baseline.json"

    def station_snapshot():
        if app._scan_evidence.status() != "current":
            return None
        checks = getattr(app.station, "connection_checks", {})
        availability = checks.get("drivers")
        return health_baseline.capture(app.station, inventory_available=availability in {None, "ok"})

    def refresh():
        try:
            previous = health_baseline.load(path)
            current = station_snapshot()
            if previous is None:
                text = "No baseline saved. Save a fresh scan to compare after a driver or tool change."
            elif current is None:
                text = f"Baseline saved at {previous.captured_at}. Run a fresh scan before comparing."
            else:
                change = health_baseline.compare(previous, current)
                groups = (("Drivers", change.drivers), ("Tools", change.tools),
                          ("Readiness", change.issues), ("Coverage", change.notes))
                lines = [f"Baseline saved at {previous.captured_at}."]
                if not any(rows for _, rows in groups):
                    lines.append("No changes found in comparable evidence.")
                for label, rows in groups:
                    if rows:
                        lines.extend(("", label, *(f"• {row}" for row in rows)))
                text = "\n".join(lines)
        except (OSError, ValueError):
            text = "The saved baseline could not be read. Delete it explicitly to start over."
        display(text + "\n\nSaved on this computer only. No device serials, usernames, or file paths are recorded.")

    def save():
        try:
            current = station_snapshot()
            if current is None:
                messagebox.showinfo("Baseline", "Run a fresh scan before saving a baseline.", parent=window)
                return
            exists = health_baseline.load(path) is not None
            if exists and not messagebox.askyesno("Replace baseline", "Replace the saved driver health baseline?",
                                                  parent=window):
                return
            health_baseline.save(path, current, replace=exists)
        except (OSError, ValueError):
            messagebox.showerror("Baseline", "The baseline could not be saved. Refresh and try again.",
                                 parent=window)
        refresh()

    def delete():
        if messagebox.askyesno("Delete baseline", "Delete the saved driver health baseline from this computer?",
                               parent=window):
            try:
                health_baseline.delete(path)
            except (OSError, ValueError):
                messagebox.showerror("Baseline", "The baseline could not be removed.", parent=window)
            refresh()

    for label, action in (("Refresh comparison", refresh), ("Save current scan", save), ("Delete baseline", delete)):
        ctk.CTkButton(controls, text=label, command=action).pack(side="left", padx=4)
    refresh()
