"""Presentation components for the desktop recovery workflow."""
from pathlib import Path
import tempfile
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

from adha_pro.core import recovery, rehearsal
from adha_pro.core.storage import FOLDERS

PANEL = ("#ffffff", "#152338")
MUTED = ("#42546c", "#adc1d7")
ACCENT = ("#086955", "#63e6bf")
WARNING = ("#934711", "#ffc285")
ACTION = "#08765f"
HOVER = "#075c4c"


def capacity(size):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:,} B" if unit == "B" else f"{size:,.1f} {unit}"
        size /= 1024


def panel(parent):
    return ctk.CTkFrame(parent, corner_radius=14, fg_color=PANEL)


def launch_preview(app, archive=None, folders=FOLDERS, destination=None):
    if app._storage_busy:
        messagebox.showinfo("Restore preview", "Wait for the current transfer to finish.")
        return
    if not folders:
        messagebox.showinfo("Restore preview", "Select at least one category.")
        return
    if not archive:
        archive = filedialog.askopenfilename(
            title="Choose an encrypted backup", initialdir=str(app.services.backup_dir),
            filetypes=[("ADHA encrypted backup", "*.adhaenc")])
    if not archive:
        return
    password = simpledialog.askstring("Restore preview", "Enter the backup password.", show="*", parent=app)
    if not password:
        return
    # Reopen portable storage in the worker thread rather than sharing WinRT objects.
    target = str(destination) if destination is not None else None
    app._storage_job("Restore preview", lambda: recovery.preview(
        archive, password, target, folders, app._cancel_transfer.is_set,
        app._bytes_progress, app._job_phase), on_success=lambda result: PreviewWindow(app, result))


def launch_rehearsal(app, archive=None, folders=FOLDERS, parent=None):
    title = "Restore rehearsal"
    owner = parent or app
    if app._storage_busy:
        messagebox.showinfo(title, "Wait for the current transfer to finish.", parent=owner)
        return
    if not archive:
        archive = filedialog.askopenfilename(
            title="Choose an encrypted backup", initialdir=str(app.services.backup_dir),
            filetypes=[("ADHA encrypted backup", "*.adhaenc")], parent=owner)
    if not archive:
        return
    scratch = tempfile.gettempdir()
    warning = (
        "No phone or existing destination folder will be changed. To prove the restore works, "
        f"ADHA will write decrypted copies to a new temporary folder inside:\n{scratch}\n\n"
        "ADHA removes the folder afterward, but this is not secure erasure. A crash or interruption "
        "of the app itself can leave plaintext behind. Use this only on a trusted computer.\n\n"
        "Run the rehearsal?"
    )
    if not messagebox.askyesno(title, warning, parent=owner):
        return
    password = simpledialog.askstring(title, "Enter the backup password.", show="*", parent=owner)
    if not password:
        return

    def run():
        receipt = rehearsal.rehearse(
            archive, password, folders=folders, scratch_parent=scratch,
            cancelled=app._cancel_transfer.is_set, bytes_progress=app._bytes_progress,
            phase=app._job_phase)
        if not receipt.files:
            return "No files to rehearse in the selected backup folders."
        noun = "file" if receipt.files == 1 else "files"
        return (f"Trial-restored and verified {receipt.files:,} {noun} "
                f"({capacity(receipt.bytes)}). Temporary files removed.")

    app._storage_job(title, run)


class PreviewWindow(ctk.CTkToplevel):
    PAGE = 30

    def __init__(self, app, plan):
        super().__init__(app)
        self.app, self.plan = app, plan
        self.title("Restore preview  ·  ADHA Pro")
        self.transient(app)
        self.geometry("920x700")
        self.minsize(760, 550)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.page = 0
        header = panel(self)
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 8))
        heading = "Compare files" if plan.destination else "Inside your backup"
        ctk.CTkLabel(header, text=heading, font=ctk.CTkFont(size=23, weight="bold")).pack(
            anchor="w", padx=18, pady=(12, 0))
        self.source = ctk.CTkLabel(header, anchor="w", justify="left", text_color=MUTED,
                                   text=plan.archive.name + "   /   " + (plan.destination or "No destination selected"))
        self.source.pack(anchor="w", padx=18, pady=(0, 6))
        header.bind("<Configure>", lambda e: self.source.configure(wraplength=max(340, e.width - 44)))
        states = [recovery.MISSING, recovery.SAME, recovery.DIFFERENT, recovery.BLOCKED]
        counts = {state: 0 for state in states}
        total = 0
        for item in plan.entries:
            total += item.size
            if plan.destination:
                counts[item.state] += 1
        summary = f"{len(plan.entries):,} verified   /   {capacity(total)}"
        if plan.destination:
            summary += "     " + "    ".join(f"{n:,} {s.lower()}" for s, n in counts.items())
        ctk.CTkLabel(header, text=summary, text_color=ACCENT, font=ctk.CTkFont(weight="bold"),
                     wraplength=680, justify="left").pack(anchor="w", padx=18, pady=(0, 12))

        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.grid(row=1, column=0, sticky="ew", padx=20, pady=6)
        self.query = ctk.CTkEntry(filters, placeholder_text="Search file names and folders", height=36)
        self.query.pack(side="left", fill="x", expand=True)
        self.query.bind("<KeyRelease>", self.filter)
        categories = sorted({e.path.parts[0] for e in plan.entries})
        self.category = ctk.CTkOptionMenu(filters, values=["All folders"] + categories, command=self.filter)
        self.category.pack(side="left", padx=(10, 0))
        self.status_filter = ctk.CTkOptionMenu(filters, values=["All statuses"] + states, command=self.filter)
        if plan.destination:
            self.status_filter.pack(side="left", padx=(10, 0))
        ctk.CTkButton(filters, text="Compare folder…", width=125, command=self.compare).pack(
            side="right", padx=(10, 0))
        ctk.CTkButton(filters, text="Rehearse…", width=96, command=self.rehearse).pack(
            side="right", padx=(10, 0))

        hint = ("Only missing files can be restored here. For a different version, compare an empty folder."
                if plan.destination else "Choose a folder to see what is missing. Nothing has been written.")
        ctk.CTkLabel(self, text=hint, text_color=MUTED).grid(row=2, column=0, sticky="w", padx=20)
        self.rows = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.rows.grid(row=3, column=0, sticky="nsew", padx=20, pady=6)
        pages = ctk.CTkFrame(self, fg_color="transparent")
        pages.grid(row=4, column=0, sticky="ew", padx=20, pady=6)
        self.range = ctk.CTkLabel(pages)
        self.range.pack(side="left")
        self.next = ctk.CTkButton(pages, text="Next", width=76, command=lambda: self.move(1))
        self.next.pack(side="right")
        self.prev = ctk.CTkButton(pages, text="Previous", width=84, command=lambda: self.move(-1))
        self.prev.pack(side="right", padx=6)
        footer = panel(self)
        footer.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 18))
        self.detail = ctk.CTkLabel(footer, anchor="w", justify="left", wraplength=450)
        self.detail.pack(side="left", padx=14, pady=12)
        self.restore = ctk.CTkButton(footer, text="Restore filtered files", height=38, fg_color=ACTION,
                                     hover_color=HOVER, command=lambda: self.confirm(self.pending))
        if plan.destination:
            self.restore.pack(side="right", padx=12, pady=10)
        self.filter()
        self.after(100, self.lift)

    def rehearse(self):
        launch_rehearsal(self.app, self.plan.archive, self.plan.folders, parent=self)

    def compare(self):
        folder = filedialog.askdirectory(title="Choose a folder to compare", parent=self)
        if folder:
            archive = self.plan.archive
            self.destroy()
            launch_preview(self.app, archive, folders=self.plan.folders, destination=Path(folder))

    def filter(self, *_):
        category = self.category.get()
        state = self.status_filter.get()
        self.matches = self.plan.find(self.query.get(), None if category == "All folders" else category,
                                      None if state == "All statuses" else state)
        self.pending = [e for e in self.matches if e.state == recovery.MISSING]
        needed = sum(e.size for e in self.pending)
        free = self.plan.free
        fits = free is None or needed <= free
        if self.plan.destination:
            text = f"{len(self.pending):,} missing across all matching pages   /   {capacity(needed)}"
            text += "\n" + ("Free space unknown" if free is None else f"{capacity(free)} free")
            if not fits:
                text += "   ·   Insufficient space"
            self.detail.configure(text=text, text_color=ACCENT if fits else WARNING)
            self.restore.configure(state="normal" if fits and self.pending else "disabled")
        else:
            self.detail.configure(text="Preview only   /   Close this window to clear the file list.")
        self.page = 0
        self.move(0)

    def move(self, step):
        self.page += step
        for widget in self.rows.winfo_children():
            widget.destroy()
        start = self.PAGE * self.page
        end = min(start + self.PAGE, len(self.matches))
        self.range.configure(text=f"{start + 1 if end else 0}–{end} of {len(self.matches):,}")
        self.prev.configure(state="normal" if start else "disabled")
        self.next.configure(state="normal" if end < len(self.matches) else "disabled")
        if not self.matches:
            ctk.CTkLabel(self.rows, text="No files match this selection.").pack(pady=24)
        for item in self.matches[start:end]:
            row = panel(self.rows)
            row.pack(fill="x", pady=3)
            if item.state == recovery.MISSING:
                ctk.CTkButton(row, text="Restore", width=78, command=lambda e=item: self.confirm([e])).pack(
                    side="right", padx=10)
            color = WARNING if item.state in (recovery.DIFFERENT, recovery.BLOCKED) else MUTED
            ctk.CTkLabel(row, text=item.state, text_color=color, width=76).pack(side="right", padx=8)
            ctk.CTkLabel(row, text=capacity(item.size), width=84).pack(side="right", padx=4)
            ctk.CTkLabel(row, text=item.path.as_posix(), wraplength=380, justify="left").pack(
                side="left", padx=12, pady=7)
        self.rows._parent_canvas.yview_moveto(0)

    def confirm(self, items):
        if not items or self.app._storage_busy:
            return
        plan = self.plan
        name = items[0].path.as_posix() if len(items) == 1 else f"{len(items):,} matching files"
        text = (f"Restore {name} ({capacity(sum(e.size for e in items))}) to\n{plan.destination}?\n\n"
                "Existing files will be skipped. Cancelling keeps files already restored.")
        if not messagebox.askyesno("Confirm recovery", text, parent=self):
            return
        password = simpledialog.askstring("Unlock again", "Re-enter the backup password.", show="*", parent=self)
        if password:
            paths = {e.path for e in items}
            app = self.app
            self.destroy()
            app._storage_job("Encrypted restore", lambda: "Restored %s files. Skipped %s existing files." %
                             recovery.recover(plan, paths, password, cancelled=app._cancel_transfer.is_set,
                                              bytes_progress=app._bytes_progress))
