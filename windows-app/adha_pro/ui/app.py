from __future__ import annotations

import os
import shutil
import threading
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

from adha_pro.core.intelligence import analyze, mtk_ready
from adha_pro.installers.mtktool import mtk_invocation
from adha_pro.core.models import Station
from adha_pro.core.score import evaluate
from adha_pro.database.store import LogStore
from adha_pro.diagnostics.probes import run_cmd, scan_station
from adha_pro.diagnostics.freshness import ScanEvidence
from adha_pro.installers.packages import (
    DRIVER_PACKAGE,
    FIX_PACKAGE,
    PACKAGE_INFS,
    PackageInstaller,
    bundle_dir,
    signature_blocked,
)
from adha_pro.installers.pathfix import add_user_path
from adha_pro.reports.exporters import write_html, write_json, write_pdf


class Services:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.logs = LogStore(data_dir / "adha.sqlite")
        from adha_pro.core.jobs import Jobs
        from adha_pro.core.batch import BatchJobs
        from adha_pro.core.operation_guard import OperationTracker
        from adha_pro.core.developer_sessions import DeveloperProfiles
        self.jobs = Jobs(data_dir / "transfers.sqlite")
        self.batches = BatchJobs(data_dir / "batches.sqlite")
        self.operations = OperationTracker()
        self.developer_profiles = DeveloperProfiles(data_dir / "developer-profiles.json")
        self.repository = data_dir / "driver-repository"
        self.tools_dir = data_dir / "tools"
        self.backup_dir = data_dir / "backups"
        self.repository.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.installer = PackageInstaller(self.repository, self.tools_dir)
        for package_id in ("mediatek", "qualcomm", "samsung", "usbdk", "google-usb"):
            self.installer.copy_local(package_id)


class AuditorWindow(ctk.CTk):
    def __init__(self, services: Services) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        super().__init__()
        self.services = services
        self._storage_busy = False
        self.protocol("WM_DELETE_WINDOW", self._close_requested)
        self._cancel_transfer = threading.Event()
        self._storage_root = None
        self._storage_current = None
        self._mtp_access_verified = False
        self._mtp_access_at = None
        self._driver_health_state = "unknown"
        self._driver_health_at = None
        self.station = Station()
        from adha_pro.plugins.builtins import register_builtins
        self.plugins = register_builtins(self)
        self._developer_processes = {}
        self._scan_evidence = ScanEvidence()
        self._doctor_workflow = "adb"
        self._scan_busy = False
        self.title("Android Driver Health Auditor Pro")
        self.geometry("1280x820")
        self.configure(fg_color=("#edf2f7", "#0b1220"))
        self.minsize(960, 640)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._nav = ctk.CTkScrollableFrame(self, width=206, corner_radius=0, fg_color=("#dce5ef", "#111c30"))
        self._nav.grid(row=0, column=0, sticky="nsew")
        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.grid(row=0, column=1, sticky="nsew", padx=16, pady=16)
        self._body.grid_columnconfigure(0, weight=1)
        self._body.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self._nav, text="ADHA Pro", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", padx=16, pady=(18, 4))
        from adha_pro import __version__
        ctk.CTkLabel(self._nav, text=f"VERSION  {__version__}", text_color="#9aa3ad").pack(anchor="w", padx=16, pady=(0, 12))
        self._nav_buttons = {}
        for name in (
            "Dashboard",
            "Developer readiness",
            "Developer sessions",
            "Wireless endpoints",
            "Devices",
            "Driver audit",
            "Installer",
            "Repair",
            "ADB",
            "Fastboot",
            "MTK toolkit",
            "Files",
            "Transfers",
            "Backup & restore",
            "Reports",
            "Activity",
            "Connection flight recorder",
            "Repair casebook",
            "Support & diagnostics",
            "Settings",
        ):
            button = ctk.CTkButton(self._nav, text=name, anchor="w", height=34, corner_radius=8, fg_color="transparent", hover_color=("#c5d5e5", "#243750"), text_color=("#17283e", "#e2e8f0"), command=lambda n=name: self.show(n))
            button.pack(fill="x", padx=12, pady=2)
            self._nav_buttons[name] = button
        self._title = ctk.CTkLabel(self._body, text="Dashboard", font=ctk.CTkFont(size=30, weight="bold"))
        self._title.grid(row=0, column=0, sticky="w")
        self._host = ctk.CTkScrollableFrame(self._body, fg_color="transparent")
        self._host.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        self.show("Dashboard")
        self.after(200, self._present)
        if not (services.data_dir / "onboarding-seen").exists():
            self.after(700, self._onboarding)
        self.after(400, self.scan)
        self.after(20000, self._refresh_devices)

    def _close_requested(self):
        if self._storage_busy:
            messagebox.showinfo("Operation in progress", "Pause or cancel the current operation and wait for cleanup before closing.")
            return
        self.destroy()

    def _onboarding(self):
        if messagebox.askyesno("Welcome to ADHA Pro", "Open Developer readiness to check your Android tools, drivers, and USB connection?"):
            self.show("Developer readiness")
        (self.services.data_dir / "onboarding-seen").touch()

    def _present(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()
        self.attributes("-topmost", True)
        self.after(400, lambda: self.attributes("-topmost", False))

    def show(self, name: str) -> None:
        for label, button in self._nav_buttons.items():
            button.configure(fg_color=("#a9dfd1", "#155449") if label == name else "transparent")
        self._title.configure(text=name)
        for child in self._host.winfo_children():
            child.destroy()
        renderer = {
            "Dashboard": self._dashboard,
            "Developer readiness": self._readiness,
            "Developer sessions": self._developer_sessions,
            "Wireless endpoints": self._wireless_endpoints,
            "Devices": self._devices,
            "Files": self._files,
            "Transfers": self._transfers,
            "Backup & restore": self._backup,
            "Driver audit": self._audit,
            "Installer": self._installer,
            "Repair": self._repair,
            "MTK toolkit": self._mtk,
            "ADB": self._adb,
            "Fastboot": self._fastboot,
            "Reports": self._reports,
            "Activity": self._activity,
            "Connection flight recorder": self._flight_recorder,
            "Repair casebook": self._casebook,
            "Support & diagnostics": self._support,
            "Settings": self._settings,
        }[name]
        renderer()

    def _refresh_devices(self) -> None:
        if not self._storage_busy:
            self.scan()
        self.after(20000, self._refresh_devices)

    def scan(self) -> None:
        if self._scan_busy:
            return
        self._scan_busy = True
        def finish(station):
            self._scan_busy = False
            if station is None:
                self._scan_evidence = self._scan_evidence.with_failure()
            else:
                previous_serials = {d.serial for d in self.station.devices if d.serial}
                self.station = station
                self._scan_evidence = ScanEvidence.success()
                current_serials = {d.serial for d in station.devices if d.serial}
                if previous_serials != current_serials and self._title.cget("text") in {"ADB", "Fastboot"}:
                    self.show(self._title.cget("text"))
            page = self._title.cget("text")
            if page in {"Dashboard", "Devices", "Developer readiness"}:
                # Refresh evidence without kicking the keyboard out of an open dialog.
                self.show(page)

        def work() -> None:
            try:
                station, note = scan_station()
                previous = {(d.mode, d.serial, d.vid, d.pid): d for d in self.station.devices}
                current = {(d.mode, d.serial, d.vid, d.pid): d for d in station.devices}
                for key in current.keys() - previous.keys():
                    self.services.logs.add("connection", "Connected: " + current[key].name + " / " + current[key].mode)
                for key in previous.keys() - current.keys():
                    self.services.logs.add("connection", "Disconnected: " + previous[key].name + " / " + previous[key].mode)
                for key in current.keys() & previous.keys():
                    if current[key].state != previous[key].state:
                        self.services.logs.add("connection", current[key].name + ": " + current[key].state)
                if previous != current:
                    self.services.logs.add("activity", note)
                self.after(0, lambda: finish(station))
            except Exception:
                try:
                    self.services.logs.add("activity", "Device and driver scan failed.")
                finally:
                    self.after(0, lambda: finish(None))

        threading.Thread(target=work, daemon=True).start()

    def _readiness(self) -> None:
        from adha_pro.ui.readiness import render_readiness
        render_readiness(self)

    def _dashboard(self) -> None:
        from adha_pro.ui.readiness import render_evidence_summary

        status = self._scan_evidence.status()
        result = evaluate(self.station) if status == "current" else None
        title = f"Host health {result.score}/100 · {result.label}" if result else "Driver health not yet confirmed"
        ctk.CTkLabel(self._host, text=title, font=ctk.CTkFont(size=26, weight="bold")).pack(anchor="w", pady=8)
        ctk.CTkLabel(self._host, text=self._scan_evidence.label(), wraplength=720).pack(anchor="w")
        ctk.CTkLabel(self._host, text="The host score does not verify a phone, firmware, or safe flashing.",
                     wraplength=720).pack(anchor="w")
        render_evidence_summary(self, compact=True)
        ctk.CTkButton(self._host, text="Open Developer readiness",
                      command=lambda: self.show("Developer readiness")).pack(anchor="w", pady=8)
        if not result:
            ctk.CTkButton(self._host, text="Scan now", command=self.scan).pack(anchor="w")
            return
        ctk.CTkLabel(
            self._host,
            text=f"{self.station.env.computer_name}  ·  {self.station.env.os_name}  ·  admin={'yes' if self.station.env.is_admin else 'no'}",
        ).pack(anchor="w")
        ctk.CTkButton(self._host, text="Scan", command=self.scan).pack(anchor="w", pady=8)
        for driver in self.station.drivers:
            row = ctk.CTkFrame(self._host, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=f"{driver.name}: {driver.status}  {driver.binding}", anchor="w").pack(side="left")
            package_id = DRIVER_PACKAGE.get(driver.id)
            if os.name == "nt" and package_id and driver.status != "installed":
                ctk.CTkButton(
                    row,
                    text="Install",
                    width=90,
                    command=lambda pid=package_id: self._package_job(pid, False),
                ).pack(side="right")
        advice = analyze(self.station)
        if advice:
            ctk.CTkLabel(self._host, text=advice[0].problem, font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(12, 4))
            for cause in advice[0].likely_causes:
                ctk.CTkLabel(self._host, text=f"• {cause}", wraplength=760, justify="left").pack(anchor="w")

    def _devices(self) -> None:
        ctk.CTkButton(self._host, text="Scan USB", command=self.scan).pack(anchor="w", pady=8)
        if self._scan_evidence.status() != "current":
            ctk.CTkLabel(self._host, text=self._scan_evidence.label()).pack(anchor="w")
            return
        try:
            provider_devices = self.plugins.invoke(
                "adha.vendor-device-provider", "enumerate"
            )
            ctk.CTkLabel(
                self._host,
                text=f"Trusted native provider observations: {len(provider_devices)}",
                text_color=("#176b59", "#5eead4"),
            ).pack(anchor="w", pady=(2, 6))
            from adha_pro.diagnostics.device_interfaces import map_interfaces, format_interface_map
            interface_map = format_interface_map(map_interfaces(self.station))
            ctk.CTkLabel(self._host, text="Selected-device interface map",
                         font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(8, 2))
            ctk.CTkLabel(self._host, text=interface_map, wraplength=760, justify="left").pack(anchor="w", pady=(0, 8))
        except (OSError, ValueError):
            ctk.CTkLabel(self._host, text="Interface mapping unavailable; rescan with completed evidence.").pack(anchor="w")
        if not self.station.devices:
            ctk.CTkLabel(self._host, text="No supported device visible. If your phone only charges, select File Transfer and check the USB data cable.").pack(anchor="w")
            return
        if os.name != "nt":
            ctk.CTkLabel(self._host, text="USB discovery does not require debugging. MTP/PTP detection does not imply file access.", wraplength=760).pack(anchor="w")
        groups = {}
        for device in self.station.devices:
            key = device.serial if device.serial and device.serial.lower() not in {"unknown", "n/a", "none"} else (device.mode, device.vid, device.pid, id(device))
            groups.setdefault(key, []).append(device)
        for group in groups.values():
            device = group[0]
            card = ctk.CTkFrame(self._host, corner_radius=14, fg_color=("#ffffff", "#16243a"))
            card.pack(fill="x", pady=6)
            ctk.CTkLabel(card, text=device.name, font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", padx=18, pady=(14, 2))
            ctk.CTkLabel(card, text=" / ".join(sorted({d.mode.upper() for d in group})) + "  •  " + device.state, text_color=("#176b59", "#5eead4")).pack(anchor="w", padx=18)
            ctk.CTkLabel(card, text=f"Serial: {device.serial}    USB: {device.vid}:{device.pid}    {device.com_port}", wraplength=760, justify="left").pack(anchor="w", padx=18, pady=(4, 14))
            from adha_pro.core.reboot import blocked
            control = next((d for d in group if d.mode in ("adb","fastboot")),device)
            reason = blocked(control)
            if reason:
                ctk.CTkLabel(card,text="Reboot unavailable. " + reason,wraplength=640,justify="left").pack(anchor="w",padx=18,pady=(0,10))
            else:
                ctk.CTkButton(card,text="Reboot to…",command=lambda d=control:self._reboot_menu(d)).pack(anchor="w",padx=18,pady=(0,12))
            if os.name == "nt" and any(d.mode == "usb" for d in group):
                ctk.CTkLabel(card, text="To browse or back up files, unlock your phone and select File Transfer in USB preferences.", wraplength=650, justify="left").pack(anchor="w", padx=18, pady=(0,12))
            elif any(d.mode in {"mtp", "usb"} for d in group):
                ctk.CTkButton(card, text="Browse shared storage", command=lambda: self.show("Files")).pack(anchor="w", padx=18, pady=(0, 12))

    def _choose_storage(self):
        from adha_pro.core.storage import mounts
        if os.name == 'nt':
            try:
                from adha_pro.core.portable import volumes
                choices = list(volumes())
                if choices:
                    picker = ctk.CTkToplevel(self)
                    picker.title("Select shared storage")
                    picker.transient(self)
                    def select(volume):
                        picker.destroy()
                        self._storage_root = self._storage_current = volume
                        self.show(self._title.cget("text"))
                    for volume in choices:
                        ctk.CTkButton(picker, text=f"{volume.phone} • {volume.name}", command=lambda v=volume:select(v)).pack(fill="x",padx=20,pady=10)
                    ctk.CTkButton(picker,text="Choose local folder or drive",command=lambda:(picker.destroy(), self._local_folder())).pack(padx=20,pady=12)
                    return
                messagebox.showinfo("Phone storage","No accessible phone storage. Unlock the phone and select USB File Transfer, or choose a local folder.")
            except Exception as exc:
                messagebox.showwarning("Phone storage",f"Windows portable storage unavailable: {exc}. You can select a mounted folder instead.")
        self._local_folder()

    def _local_folder(self):
        from adha_pro.core.storage import mounts
        found = mounts()
        initial = str(found[0]) if found else str(Path.home())
        path = filedialog.askdirectory(title="Choose a local folder or mounted phone storage", initialdir=initial)
        if path:
            self._storage_root = self._storage_current = Path(path)
            self._mtp_access_verified = False
            self._mtp_access_at = None
            self.show(self._title.cget("text"))

    def _job_phase(self, text):
        def update():
            if self._storage_busy and self._job_label.winfo_exists():
                self._job_label.configure(text=text)
                self._job_bar.set(0)
        self.after(0, update)

    def _storage_job(self, title, job, on_success=None):
        if self._storage_busy:
            messagebox.showinfo(title, "Another transfer is running.")
            return
        try:
            operation = self.services.operations.begin(title)
        except Exception as exc:
            messagebox.showinfo(title, str(exc))
            return
        self._storage_busy = True
        self._cancel_transfer.clear()
        import time
        self._transfer_started = time.monotonic()
        self._transfer_count = 0
        self._last_progress = 0
        strip = ctk.CTkFrame(self._body, corner_radius=12)
        strip.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        self._job_label = ctk.CTkLabel(strip, text=title)
        self._job_label.pack(side="left", padx=14, pady=10)
        if title in {"Upload", "Download", "Batch download", "Encrypted backup", "Encrypted restore", "Verify backup", "Restore preview", "Restore rehearsal"}:
            cancel = ctk.CTkButton(strip, width=96, text="Pause" if title in {"Download", "Batch download"} else "Cancel",
                                   command=self._cancel_transfer.set)
            cancel.pack(side="right", padx=12)
        self._job_bar = ctk.CTkProgressBar(strip, progress_color="#32bb9a")
        self._job_bar.set(0)
        self._job_bar.pack(side="left", fill="x", expand=True, padx=10)

        def work():
            result = None
            private = title in {"Restore preview", "Encrypted restore", "Encrypted backup", "Verify backup", "Restore rehearsal", "Batch download", "Download", "Upload"}
            try:
                result = job()
                ok = True
                note = f"Verified {len(result.entries)} files" if on_success else str(result)
            except Exception as exc:
                ok = False
                note = str(exc)
                if not private:
                    import logging
                    logging.exception("Storage operation failed: %s", title)
                elif note == "MAC check failed":
                    note = "Wrong password or damaged backup. Check the password and try again."
                if title in {"Upload", "Download", "Batch download"} and isinstance(exc, OSError):
                    from adha_pro.core.transfer_checks import classify_error
                    failure = classify_error(exc)
                    if title == "Upload" and failure.code == "cancelled":
                        note = ("Upload stopped. Reselect the same file and destination to resume on "
                                "compatible storage; otherwise the copy starts over.")
                    else:
                        note = failure.note
            finally:
                operation.release()

            def done():
                self._storage_busy = False
                self.title("Android Driver Health Auditor Pro")
                self._title.configure(text_color=("#17283e", "#e2e8f0"))
                strip.destroy()
                summary = "Operation did not complete" if private and not ok else note
                self.services.logs.add("activity" if ok else "error", title + ": " + summary)
                page = self._title.cget("text")
                if page == "Transfers" or (page == "Backup & restore" and title == "Encrypted backup"):
                    self.show(page)
                if ok and on_success:
                    on_success(result)
                else:
                    (messagebox.showinfo if ok else messagebox.showerror)(title, note)
            self.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    def _bytes_progress(self, done, total):
        import time
        now = time.monotonic()
        if done != total and now - getattr(self, "_last_progress", 0) < 0.25:
            return
        self._last_progress = now
        rate = done / max(now - self._transfer_started, 0.01)
        eta = max(total - done, 0) / max(rate, 1)
        summary = f"{100*done/max(total,1):.1f}% • {rate/1048576:.1f} MiB/s • ETA {eta:.0f}s"
        def display():
            if self._storage_busy and self._job_bar.winfo_exists():
                self._job_bar.set(min(1, done / max(total, 1)))
                self.title("ADHA Pro — " + summary)
        self.after(0, display)

    def _transfer_progress(self, text):
        self.after(0, lambda: self._title.configure(text_color=("#176b59", "#5eead4")))
        self._transfer_count += 1
        import time
        elapsed = max(time.monotonic() - self._transfer_started, 0.01)
        summary = f"{self._transfer_count} file steps • {elapsed:.0f}s • {text[-80:]}"
        self.after(0, lambda: self.title("ADHA Pro — " + summary))

    def _start_download(self, source, destination):
        from adha_pro.core.resume import download
        if self._storage_busy:
            messagebox.showinfo("Download", "Another operation is running.")
            return
        try:
            from adha_pro.core.transfer_checks import preflight
            check = preflight(Path(destination).parent, [(Path(destination), 0)],
                              active_targets=self._active_transfer_targets(include_legacy=False))
            if check.conflicts:
                raise ValueError(" ".join(check.conflicts))
            job_id = self.services.jobs.enqueue(source,destination)
        except Exception as exc:
            messagebox.showerror("Download",str(exc))
            return
        def run():
            self.services.jobs.set(job_id,"running")
            try:
                result = download(source,destination,self._bytes_progress,self._cancel_transfer.is_set)
            except InterruptedError as exc:
                self.services.jobs.set(job_id,"paused",str(exc))
                raise
            except Exception as exc:
                self.services.jobs.set(job_id,"failed",str(exc))
                raise
            self.services.jobs.set(job_id,"completed")
            return str(result)
        self._storage_job("Download",run)

    def _transfers(self):
        from adha_pro.ui.recovery import capacity
        ctk.CTkLabel(self._host, text="Transfer queue & recovery",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")
        for batch in self.services.batches.recent():
            row = ctk.CTkFrame(self._host)
            row.pack(fill="x", pady=4)
            details = (f"Batch #{batch['id']} · {batch['state'].replace('_',' ').upper()} · "
                       f"{batch['completed']}/{batch['total']} verified · {batch['failed']} failed")
            ctk.CTkLabel(row, text=details).pack(anchor="w", padx=10)
            ctk.CTkLabel(row, text=f"{capacity(batch['completed_bytes'])} / {capacity(batch['total_bytes'])} verified",
                         wraplength=700).pack(anchor="w", padx=10)
            ctk.CTkLabel(row, text=batch["destination"], wraplength=700).pack(anchor="w", padx=10)
            actions = ctk.CTkFrame(row, fg_color="transparent")
            actions.pack(anchor="w", padx=10, pady=(0, 6))
            ctk.CTkButton(actions, text="Review files", width=110,
                          command=lambda b=batch: self._batch_details(b)).pack(side="left")
            if batch["state"] not in {"completed", "running"}:
                ctk.CTkButton(actions, text="Reconnect / resume", width=145,
                              command=lambda b=batch: self._run_batch(b["id"])).pack(side="left", padx=8)
        ctk.CTkLabel(self._host, text="Reconnect and unlock the original device before resuming a batch.",
                     wraplength=700).pack(anchor="w", pady=6)
        ctk.CTkLabel(self._host, text="Single-file download history", font=ctk.CTkFont(size=17, weight="bold")).pack(anchor="w", pady=(12, 0))
        ctk.CTkLabel(self._host,text="Reconnect and mount your phone before retrying. Existing partial data is verified.",wraplength=760).pack(anchor="w",pady=8)
        ctk.CTkButton(self._host,text="Refresh",command=lambda:self.show("Transfers")).pack(anchor="w",pady=6)
        if self._storage_busy:
            ctk.CTkButton(self._host,text="Pause / cancel active transfer",command=self._cancel_transfer.set).pack(anchor="w",pady=6)
        for job in self.services.jobs.recent():
            row=ctk.CTkFrame(self._host)
            row.pack(fill="x",pady=4)
            ctk.CTkLabel(row,text=Path(job["destination"]).name+" · "+job["state"].upper()).pack(anchor="w",padx=10)
            ctk.CTkLabel(row,text=job["destination"],wraplength=700).pack(anchor="w",padx=10)
            if job["note"]:
                ctk.CTkLabel(row,text=job["note"],wraplength=700).pack(anchor="w",padx=10)
            if job["state"] not in {"completed","running"}:
                ctk.CTkButton(row,text="Resume / retry",command=lambda j=job:self._start_download(j["source"],Path(j["destination"]))).pack(anchor="w",padx=10,pady=6)

    def _active_transfer_targets(self, include_legacy=True):
        for batch in self.services.batches.recent():
            if batch["state"] != "completed":
                for item in self.services.batches.entries(batch["id"]):
                    if item["state"] != "completed":
                        yield Path(batch["destination"]) / item["relative"]
        if include_legacy:
            for job in self.services.jobs.recent():
                if job["state"] != "completed":
                    yield Path(job["destination"])

    def _batch_details(self, batch):
        from adha_pro.core.transfer_checks import preflight, format_preflight
        from adha_pro.ui.recovery import capacity
        window = ctk.CTkToplevel(self)
        window.title(f"Transfer batch #{batch['id']}")
        window.geometry("690x510")
        window.transient(self)
        body = ctk.CTkScrollableFrame(window)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        items = self.services.batches.entries(batch["id"])
        pending = [(item["relative"], item["size"]) for item in items if item["state"] != "completed"]
        if pending:
            check = preflight(Path(batch["destination"]), pending)
            ctk.CTkLabel(body, text="Before crediting staged data: " + format_preflight(check),
                         wraplength=560, justify="left").pack(anchor="w", padx=8, pady=(0, 6))
        for item in items:
            row = ctk.CTkFrame(body)
            row.pack(fill="x", pady=3)
            checkpoint = f"{capacity(item['bytes_done'])} / {capacity(item['size'])}"
            label = f"{item['relative']} · {item['state']}\n{checkpoint}"
            ctk.CTkLabel(row, text=label, wraplength=455,
                         justify="left").pack(side="left", padx=8)
            if item["state"] not in {"completed", "running"}:
                ctk.CTkButton(row, text="Retry this file", width=105,
                              command=lambda i=item["id"]: (window.destroy(), self._run_batch(batch["id"], i))).pack(side="right", padx=8)
            if item["note"]:
                ctk.CTkLabel(body, text=item["note"], wraplength=560, justify="left").pack(anchor="w", padx=12)

    def _run_batch(self, batch_id, item_id=None):
        # Resolve the stored folder (including its exact device and subfolder),
        # not whatever folder the user happens to be browsing now.
        self._storage_job("Batch download", lambda: self.services.batches.run(
            batch_id, None, self._bytes_progress, self._cancel_transfer.is_set, item_id=item_id))

    def _select_batch(self, source, files):
        window = ctk.CTkToplevel(self)
        window.title("Select files to queue")
        window.geometry("650x490")
        window.transient(self)
        body = ctk.CTkScrollableFrame(window)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(body, text="Select files from this folder. You can resume the batch from Transfers.").pack(anchor="w")
        choices = []
        for file in files:
            selected = ctk.BooleanVar(value=False)
            ctk.CTkCheckBox(body, text=file.name, variable=selected).pack(anchor="w", pady=2)
            choices.append((file, selected))

        def queue():
            chosen = [file for file, selected in choices if selected.get()]
            if not chosen:
                messagebox.showinfo("Batch download", "Select at least one file.", parent=window)
                return
            folder = filedialog.askdirectory(title="Choose a destination for this batch", parent=window)
            if folder:
                window.destroy()
                self._queue_batch(source, chosen, Path(folder))

        def select_all():
            for _, value in choices:
                value.set(True)

        ctk.CTkButton(window, text="Select all", command=select_all).pack(side="left", padx=12, pady=10)
        ctk.CTkButton(window, text="Check and queue…", command=queue).pack(side="right", padx=12, pady=10)

    def _queue_batch(self, source, files, destination):
        from adha_pro.core.transfer_checks import preflight, format_preflight
        files = tuple(files)
        def work():
            self._job_phase("Checking destination and fingerprinting source files…")
            checked = preflight(destination, [(destination / f.name, f.stat().st_size) for f in files],
                                active_targets=tuple(self._active_transfer_targets()))
            summary = format_preflight(checked)
            if checked.conflicts or checked.enough_space is False:
                raise ValueError(summary)
            batch_id = self.services.batches.enqueue(source, [Path(f.name) for f in files], destination,
                                                       cancelled=self._cancel_transfer.is_set)
            return f"Batch #{batch_id} queued. Open Transfers to start or resume.\n\n{summary}"
        self._storage_job("Batch download", work)

    def _files(self):
        from adha_pro.core.storage import mounts
        from adha_pro.core.upload import upload as stage_upload
        ctk.CTkLabel(self._host, text="Shared storage · MTP", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(self._host, text="Unlock the phone, select File Transfer, then select its internal storage.").pack(anchor="w", pady=6)
        for mount in mounts():
            ctk.CTkLabel(self._host, text=str(mount)).pack(anchor="w")
        ctk.CTkButton(self._host, text="Select phone storage", command=self._choose_storage).pack(anchor="w", pady=8)
        current = self._storage_current
        if current is None:
            return
        ctk.CTkLabel(self._host, text=str(current), wraplength=760).pack(anchor="w")
        try:
            if not isinstance(current,Path):
                raise OSError
            usage = shutil.disk_usage(current)
            ctk.CTkLabel(self._host, text=f"Available: {usage.free/1024**3:.1f} GiB / {usage.total/1024**3:.1f} GiB (filesystem reported)").pack(anchor="w")
        except OSError:
            pass
        def navigate(p):
            self._storage_current = p
            self.show("Files")
        if current != self._storage_root:
            ctk.CTkButton(self._host, text="Up one folder", command=lambda: navigate(current.parent)).pack(anchor="w")
        def upload():
            p = filedialog.askopenfilename()
            if p:
                def work():
                    stage_upload(Path(p), current / Path(p).name, self._bytes_progress, self._cancel_transfer.is_set)
                    return "File copied and verified."
                self._storage_job("Upload", work)
        ctk.CTkButton(self._host, text="Upload file…", command=upload).pack(anchor="w", pady=6)
        ctk.CTkLabel(self._host, text="To resume a paused upload, select the same source and destination. "
                    "Unsupported devices copy in one pass.", wraplength=700, justify="left").pack(anchor="w")
        def download(p):
            dest = filedialog.askdirectory(title="Save file to")
            if dest:
                self._start_download(p, Path(dest)/p.name)
        try:
            visible = (p for p in current.iterdir() if not p.name.startswith((".adha-upload-", ".adha-batch-"))
                       and not p.name.endswith(".adha-part"))
            contents = sorted(visible, key=lambda p: (not p.is_dir(), p.name.lower()))
            phone_storage = not isinstance(current, Path)
            if isinstance(current, Path):
                from adha_pro.core.storage import mounts
                phone_storage = any(
                    current == mount or mount in current.parents
                    for mount in mounts()
                )
            if phone_storage:
                import time
                self._mtp_access_verified = True
                self._mtp_access_at = time.monotonic()
            else:
                self._mtp_access_verified = False
                self._mtp_access_at = None
            files = [p for p in contents if not p.is_symlink() and p.is_file()]
            if files:
                ctk.CTkButton(self._host, text="Queue multiple files…",
                              command=lambda: self._select_batch(current, files)).pack(anchor="w", pady=6)
            for p in contents:
                if p.is_symlink():
                    continue
                ctk.CTkButton(self._host, text=("Folder  " if p.is_dir() else "File  ") + p.name, anchor="w", fg_color=("#dce5ef","#19283e"), text_color=("#17283e","#e2e8f0"), command=(lambda p=p: navigate(p)) if p.is_dir() else (lambda p=p: download(p))).pack(fill="x", pady=2)
        except OSError as exc:
            self._mtp_access_verified = False
            self._mtp_access_at = None
            ctk.CTkLabel(self._host, text=str(exc)).pack(anchor="w")

    def _backup(self):
        from adha_pro.core import encrypted_backup
        from adha_pro.core.storage import backup, restore, FOLDERS
        from datetime import datetime
        from adha_pro.ui.recovery import panel, launch_preview, launch_rehearsal, MUTED, ACTION, HOVER, capacity
        root = self._storage_root
        hero = panel(self._host)
        hero.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(hero, text="Restore preview", font=ctk.CTkFont(size=23, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 0))
        ctk.CTkLabel(hero, text="Search an encrypted backup or compare it with storage before copying files.",
                     text_color=MUTED, wraplength=590, justify="left").pack(anchor="w", padx=20, pady=4)
        actions = ctk.CTkFrame(hero, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(8, 14))
        ctk.CTkButton(actions, text="Open backup…", height=38, fg_color=ACTION, hover_color=HOVER,
                      command=lambda: launch_preview(self, destination=root)).pack(side="left")
        ctk.CTkButton(actions, text="Select storage…", height=38, command=self._choose_storage).pack(
            side="left", padx=10)
        ctk.CTkButton(actions, text="Local folder…", height=38, command=self._local_folder).pack(side="left")
        ctk.CTkButton(actions, text="Rehearse restore…", height=38,
                      command=lambda: launch_rehearsal(self)).pack(side="left", padx=(10, 0))
        target = f"Comparing with {root}" if root is not None else "Browse without a phone or select a destination to compare."
        ctk.CTkLabel(hero, text=target, text_color=MUTED, wraplength=590, justify="left").pack(
            anchor="w", padx=20, pady=(0, 14))

        def verify_saved(archive):
            password = simpledialog.askstring("Verify backup", "Enter password", show="*")
            if password:
                self._storage_job("Verify backup", lambda: "Authenticated %s files" % encrypted_backup.verify(
                    archive, password, cancelled=self._cancel_transfer.is_set, bytes_progress=self._bytes_progress))

        library = self.services.backup_dir
        archives = sorted(((p.stat(), p) for p in library.glob("*.adhaenc") if p.is_file()),
                          key=lambda pair: pair[0].st_mtime, reverse=True)
        ctk.CTkLabel(self._host, text=f"Local backups   /   {len(archives)}", font=ctk.CTkFont(
            size=18, weight="bold")).pack(anchor="w", pady=6)
        def render_library(offset=0):
            for widget in shelf.winfo_children():
                widget.destroy()
            if not archives:
                ctk.CTkLabel(shelf, text="No encrypted backups in this folder yet.", text_color=MUTED).pack(anchor="w")
            for stat, archive in archives[offset:offset+5]:
                row = panel(shelf)
                row.pack(fill="x", pady=3)
                ctk.CTkButton(row, text="Preview", width=82,
                              command=lambda p=archive: launch_preview(self, p, destination=root)).pack(side="right", padx=10)
                ctk.CTkButton(row, text="Verify", width=70, command=lambda p=archive: verify_saved(p)).pack(side="right")
                date = datetime.fromtimestamp(stat.st_mtime).strftime("%d %b %Y  %H:%M")
                ctk.CTkLabel(row, text=f"{archive.name}\n{date}   /   {capacity(stat.st_size)}", wraplength=350,
                             justify="left").pack(side="left", padx=14, pady=9)
            if len(archives) > 5:
                if offset:
                    ctk.CTkButton(shelf, text="Newer", command=lambda: render_library(offset-5)).pack(anchor="w")
                if offset+5 < len(archives):
                    ctk.CTkButton(shelf, text="Older", command=lambda: render_library(offset+5)).pack(anchor="e")
        shelf = ctk.CTkFrame(self._host, fg_color="transparent")
        shelf.pack(fill="x")
        render_library()
        def open_library():
            import webbrowser
            webbrowser.open(self.services.backup_dir.resolve().as_uri())
        ctk.CTkButton(self._host, text="Open backup folder", command=open_library).pack(anchor="w", pady=4)
        ctk.CTkLabel(self._host, text="Backups cover shared files only. Apps, private data and system partitions are excluded.",
                     wraplength=610, justify="left", text_color=MUTED).pack(anchor="w", pady=8)
        if root is None:
            return
        ctk.CTkLabel(self._host, text="Select folders for encrypted backup or restore",
                     font=ctk.CTkFont(size=17, weight="bold")).pack(anchor="w", pady=10)
        def create():
            parent = filedialog.askdirectory(title="Backup destination", initialdir=str(self.services.backup_dir))
            if parent:
                dest = Path(parent) / datetime.now().strftime("ADHA-%Y%m%d-%H%M%S")
                self._storage_job("Backup", lambda: f"Verified {backup(root, dest)} files in {dest}")
        def recover():
            source = filedialog.askdirectory(title="Select backup containing manifest.json", initialdir=str(self.services.backup_dir))
            if source and messagebox.askyesno("Restore", f"Restore shared files to {root}? Existing files will be skipped."):
                self._storage_job("Restore", lambda: "Copied %s files; skipped %s existing files" % restore(Path(source), root))
        choices = {}
        for folder in FOLDERS:
            var = ctk.BooleanVar(value=True)
            choices[folder] = var
            ctk.CTkCheckBox(self._host, text=folder, variable=var).pack(anchor="w", pady=2)
        def selected():
            return tuple(name for name, var in choices.items() if var.get())
        def encrypted_create():
            archive = filedialog.asksaveasfilename(title="Save encrypted backup", initialdir=str(self.services.backup_dir), defaultextension=".adhaenc", filetypes=[("ADHA encrypted backup", "*.adhaenc")])
            if not archive:
                return
            password = simpledialog.askstring("Encryption password", "Enter a strong password (at least 12 characters).", show="*")
            if not password:
                return
            if len(password) < 12 or password != simpledialog.askstring("Confirm password", "Repeat password", show="*"):
                messagebox.showerror("Backup", "Passwords must match and contain at least 12 characters.")
                return
            folders = selected()
            if not folders:
                messagebox.showerror("Backup", "Select at least one category.")
                return
            self._storage_job("Encrypted backup", lambda: "Encrypted and verified %s files" %
                              encrypted_backup.create_verified(root, archive, password, folders=folders,
                                  cancelled=self._cancel_transfer.is_set, bytes_progress=self._bytes_progress,
                                  phase=self._job_phase))
        def encrypted_restore():
            launch_preview(self, folders=selected(), destination=root)
        ctk.CTkLabel(self._host, text="Encrypted backups • AES-256-GCM • Password required", font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", pady=(16,4))
        ctk.CTkButton(self._host, text="Create encrypted backup", command=encrypted_create, height=42).pack(anchor="w", pady=8)
        ctk.CTkButton(self._host, text="Preview selected folders…", command=encrypted_restore, height=42).pack(anchor="w", pady=8)
        ctk.CTkButton(self._host, text="Create unencrypted backup", command=create, height=42).pack(anchor="w", pady=8)
        ctk.CTkButton(self._host, text="Restore unencrypted backup", command=recover, height=42).pack(anchor="w", pady=8)

    def _audit(self) -> None:
        ctk.CTkButton(self._host, text="Diagnose driver and USB health",
                      command=lambda: self.show("Developer readiness")).pack(anchor="w", pady=8)
        if self._scan_evidence.status() != "current":
            ctk.CTkLabel(self._host, text=self._scan_evidence.label()).pack(anchor="w")
            return
        for driver in self.station.drivers:
            ctk.CTkLabel(
                self._host,
                text=f"{driver.name} | {driver.version} | {driver.provider} | {driver.signature} | {driver.status}",
            ).pack(anchor="w", pady=2)

    def _installer(self) -> None:
        if os.name != "nt":
            ctk.CTkLabel(self._host, text="Linux uses system ADB, Fastboot, libusb and udev rules. Windows INF packages are not applicable.", wraplength=760).pack(anchor="w", pady=8)
            return
        ctk.CTkLabel(self._host, text=f"Repository: {self.services.repository}", wraplength=760, justify="left").pack(anchor="w", pady=6)
        ctk.CTkLabel(self._host, text=f"Bundled packages: {bundle_dir()}", wraplength=760, justify="left").pack(anchor="w", pady=(0, 8))
        for package_id, label in (
            ("platform-tools", "Android platform-tools"),
            ("google-usb", "ADB and Fastboot USB driver"),
            ("vcom", "MTK VCOM Drivers"),
            ("mediatek", "MediaTek package"),
            ("qualcomm", "Qualcomm package"),
            ("samsung", "Samsung package"),
            ("usbdk", "UsbDk package"),
        ):
            names = PACKAGE_INFS[package_id]
            present = [name for name in names if any(self.services.repository.rglob(name))]
            if names:
                state = "in repository" if len(present) == len(names) else "not in repository"
                detail = f"{', '.join(names)} — {state}"
            else:
                detail = "Downloads the official platform-tools zip from Google."
            ctk.CTkLabel(self._host, text=label, font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(8, 0))
            ctk.CTkLabel(self._host, text=detail, wraplength=760, justify="left").pack(anchor="w")
            if package_id in {"mediatek", "qualcomm", "samsung", "usbdk", "google-usb"}:
                ctk.CTkButton(
                    self._host,
                    text=f"Build local {label}",
                    command=lambda pid=package_id: self._build_local(pid),
                ).pack(anchor="w", pady=4)
            ctk.CTkButton(self._host, text=f"Install {label}", command=lambda pid=package_id: self._package_job(pid, False)).pack(anchor="w", pady=4)

    def _package_job(self, package_id: str, build: bool) -> None:
        self._status = ctk.CTkLabel(self._host, text=f"Working on {package_id}...")
        self._status.pack(anchor="w", pady=4)

        def work() -> None:
            try:
                if build:
                    ok, note = self.services.installer.stage_local(package_id)
                else:
                    ok, note = self.services.installer.install(package_id)
            except Exception as exc:
                ok, note = False, f"{package_id} failed: {exc}"
            self.services.logs.add("install" if ok else "error", note)

            def done() -> None:
                if not ok and signature_blocked(note):
                    messagebox.showwarning(
                        "Windows rejected the driver",
                        "Keep driver signature enforcement enabled. Check Windows Update or use a signed driver "
                        "from the device manufacturer or Google, then rescan. No reboot was requested.",
                    )
                else:
                    messagebox.showinfo("Installer" if ok else "Installer failed", note[:1200])
                self.scan()

            self.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    def _build_local(self, package_id: str) -> None:
        self._package_job(package_id, True)

    def _install(self, package_id: str) -> None:
        self._package_job(package_id, False)

    def _repair(self) -> None:
        if os.name != "nt":
            ctk.CTkLabel(self._host, text="Reconnect the device after installing the Debian package. Check USB access in Devices. Do not run the desktop app as root.", wraplength=760).pack(anchor="w", pady=8)
            ctk.CTkButton(self._host, text="Rescan", command=self.scan).pack(anchor="w")
            return
        result = evaluate(self.station)
        if not result.conflicts:
            ctk.CTkLabel(self._host, text="No conflicts from the last scan.").pack(anchor="w")
        for conflict in result.conflicts:
            ctk.CTkLabel(self._host, text=conflict.title, wraplength=760, justify="left").pack(anchor="w", pady=4)
            package_id = FIX_PACKAGE.get(conflict.fix_id)
            if package_id:
                ctk.CTkButton(
                    self._host,
                    text=f"Install {package_id}",
                    command=lambda pid=package_id: self._package_job(pid, False),
                ).pack(anchor="w", pady=(0, 6))
        for driver_id, package_id in (("samsung", "samsung"), ("usbdk", "usbdk")):
            driver = next((item for item in self.station.drivers if item.id == driver_id), None)
            if driver and driver.status != "installed":
                ctk.CTkButton(
                    self._host,
                    text=f"Install {package_id}",
                    command=lambda pid=package_id: self._package_job(pid, True),
                ).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Add platform-tools to PATH", command=self._fix_tools_path).pack(anchor="w", pady=8)
        ctk.CTkButton(self._host, text="Add Python to PATH", command=self._fix_python_path).pack(anchor="w", pady=4)

    def _fix_tools_path(self) -> None:
        folder = self.services.tools_dir / "platform-tools"
        note = add_user_path(folder)
        self.services.logs.add("activity", note)
        messagebox.showinfo("PATH", note)

    def _fix_python_path(self) -> None:
        folder = Path(os.path.dirname(os.path.realpath(shutil.which("python") or "python")))
        note = add_user_path(folder)
        self.services.logs.add("activity", note)
        messagebox.showinfo("PATH", note)

    def _mtk(self) -> None:
        for label, ok, detail in mtk_ready(self.station):
            ctk.CTkLabel(self._host, text=f"{'OK' if ok else 'NO'}  {label}  {detail}").pack(anchor="w")
        ready = all(ok for _, ok, _ in mtk_ready(self.station))
        for label, extra in (
            ("Detect device", ["gettargetconfig"]),
            ("Read device info", ["printgpt"]),
        ):
            ctk.CTkButton(
                self._host,
                text=label,
                state="normal" if ready else "disabled",
                command=lambda extra=extra: self._run_mtk(extra),
            ).pack(anchor="w", pady=4)
        for label, extra in (
            ("Dump partitions", ["r", "boot,vbmeta", str(self.services.backup_dir)]),
            ("Unlock bootloader", ["da", "seccfg", "unlock"]),
            ("Backup firmware", ["rl", str(self.services.backup_dir)]),
        ):
            ctk.CTkButton(
                self._host,
                text=label,
                state="normal" if ready else "disabled",
                command=lambda extra=extra, title=label: self._confirm_mtk(title, extra),
            ).pack(anchor="w", pady=4)

    def _reboot_menu(self, device):
        from adha_pro.core.reboot import inspect_device, observe_reboot, restart, blocked, LABELS
        if self._storage_busy or self.services.operations.busy:
            messagebox.showinfo("Reboot to", "Wait for the current transfer or backup to finish.")
            return
        reason = blocked(device)
        if reason:
            messagebox.showinfo("Reboot to", reason)
            return
        dialog = ctk.CTkToplevel(self)
        dialog.withdraw()
        dialog.title("Reboot to")
        dialog.transient(self)
        dialog.geometry("510x490")
        dialog.deiconify()
        dialog.wait_visibility()
        dialog.grab_set()
        header = ctk.CTkLabel(dialog,text="Reboot to",font=ctk.CTkFont(size=24,weight="bold"))
        header.pack(anchor="w",padx=24,pady=(22,6))
        note = ctk.CTkLabel(dialog,text="Checking device and current mode…",wraplength=445,justify="left")
        note.pack(anchor="w",padx=24,pady=8)
        timeout_row = ctk.CTkFrame(dialog, fg_color="transparent")
        timeout_row.pack(fill="x", padx=24, pady=4)
        ctk.CTkLabel(timeout_row, text="Wait for return (seconds)", width=190, anchor="w").pack(side="left")
        timeout_entry = ctk.CTkEntry(timeout_row, width=90)
        timeout_entry.insert(0, "120")
        timeout_entry.pack(side="left")
        buttons = ctk.CTkFrame(dialog,fg_color="transparent")
        buttons.pack(fill="x",padx=24)
        close = ctk.CTkButton(dialog,text="Cancel",command=dialog.destroy,fg_color="#475569")
        close.pack(side="bottom",anchor="e",padx=24,pady=18)
        operation = {"lease": None}
        cancel_observation = threading.Event()

        def finish(ok, msg):
            self._storage_busy = False
            if operation["lease"] is not None:
                operation["lease"].release()
                operation["lease"] = None
            self.services.logs.add("activity" if ok else "error",msg)
            if dialog.winfo_exists():
                dialog.destroy()
            (messagebox.showinfo if ok else messagebox.showerror)("Reboot to",msg)
            self.after(1800,self.scan)

        def choose(route, target):
            if self._storage_busy or self.services.operations.busy or not messagebox.askyesno("Confirm restart",
                    f"Restart {route.model or device.name} ({route.serial}) into {LABELS[target]}?\n\nSave your work first. The USB connection will drop and you may need the phone’s buttons to return to Android.",
                    parent=dialog,default="no"):
                return
            try:
                timeout = int(timeout_entry.get())
                if not 1 <= timeout <= 600:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Reboot timeout", "Choose a whole number from 1 to 600 seconds.", parent=dialog)
                return
            try:
                operation["lease"] = self.services.operations.begin("device-reboot", exclusive=True)
            except Exception as exc:
                messagebox.showinfo("Reboot to", str(exc), parent=dialog)
                return
            self._storage_busy = True
            cancel_observation.clear()
            dialog.protocol("WM_DELETE_WINDOW", cancel_observation.set)
            timeout_entry.configure(state="disabled")
            close.configure(text="Cancel observation", command=cancel_observation.set)
            for child in buttons.winfo_children():
                child.destroy()
            note.configure(text="Checking the connection and requesting " + LABELS[target] + "…")
            def send():
                try:
                    msg = restart(device, route, target)
                    self.after(0, lambda: note.configure(
                        text=msg + "\n\nWaiting for the original device to return in the expected mode…"
                    ) if dialog.winfo_exists() else None)
                    observation = observe_reboot(
                        route, target, timeout=timeout, interval=2, cancel=cancel_observation
                    )
                    full = (
                        f"{msg}\n\n{observation.detail}\n"
                        f"Observed after {observation.elapsed_seconds:.1f} seconds · "
                        f"{observation.status.replace('_', ' ')}."
                    )
                    self.after(0, finish, observation.status == "completed", full)
                except Exception as exc:
                    self.after(0,finish,False,str(exc))
            threading.Thread(target=send,daemon=True).start()

        def present(route, error):
            if not dialog.winfo_exists():
                return
            if error:
                note.configure(text=error)
                return
            mode = {"yes":"Fastbootd","no":"Bootloader","unknown":"Fastboot"}.get(route.userspace,"ADB · "+route.state)
            note.configure(text=f"{route.model or device.name}  ·  {route.serial}\n{mode}\n\nAvailable modes vary by model and firmware.")
            for target in route.targets:
                ctk.CTkButton(buttons,text=LABELS[target],height=37,anchor="w",
                              command=lambda t=target:choose(route,t)).pack(fill="x",pady=4)

        def check():
            try:
                route = inspect_device(device)
                self.after(0,present,route,None)
            except Exception as exc:
                self.after(0,present,None,str(exc))
        threading.Thread(target=check,daemon=True).start()

    def _reboot_selected(self, mode, serial):
        matches = [d for d in self.station.devices if d.mode == mode and d.serial == serial]
        if len(matches) == 1:
            self._reboot_menu(matches[0])
        else:
            messagebox.showinfo("Reboot to","Select a single connected device and scan again.")

    def _adb(self) -> None:
        from adha_pro.core.apps import (
            application_details,
            backup_apk,
            list_applications,
            require_application_selection,
            restore_apk,
        )
        from adha_pro.diagnostics.adb_recovery import (
            inspect_server,
            reconnect_device,
            start_server,
            stop_server,
        )
        from adha_pro.diagnostics.tool_selection import resolve_tool

        serials = sorted({d.serial for d in self.station.devices if d.mode.lower() == "adb" and d.serial})
        ctk.CTkLabel(
            self._host,
            text="ADB server controls affect every application using this host server. "
                 "Device recovery below targets one selected serial.",
            wraplength=760, justify="left",
        ).pack(anchor="w", pady=6)
        server_status = ctk.CTkLabel(self._host, text="Reading ADB server ownership and version…",
                                     wraplength=760, justify="left")
        server_status.pack(anchor="w", pady=4)

        def resolver(name):
            return resolve_tool(
                name,
                platform_tools=self.services.tools_dir / "platform-tools",
                bundled_platform_tools=Path(__file__).resolve().parents[2] / "platform-tools",
            )

        def show_server():
            def work():
                evidence = inspect_server(resolver=resolver)
                version = evidence.selected_version or "unknown"
                text = (
                    f"Selected ADB: {evidence.selected_path or 'unavailable'} · version {version}\n"
                    f"Server process: {evidence.server_running if evidence.server_running is not None else 'unknown'} · "
                    f"ownership: {evidence.ownership}\n{evidence.note}"
                )
                self.after(0, lambda: server_status.configure(text=text) if server_status.winfo_exists() else None)

            threading.Thread(target=work, daemon=True).start()

        def server_start():
            try:
                result = start_server(tracker=self.services.operations, resolver=resolver)
                self.services.logs.add("activity", result.detail)
                messagebox.showinfo("Start ADB", result.detail)
            except Exception as exc:
                messagebox.showerror("Start ADB", str(exc))
            show_server()

        def server_stop():
            if not messagebox.askyesno(
                "Stop ADB server",
                "This stops the host-wide ADB server and can disconnect every app and device session using it. "
                "ADHA will refuse while its own device or file operations are active. Continue?",
                default="no",
            ):
                return
            try:
                result = stop_server(
                    tracker=self.services.operations,
                    acknowledge_disruption=True,
                    resolver=resolver,
                )
                self.services.logs.add("activity", result.detail)
                messagebox.showinfo("Stop ADB server", result.detail)
            except Exception as exc:
                messagebox.showerror("Stop ADB server", str(exc))
            show_server()

        ctk.CTkButton(self._host, text="Refresh ADB server evidence", command=show_server).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Start ADB server", command=server_start).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Stop host-wide ADB server…", command=server_stop).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Wireless endpoint manager",
                      command=lambda: self.show("Wireless endpoints")).pack(anchor="w", pady=4)

        if serials:
            choice = ctk.CTkOptionMenu(self._host, values=serials)
            choice.pack(anchor="w", pady=8)
            inventory = ctk.CTkFrame(self._host, fg_color="transparent")
            inventory.pack(fill="both", expand=True, pady=8)
            query = ctk.CTkEntry(inventory, placeholder_text="Search packages")
            query.pack(fill="x", pady=(0, 6))
            app_rows = ctk.CTkScrollableFrame(inventory, height=235, fg_color="transparent")
            app_rows.pack(fill="x", expand=True)
            selected = {"application": None, "serial": None}
            status_label = ctk.CTkLabel(inventory, text="Select a device and load its application inventory.",
                                        wraplength=760, justify="left")
            status_label.pack(anchor="w", pady=6)

            def selected_device():
                serial = choice.get()
                matches = [
                    item for item in self.station.devices
                    if item.mode == "adb" and item.serial == serial
                ]
                if len(matches) != 1 or matches[0].state != "device":
                    raise ValueError("The selected ADB device is missing, ambiguous, or not authorized. Scan again.")
                return serial

            def render_rows(applications):
                selected["application"] = None
                selected["serial"] = None
                for child in app_rows.winfo_children():
                    child.destroy()
                term = query.get().casefold().strip()
                shown = [item for item in applications if term in item.package.casefold()]
                for item in shown:
                    summary = f"{item.package} · {item.classification} · version code {item.version_code or 'unknown'}"
                    ctk.CTkButton(
                        app_rows, text=summary, anchor="w", height=34,
                        command=lambda app=item: choose_app(app),
                    ).pack(fill="x", pady=2)
                status_label.configure(
                    text=f"{len(shown)} of {len(applications)} applications shown. "
                         "APK backup copies installed APK files only, not application data."
                )

            def device_changed(_value=None):
                selected["application"] = None
                selected["serial"] = None
                applications.clear()
                render_rows(applications)
                status_label.configure(
                    text="Device selection changed. Refresh its inventory before selecting an application."
                )

            choice.configure(command=device_changed)
            applications = []
            def refresh_apps():
                try:
                    serial = selected_device()
                    lease = self.services.operations.begin("application-inventory")
                except Exception as exc:
                    messagebox.showerror("Application inventory", str(exc))
                    return
                status_label.configure(text="Reading installed package inventory…")
                selected["application"] = None
                selected["serial"] = None

                def work():
                    nonlocal applications
                    try:
                        applications = list_applications(serial, resolver=resolver)
                        error = None
                    except Exception as exc:
                        error = str(exc)
                    finally:
                        lease.release()

                    def done():
                        if not app_rows.winfo_exists():
                            return
                        if error:
                            status_label.configure(text=f"Inventory unavailable: {error}")
                        else:
                            render_rows(applications)
                    self.after(0, done)

                threading.Thread(target=work, daemon=True).start()

            def choose_app(application):
                try:
                    serial = selected_device()
                    lease = self.services.operations.begin("application-details")
                except Exception as exc:
                    messagebox.showerror("Application inventory", str(exc))
                    return
                selected["application"] = application
                selected["serial"] = serial
                status_label.configure(text=f"Checking version and split APKs for {application.package}…")

                def work():
                    try:
                        version_name, paths = application_details(
                            serial, application.package, resolver=resolver
                        )
                        text = (
                            f"Selected: {application.package} · {application.classification} · "
                            f"version {version_name or 'unknown'} · code "
                            f"{application.version_code or 'unknown'} · {len(paths)} APK file(s)"
                        )
                    except Exception as exc:
                        text = f"Application details unavailable: {exc}"
                    finally:
                        lease.release()
                    self.after(0, lambda: status_label.configure(text=text) if status_label.winfo_exists() else None)

                threading.Thread(target=work, daemon=True).start()

            def backup_selected():
                try:
                    serial = selected_device()
                    application = require_application_selection(
                        selected["application"], selected["serial"], serial
                    )
                    if not messagebox.askyesno(
                        "APK backup",
                        f"Copy the installed APK files for {application.package} from {serial}? "
                        "This does not back up app data.",
                        default="no",
                    ):
                        return
                    destination = filedialog.askdirectory(
                        title="APK backup destination", initialdir=str(self.services.backup_dir)
                    )
                    if destination:
                        self._storage_job(
                            "APK backup",
                            lambda: f"Saved {backup_apk(serial, application.package, destination, resolver=resolver)} "
                                    "APK files (not app data)",
                        )
                except Exception as exc:
                    messagebox.showerror("APK backup", str(exc))

            def restore_selected():
                try:
                    serial = selected_device()
                    folder = filedialog.askdirectory(title="Select an integrity-checked APK backup folder")
                    if folder and messagebox.askyesno(
                        "Restore application",
                        f"Install the verified APK set on {serial}? This does not restore app data.",
                        default="no",
                    ):
                        self._storage_job(
                            "APK restore",
                            lambda: restore_apk(serial, folder, resolver=resolver),
                        )
                except Exception as exc:
                    messagebox.showerror("APK restore", str(exc))

            query.bind("<KeyRelease>", lambda _event: render_rows(applications))
            ctk.CTkButton(self._host, text="Load / refresh applications",
                          command=refresh_apps).pack(anchor="w", pady=4)
            ctk.CTkButton(self._host, text="Back up selected APK set…",
                          command=backup_selected).pack(anchor="w", pady=4)
            ctk.CTkButton(self._host, text="Restore verified APK set…",
                          command=restore_selected).pack(anchor="w", pady=4)
            ctk.CTkButton(self._host,text="Reboot to…",command=lambda:self._reboot_selected("adb",choice.get())).pack(anchor="w",pady=6)

            def install_apk():
                try:
                    serial = selected_device()
                except Exception as exc:
                    messagebox.showerror("Install APK", str(exc))
                    return
                path = filedialog.askopenfilename(filetypes=[("Android APK", "*.apk")])
                if path and messagebox.askyesno("Install APK", f"Install selected APK on {serial}?"):
                    self._run_logged(["adb", "-s", serial, "install", path], False)

            ctk.CTkButton(self._host, text="Install APK…", command=install_apk).pack(anchor="w", pady=4)
            def reconnect():
                try:
                    serial = selected_device()
                    result = reconnect_device(serial, tracker=self.services.operations, resolver=resolver)
                    self.services.logs.add("activity", result.detail)
                    messagebox.showinfo("Reconnect device", result.detail)
                    self.after(1800, self.scan)
                except Exception as exc:
                    messagebox.showerror("Reconnect device", str(exc))
            ctk.CTkButton(self._host, text="Reconnect selected device",
                          command=reconnect).pack(anchor="w", pady=4)
        else:
            ctk.CTkLabel(self._host, text="Connect and authorize an ADB device to manage installed applications.",
                         wraplength=760).pack(anchor="w", pady=8)
        show_server()

    def _developer_sessions(self) -> None:
        from adha_pro.core.developer_sessions import (
            launch_session,
            parse_command_line,
            plan_session,
        )

        ctk.CTkLabel(
            self._host, text="Process-scoped toolchains · no persistent PATH changes",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=6)
        ctk.CTkLabel(
            self._host,
            text="A developer session is environment selection, not a security sandbox. "
                 "ADB server state may still be shared. Saved profiles contain directories only; "
                 "commands from project files are never auto-run.",
            wraplength=760, justify="left",
        ).pack(anchor="w", pady=(0, 10))
        form = ctk.CTkFrame(self._host, corner_radius=12)
        form.pack(fill="x", pady=6)
        entries = {}
        for key, label in (
            ("name", "Profile name"),
            ("project_dir", "Project directory"),
            ("sdk_dir", "Android SDK directory"),
            ("jdk_dir", "JDK directory"),
            ("platform_tools_dir", "Platform-tools directory"),
        ):
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=4)
            ctk.CTkLabel(row, text=label, width=190, anchor="w").pack(side="left")
            entry = ctk.CTkEntry(row, placeholder_text=label)
            entry.pack(side="left", fill="x", expand=True)
            entries[key] = entry
            if key != "name":
                def browse(target=entry, caption=label):
                    folder = filedialog.askdirectory(title=caption)
                    if folder:
                        target.delete(0, "end")
                        target.insert(0, folder)
                ctk.CTkButton(row, text="Browse…", width=90, command=browse).pack(side="left", padx=5)

        command = ctk.CTkEntry(
            form, placeholder_text='Command explicitly approved by you, e.g. "java -version"',
        )
        command.pack(fill="x", padx=12, pady=(8, 4))
        profile_status = ctk.CTkLabel(form, text="Choose or save a profile.", wraplength=760, justify="left")
        profile_status.pack(anchor="w", padx=12, pady=6)
        profile_menu = ctk.CTkOptionMenu(form, values=["No saved profiles"])
        profile_menu.pack(anchor="w", padx=12, pady=4)
        profile_by_label = {}

        def display_profile(profile):
            entries["name"].delete(0, "end")
            entries["name"].insert(0, profile.name)
            for key, value in (
                ("project_dir", profile.project_dir),
                ("sdk_dir", profile.sdk_dir),
                ("jdk_dir", profile.jdk_dir),
                ("platform_tools_dir", profile.platform_tools_dir),
            ):
                entries[key].delete(0, "end")
                if value:
                    entries[key].insert(0, value)
            profile_menu.set(f"{profile.name} · {profile.profile_id[:6]}")
            profile_status.configure(text="Profile loaded. No command was loaded or launched.")

        def refresh_profiles(selected_id=None):
            try:
                profiles = self.services.developer_profiles.list()
                profile_by_label.clear()
                for profile in profiles:
                    profile_by_label[f"{profile.name} · {profile.profile_id[:6]}"] = profile
                labels = list(profile_by_label) or ["No saved profiles"]
                profile_menu.configure(values=labels)
                profile_menu.set(labels[0])
                if selected_id:
                    match = next((p for p in profiles if p.profile_id == selected_id), None)
                    if match:
                        display_profile(match)
            except Exception as exc:
                profile_status.configure(text=f"Saved profiles unavailable: {exc}")

        def load_selected(label):
            profile = profile_by_label.get(label)
            if profile:
                display_profile(profile)

        profile_menu.configure(command=load_selected)

        def save_profile():
            try:
                profile = self.services.developer_profiles.save(
                    entries["name"].get(),
                    entries["project_dir"].get(),
                    sdk_dir=entries["sdk_dir"].get() or None,
                    jdk_dir=entries["jdk_dir"].get() or None,
                    platform_tools_dir=entries["platform_tools_dir"].get() or None,
                )
                refresh_profiles(profile.profile_id)
                self.services.logs.add("activity", "Saved a local developer environment profile.")
            except Exception as exc:
                messagebox.showerror("Developer profile", str(exc), parent=self)

        def remove_profile():
            profile = profile_by_label.get(profile_menu.get())
            if not profile:
                return
            if not messagebox.askyesno(
                "Delete developer profile", f"Delete the local profile “{profile.name}”?",
                parent=self, default="no",
            ):
                return
            try:
                self.services.developer_profiles.delete(profile.profile_id)
                refresh_profiles()
                profile_status.configure(text="Profile deleted. Running processes are unchanged.")
            except Exception as exc:
                messagebox.showerror("Developer profile", str(exc), parent=self)

        def stop_process(process_id):
            process = self._developer_processes.pop(process_id, None)
            if process and process.poll() is None:
                process.terminate()
                profile_status.configure(text="Stop requested for the selected developer process.")

        def launch():
            profile = profile_by_label.get(profile_menu.get())
            if profile is None:
                messagebox.showinfo("Developer session", "Save or select a profile first.", parent=self)
                return
            try:
                argv = parse_command_line(command.get())
                plan = plan_session(profile, argv)
            except (OSError, ValueError) as exc:
                messagebox.showerror("Developer session", str(exc), parent=self)
                return
            change_text = "\n".join(
                f"{key}: {before or '(unset)'} → {after or '(unset)'}"
                for key, before, after in plan.environment_changes
            )
            conflicts = "\n".join(plan.conflicts) or "No unresolved tool conflicts found."
            review = (
                f"Command: {plan.command_path} {' '.join(plan.argv[1:])}\n"
                f"Working directory: {plan.working_directory}\n\n"
                f"Process environment changes:\n{change_text}\n\n"
                f"Tool conflicts:\n{conflicts}\n\n"
                "This is not a security sandbox. ADB server state may be shared. "
                "Only the command shown above will be launched; no Gradle scripts are auto-run."
            )
            if not messagebox.askyesno("Review developer command", review, parent=self, default="no"):
                return
            try:
                process = launch_session(plan, confirm_conflicts=bool(plan.conflicts))
            except (OSError, ValueError) as exc:
                messagebox.showerror("Developer session", str(exc), parent=self)
                return
            self._developer_processes[process.pid] = process
            stop_button.configure(
                text=f"Stop process {process.pid}",
                command=lambda pid=process.pid: stop_process(pid),
            )
            profile_status.configure(text=f"Started process {process.pid} in its selected environment.")
            self.services.logs.add("activity", "Started a user-approved developer command.")

            def read_output():
                output = ""
                if process.stdout:
                    for line in process.stdout:
                        output = (output + line)[-8000:]
                exit_code = process.wait()
                self._developer_processes.pop(process.pid, None)
                shown = output.strip() or "No command output."
                self.after(
                    0,
                    lambda: profile_status.configure(
                        text=f"Process {process.pid} exited with code {exit_code}.\n{shown}"
                    ) if profile_status.winfo_exists() else None,
                )

            threading.Thread(target=read_output, daemon=True).start()

        controls = ctk.CTkFrame(form, fg_color="transparent")
        controls.pack(anchor="w", padx=12, pady=8)
        ctk.CTkButton(controls, text="Save environment", command=save_profile).pack(side="left", padx=(0, 6))
        ctk.CTkButton(controls, text="Delete profile", command=remove_profile).pack(side="left", padx=6)
        ctk.CTkButton(controls, text="Review and launch…", command=launch).pack(side="left", padx=6)
        stop_button = ctk.CTkButton(controls, text="No running process", state="disabled", command=lambda: None)
        stop_button.pack(side="left", padx=6)
        refresh_profiles()

    def _wireless_endpoints(self) -> None:
        from adha_pro.diagnostics.wireless_pairing import (
            WirelessIdentityChanged,
            WirelessPairingManager,
        )

        ctk.CTkLabel(
            self._host, text="Wireless endpoint manager",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=6)
        ctk.CTkLabel(
            self._host,
            text="Android 11+ Wireless debugging only. Enter the exact pairing and connection endpoints shown "
                 "on the device; ADHA does not scan networks or enable legacy TCP debugging. Pairing codes "
                 "are used only for the pairing request and are never saved or activity-logged.",
            wraplength=760, justify="left",
        ).pack(anchor="w", pady=(0, 10))
        try:
            manager = WirelessPairingManager(self.services.data_dir / "wireless-endpoints.json")
        except Exception as exc:
            ctk.CTkLabel(self._host, text=f"Local endpoint state unavailable: {exc}",
                         wraplength=760).pack(anchor="w")
            return

        pairing = ctk.CTkEntry(self._host, placeholder_text="Pairing endpoint shown on Android · host:port")
        pairing.pack(fill="x", pady=4)
        connection = ctk.CTkEntry(self._host, placeholder_text="Connect endpoint shown on Android · host:port")
        connection.pack(fill="x", pady=4)
        code = ctk.CTkEntry(self._host, placeholder_text="Current six-digit pairing code", show="•")
        code.pack(fill="x", pady=4)
        endpoints = ctk.CTkOptionMenu(self._host, values=["No locally paired endpoints"])
        endpoints.pack(anchor="w", pady=6)
        endpoint_by_label = {}
        state = ctk.CTkLabel(self._host, text="No endpoint selected.", wraplength=760, justify="left")
        state.pack(anchor="w", pady=5)
        buttons = ctk.CTkFrame(self._host, fg_color="transparent")
        buttons.pack(anchor="w", pady=4)

        def refresh():
            try:
                endpoint_by_label.clear()
                for item in manager.list():
                    label = (
                        f"{item.connection_endpoint} · "
                        f"{'trusted' if item.trusted_identity else 'identity unverified'} · "
                        f"{'connected' if item.connected else 'disconnected'}"
                    )
                    endpoint_by_label[label] = item
                labels = list(endpoint_by_label) or ["No locally paired endpoints"]
                endpoints.configure(values=labels)
                endpoints.set(labels[0])
                state.configure(
                    text="Local trust is separate from Android-side pairing. Revoke pairing on the phone "
                         "under Developer options → Wireless debugging → Forget this computer."
                )
            except Exception as exc:
                state.configure(text=f"Endpoint list unavailable: {exc}")

        def selected_endpoint():
            item = endpoint_by_label.get(endpoints.get())
            if item is None:
                raise ValueError("Select an explicitly paired endpoint.")
            return item.connection_endpoint

        def run_action(title, action):
            try:
                lease = self.services.operations.begin("wireless-" + title.casefold().replace(" ", "-"))
            except Exception as exc:
                state.configure(text=str(exc))
                return

            def work():
                try:
                    message = action()
                    error = None
                except Exception as exc:
                    message = str(exc)
                    error = exc
                finally:
                    lease.release()
                def done():
                    state.configure(text=message)
                    if error is None:
                        self.services.logs.add("activity", title + " completed for a selected wireless endpoint.")
                    refresh()
                self.after(0, done)
            threading.Thread(target=work, daemon=True).start()

        def pair_endpoint():
            pair_address = pairing.get()
            connect_address = connection.get()
            pairing_code = code.get()
            code.delete(0, "end")
            if not pair_address or not connect_address or not pairing_code:
                messagebox.showinfo("Pair wireless endpoint", "Enter both displayed endpoints and the current code.", parent=self)
                return
            run_action(
                "Wireless pairing",
                lambda: manager.pair(pair_address, pairing_code, connect_address),
            )

        def connect_endpoint():
            try:
                endpoint = selected_endpoint()
            except ValueError as exc:
                messagebox.showinfo("Connect wireless endpoint", str(exc), parent=self)
                return
            try:
                lease = self.services.operations.begin("wireless-connect")
            except Exception as exc:
                state.configure(text=str(exc))
                return

            def connect(confirm=False):
                try:
                    result = manager.connect(endpoint, confirm_identity_change=confirm)
                    self.after(0, lambda: state.configure(text=result))
                    self.services.logs.add("activity", "Connected to an explicitly selected wireless endpoint.")
                    self.after(0, refresh)
                except WirelessIdentityChanged as exc:
                    message = str(exc)
                    def confirm_change(message=message):
                        if not messagebox.askyesno(
                            "Device identity changed",
                            message + "\n\nDo you explicitly trust the device currently at this endpoint?",
                            parent=self, default="no",
                        ):
                            state.configure(text="Identity changed; endpoint remains disconnected.")
                            refresh()
                            return
                        run_action(
                            "Wireless identity confirmation",
                            lambda: manager.connect(endpoint, confirm_identity_change=True),
                        )
                    self.after(0, confirm_change)
                except Exception as exc:
                    self.after(0, lambda: state.configure(text=str(exc)))
                finally:
                    lease.release()
            threading.Thread(target=connect, daemon=True).start()

        def disconnect_endpoint():
            try:
                endpoint = selected_endpoint()
                if not messagebox.askyesno(
                    "Disconnect wireless endpoint", f"Disconnect {endpoint}? Android-side pairing remains active.",
                    parent=self, default="no",
                ):
                    return
            except ValueError as exc:
                messagebox.showinfo("Disconnect wireless endpoint", str(exc), parent=self)
                return
            run_action("Wireless disconnect", lambda: manager.disconnect(endpoint))

        def forget_endpoint():
            try:
                endpoint = selected_endpoint()
            except ValueError as exc:
                messagebox.showinfo("Forget wireless endpoint", str(exc), parent=self)
                return
            if messagebox.askyesno(
                "Forget local endpoint",
                f"Remove {endpoint} from ADHA's local list? This does not revoke Android-side pairing.",
                parent=self, default="no",
            ):
                manager.forget(endpoint)
                refresh()

        ctk.CTkButton(buttons, text="Pair…", command=pair_endpoint).pack(side="left", padx=(0, 6))
        ctk.CTkButton(buttons, text="Connect selected", command=connect_endpoint).pack(side="left", padx=6)
        ctk.CTkButton(buttons, text="Disconnect selected", command=disconnect_endpoint).pack(side="left", padx=6)
        ctk.CTkButton(buttons, text="Forget local record", command=forget_endpoint).pack(side="left", padx=6)
        refresh()

    def _fastboot(self) -> None:
        serials = sorted({d.serial for d in self.station.devices if d.mode.lower() == "fastboot" and d.serial})
        if not serials:
            ctk.CTkLabel(self._host, text="Connect a Fastboot device and scan first.").pack(anchor="w")
            ctk.CTkButton(self._host, text="Scan", command=lambda: (self.scan(), self.after(3000, lambda: self.show("Fastboot") if self._title.cget("text") == "Fastboot" else None))).pack(anchor="w")
            return
        choice = ctk.CTkOptionMenu(self._host, values=serials)
        choice.pack(anchor="w", pady=8)
        def args(*parts):
            return ["fastboot", "-s", choice.get(), *parts]
        ctk.CTkButton(self._host, text="Get device info", command=lambda: self._run_logged(args("getvar", "all"), False)).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Reboot to…", command=lambda: self._reboot_selected("fastboot",choice.get())).pack(anchor="w", pady=4)
        ctk.CTkLabel(self._host, text="Advanced operations can erase data or render a phone unbootable.", wraplength=760).pack(anchor="w", pady=12)
        ctk.CTkButton(self._host, text="Unlock bootloader", command=lambda: self._confirm_and_run("Unlock bootloader", args("flashing", "unlock"))).pack(anchor="w", pady=4)
        def flash():
            serial = choice.get()
            path = filedialog.askopenfilename(title="Boot image to flash")
            if path and messagebox.askyesno("Flash boot image", f"Write boot partition on {serial}? This may render the phone unbootable."):
                self._run_logged(["fastboot", "-s", serial, "flash", "boot", path], False)
        ctk.CTkButton(self._host, text="Flash boot image", command=flash).pack(anchor="w", pady=4)

    def _confirm_mtk(self, title: str, extra: list[str]) -> None:
        if not messagebox.askyesno(title, "This can wipe data or rewrite partitions on a connected phone. Continue?"):
            return
        if "unlock" in extra and not messagebox.askyesno(title, "Confirm again. Unlocking erases user data on a real device."):
            return
        self._run_mtk(extra)

    def _run_mtk(self, extra: list[str]) -> None:
        try:
            args, root, env = mtk_invocation(extra)
        except FileNotFoundError as exc:
            self.services.logs.add("error", str(exc))
            messagebox.showerror("MTKClient", str(exc))
            return

        def work() -> None:
            code, text = run_cmd(args, timeout=180, cwd=str(root), env=env)
            kind = "activity" if code == 0 else "error"
            self.services.logs.add(kind, f"{' '.join(args)}\n{text[:2000]}")
            self.after(0, lambda: messagebox.showinfo("Output", (text or f"exit {code}")[:1400]))

        threading.Thread(target=work, daemon=True).start()

    def _confirm_and_run(self, title: str, args: list[str]) -> None:
        if not messagebox.askyesno(title, "This can wipe data or rewrite partitions on a connected phone. Continue?"):
            return
        if "unlock" in args and not messagebox.askyesno(title, "Confirm again. Unlocking erases user data on a real device."):
            return
        self._run_logged(args, False)

    def _run_logged(self, args: list[str], _destructive: bool) -> None:
        resolved_args = list(args)
        if args and args[0] in {"adb", "fastboot"}:
            from adha_pro.diagnostics.tool_selection import resolve_tool
            resolved, note = resolve_tool(
                args[0],
                platform_tools=self.services.tools_dir / "platform-tools",
                bundled_platform_tools=Path(__file__).resolve().parents[2] / "platform-tools",
            )
            if resolved is None:
                self.services.logs.add("error", note)
                messagebox.showerror("Command", note)
                return
            resolved_args = [str(resolved), *args[1:]]
            self.services.logs.add("activity", note)
        elif not shutil.which(args[0]) and args[0] not in {"python"}:
            note = f"{args[0]} is not on PATH."
            self.services.logs.add("error", note)
            messagebox.showerror("Command", note)
            return

        def work() -> None:
            lease = None
            try:
                if args and args[0] in {"adb", "fastboot"}:
                    lease = self.services.operations.begin(" ".join(args[:2]))
                code, text = run_cmd(resolved_args, timeout=120)
                kind = "activity" if code == 0 else "error"
                self.services.logs.add(kind, f"{' '.join(args)}\n{text[:2000]}")
                self.after(0, lambda: messagebox.showinfo("Output", (text or f"exit {code}")[:1400]))
            except Exception as exc:
                self.after(0, lambda: messagebox.showerror("Command", str(exc)))
            finally:
                if lease is not None:
                    lease.release()

        threading.Thread(target=work, daemon=True).start()

    def _reports(self) -> None:
        def save(kind: str) -> None:
            if kind == "json":
                path = filedialog.asksaveasfilename(defaultextension=".json")
                if path:
                    write_json(Path(path), self.station)
            elif kind == "html":
                path = filedialog.asksaveasfilename(defaultextension=".html")
                if path:
                    write_html(Path(path), self.station)
            else:
                path = filedialog.asksaveasfilename(defaultextension=".pdf")
                if path:
                    write_pdf(Path(path), self.station)
            if path:
                self.services.logs.add("activity", f"Wrote {kind} report to {path}")

        ctk.CTkButton(self._host, text="Export JSON", command=lambda: save("json")).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Export HTML", command=lambda: save("html")).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Export PDF", command=lambda: save("pdf")).pack(anchor="w", pady=4)

        def save_evidence():
            path = filedialog.asksaveasfilename(
                defaultextension=".json", filetypes=[("Versioned evidence JSON", "*.json")]
            )
            if not path:
                return
            try:
                payload = self.plugins.invoke(
                    "adha.evidence-json", "serialize",
                    {
                        "device.count": str(len(self.station.devices)),
                        "scan.status": self._scan_evidence.status(),
                        "scan.sampled_at": (
                            self._scan_evidence.sampled_at.isoformat()
                            if self._scan_evidence.sampled_at else "unknown"
                        ),
                        "host.platform": self.station.env.os_name[:100],
                    },
                    1,
                )
                Path(path).write_bytes(payload)
            except (OSError, ValueError) as exc:
                messagebox.showerror("Evidence export", str(exc))
                return
            self.services.logs.add("activity", "Wrote versioned evidence JSON")

        ctk.CTkButton(
            self._host, text="Export versioned evidence JSON…", command=save_evidence
        ).pack(anchor="w", pady=4)

    def _activity(self) -> None:
        query = ctk.CTkEntry(self._host, placeholder_text="Search recent activity")
        query.pack(fill="x", pady=8)
        results = ctk.CTkFrame(self._host, fg_color="transparent")
        results.pack(fill="x")
        def render(*_):
            for child in results.winfo_children():
                child.destroy()
            term = query.get().casefold()
            for row in self.services.logs.recent(200):
                line = f"{row['created_at']}  {row['kind']}  {row['message']}"
                if term in line.casefold():
                    ctk.CTkLabel(results, text=line[:500], wraplength=760, justify="left").pack(anchor="w", pady=3)
        query.bind("<KeyRelease>", render)
        render()

    def _flight_recorder(self) -> None:
        from adha_pro.diagnostics.flight_recorder import FlightRecorder

        recorder = FlightRecorder(self.services.data_dir / "flight-recorder.json")
        ctk.CTkLabel(self._host, text="Connection Flight Recorder",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(
            self._host,
            text="Opt-in recording is bounded to the latest 2,000 connection and diagnostic events. "
                 "Uncertain identity is marked, never guessed.",
            wraplength=760, justify="left",
        ).pack(anchor="w", pady=8)
        status = ctk.CTkLabel(self._host, text=f"{len(recorder.events)} saved events")
        status.pack(anchor="w", pady=6)

        def refresh():
            status.configure(text=("Recording" if recorder.recording else "Stopped") +
                             f" · {len(recorder.events)} saved events")

        def start():
            recorder.start()
            recorder.record("diagnostic", "session started")
            refresh()
        def stop():
            recorder.record("diagnostic", "session stopped")
            recorder.stop()
            refresh()
        def marker():
            text = simpledialog.askstring("Technician marker", "Example: changed cable, switched port")
            if text:
                recorder.marker(text)
                refresh()
        def clear():
            if messagebox.askyesno("Delete flight recorder", "Delete all saved connection timeline events?"):
                recorder.clear()
                refresh()

        ctk.CTkButton(self._host, text="Start recording", command=start).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Add technician marker", command=marker).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Stop recording", command=stop).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Delete recorder data", command=clear, fg_color="#7f1d1d").pack(anchor="w", pady=8)

    def _casebook(self) -> None:
        from adha_pro.core.casebook import Casebook

        book = Casebook(self.services.data_dir / "repair-cases")
        ctk.CTkLabel(self._host, text="Repair Casebook",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(
            self._host,
            text="Cases remain local. Customer contact information is not collected.",
            wraplength=760, justify="left",
        ).pack(anchor="w", pady=8)
        symptom = ctk.CTkEntry(self._host, placeholder_text="Reported symptom", width=520)
        symptom.pack(anchor="w", pady=6)
        case_choice = ctk.CTkOptionMenu(self._host, values=["approved", "declined"])
        case_choice.set("approved")
        case_choice.pack(anchor="w", pady=4)

        def create():
            try:
                case = book.create(symptom.get(), case_choice.get())
                messagebox.showinfo("Repair case", f"Created case {case.case_id}")
            except ValueError as exc:
                messagebox.showerror("Repair case", str(exc))

        ctk.CTkButton(self._host, text="Create repair case", command=create).pack(anchor="w", pady=6)
        cases = sorted((book.directory.glob("*.json")))
        for path in cases:
            try:
                case = book.load(path.stem)
            except (OSError, ValueError, KeyError, TypeError):
                continue
            card = ctk.CTkFrame(self._host, corner_radius=12)
            card.pack(fill="x", pady=4)
            ctk.CTkLabel(card, text=f"{case.case_id} · {case.status}",
                         font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=12, pady=(8, 2))
            ctk.CTkLabel(card, text=case.symptom, wraplength=680).pack(anchor="w", padx=12, pady=(0, 8))
            def add_note(case_id=case.case_id):
                marker = simpledialog.askstring(
                    "Technician marker", "Add a note to this case", parent=self
                )
                if marker and marker.strip():
                    try:
                        self.plugins.invoke(
                            "adha.bench-operations", "record_marker", case_id, marker
                        )
                        self.show("Repair casebook")
                    except (OSError, ValueError) as exc:
                        messagebox.showerror("Repair case", str(exc))
            ctk.CTkButton(card, text="Add case note…", command=add_note).pack(
                anchor="w", padx=12, pady=(0, 8)
            )
            def export_case(case_id=case.case_id):
                path = filedialog.asksaveasfilename(defaultextension=".zip", filetypes=[("Case export", "*.zip")])
                if path:
                    book.export(case_id, Path(path))
            ctk.CTkButton(card, text="Export this case", command=export_case).pack(anchor="w", padx=12, pady=(0, 10))

    def _support(self):
        import webbrowser
        from adha_pro.diagnostics.support import export_support, review_export
        ctk.CTkLabel(self._host, text="Troubleshooting & support", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(self._host, text="Unlock your phone, select File Transfer, and open its storage in your desktop file manager. For ADB, enable debugging and approve the phone prompt.", wraplength=760, justify="left").pack(anchor="w", pady=8)
        ctk.CTkLabel(self._host, text="Export recent events, runtime exceptions, startup errors and USB diagnostics. Redaction is best effort. Review the ZIP before sharing.", wraplength=760, justify="left").pack(anchor="w", pady=8)
        include_logs = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self._host, text="Include raw application and startup logs", variable=include_logs).pack(anchor="w", pady=6)
        def review():
            details = review_export(self.station, self.services.logs, self.services.data_dir, include_logs=bool(include_logs.get()))
            window = ctk.CTkToplevel(self)
            window.title("Support export review")
            window.geometry("700x480")
            output = ctk.CTkTextbox(window)
            output.pack(fill="both", expand=True, padx=12, pady=12)
            output.insert("1.0", "\n".join([
                "Contents:",
                *(f"• {name}" for name in details["contents"]),
                "",
                details["redaction"],
                f"Raw logs: {'included' if details['raw_logs_included'] else 'excluded'}",
                "Backup archives: excluded",
                "Customer contact information: excluded",
            ]))
            output.configure(state="disabled")
        def save():
            path = filedialog.asksaveasfilename(defaultextension=".zip", filetypes=[("Support archive", "*.zip")])
            if path:
                self._storage_job("Support export", lambda: export_support(
                    Path(path), self.station, self.services.logs, self.services.data_dir,
                    include_logs=bool(include_logs.get())))
        ctk.CTkButton(self._host, text="Review export contents", command=review).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Save diagnostic ZIP", command=save, height=42).pack(anchor="w", pady=8)
        def hardware():
            import json
            from adha_pro.diagnostics.usb_details import details
            window = ctk.CTkToplevel(self)
            window.title("USB hardware diagnostics")
            window.geometry("800x550")
            output = ctk.CTkTextbox(window)
            output.pack(fill="both", expand=True, padx=12, pady=12)
            output.insert("1.0", json.dumps(details(), indent=2))
            output.configure(state="disabled")

        def record_manual_check():
            check_id = simpledialog.askstring(
                "Manual hardware check", "Check identifier (for example: usb-cable)", parent=self
            )
            if not check_id:
                return
            passed = messagebox.askyesnocancel(
                "Manual hardware check",
                "Did the technician-observed check pass?\n\n"
                "Yes = pass · No = fail · Cancel = leave unrecorded",
                parent=self,
            )
            if passed is None:
                return
            notes = simpledialog.askstring(
                "Manual hardware check", "Optional technician note", parent=self
            )
            try:
                observation = self.plugins.invoke(
                    "adha.hardware-checkup", "record_observation",
                    check_id.strip(), "pass" if passed else "fail", notes or "",
                )
                self.services.logs.add(
                    "activity",
                    f"Recorded manual hardware observation {observation.check_id}: {observation.outcome}.",
                )
                messagebox.showinfo(
                    "Manual hardware check",
                    f"{observation.check_id}: {observation.outcome} "
                    f"({observation.source.replace('_', ' ')}).",
                    parent=self,
                )
            except (OSError, ValueError) as exc:
                messagebox.showerror("Manual hardware check", str(exc), parent=self)

        ctk.CTkButton(self._host, text="View USB hardware diagnostics", command=hardware).pack(anchor="w", pady=8)
        ctk.CTkButton(
            self._host, text="Record technician-observed check…",
            command=record_manual_check,
        ).pack(anchor="w", pady=4)
        ctk.CTkButton(self._host, text="Open issue tracker", command=lambda: webbrowser.open("https://github.com/kyliewalker90/ADHA/issues")).pack(anchor="w", pady=8)

    def _settings(self) -> None:
        from adha_pro import __version__
        from adha_pro.core.updates import check
        import webbrowser
        panel = ctk.CTkFrame(self._host, corner_radius=14)
        panel.pack(fill="x", pady=(0,16))
        ctk.CTkLabel(panel,text=f"ADHA Pro  {__version__}",font=ctk.CTkFont(size=20,weight="bold")).pack(anchor="w",padx=18,pady=(16,4))
        info = ctk.CTkLabel(panel,text="Check GitHub for stable releases. Downloads are manual.",wraplength=620,justify="left")
        info.pack(anchor="w",padx=18,pady=4)
        def render():
            if not panel.winfo_exists():
                return
            message,url = getattr(self,"_update_result",("",None))
            if message:
                info.configure(text=message)
            review.pack_forget()
            if url:
                review.configure(command=lambda:webbrowser.open(url))
                review.pack(side="left",padx=4,pady=14)
            action.configure(state="normal")
        def start():
            if getattr(self,"_checking_updates",False):
                return
            self._checking_updates = True
            self._update_result = ("Checking GitHub…",None)
            render()
            action.configure(state="disabled")
            def worker():
                try:
                    self._update_result = check()
                except Exception:
                    self._update_result = ("Check failed. Try again later.",None)
                finally:
                    self._checking_updates = False
            threading.Thread(target=worker,daemon=True).start()
            poll()
        def poll():
            if not panel.winfo_exists():
                return
            if getattr(self,"_checking_updates",False):
                action.configure(state="disabled")
                panel.after(200,poll)
            else:
                render()
        action = ctk.CTkButton(panel,text="Check for updates",command=start)
        action.pack(side="left",padx=18,pady=14)
        review = ctk.CTkButton(panel,text="View releases on GitHub")
        render()
        poll()
        appearance = ctk.CTkOptionMenu(self._host, values=["dark", "light", "system"], command=ctk.set_appearance_mode)
        appearance.set("dark")
        appearance.pack(anchor="w", pady=8)
        ctk.CTkLabel(self._host, text=f"Driver repository\n{self.services.repository}", justify="left").pack(anchor="w", pady=6)
        ctk.CTkLabel(self._host, text=f"Backup directory\n{self.services.backup_dir}", justify="left").pack(anchor="w", pady=6)
        ctk.CTkButton(self._host, text="Clear log", command=self._clear_log).pack(anchor="w", pady=8)

    def _clear_log(self) -> None:
        self.services.logs.clear()
        self.show("Activity")
