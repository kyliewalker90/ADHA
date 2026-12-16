"""Standalone demo entry point. Run from an extracted Windows preview bundle."""
from pathlib import Path
import tempfile

from adha_pro.core.encrypted_backup import create_verified
from types import SimpleNamespace

from adha_pro.ui.app import AuditorWindow
from adha_pro.database.store import LogStore

HERE = Path(__file__).resolve().parent
PASSWORD = "restore-demo"


def prepare(folder):
    """Make a small, repeatable comparison using synthetic documents only."""
    data = folder / "Preview data"
    phone = data / "Demo phone"
    archive = data / "backups" / "Weekend trip.adhaenc"
    if not archive.exists():
        (phone / "Documents").mkdir(parents=True, exist_ok=True)
        archive.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as temp:
            original = Path(temp)
            (original / "Documents").mkdir()
            (original / "Download").mkdir()
            (original / "Documents" / "Itinerary.txt").write_text("Train at 10 am.")
            (original / "Documents" / "Packing list.txt").write_text("Hat, jacket, charger.")
            (original / "Download" / "Ticket.txt").write_text("Demo ticket, seat 12A.")
            for name, text in [("Itinerary.txt", "Train at 11 am."),
                               ("Packing list.txt", "Hat, jacket, charger.")]:
                file = phone / "Documents" / name
                if not file.exists():
                    with file.open("x") as out:
                        out.write(text)
            create_verified(original, archive, PASSWORD)
    return data, phone


class PreviewApp(AuditorWindow):
    def scan(self):
        # The sample needs no device discovery or driver queries.
        pass

    def _onboarding(self):
        pass

    def __init__(self, data, phone):
        services = SimpleNamespace(data_dir=data, backup_dir=data / "backups", logs=LogStore(data / "activity.sqlite"))
        super().__init__(services)
        self.geometry("1080x740")
        self.title("ADHA Pro 1.7.0   /   Restore Preview")
        self._storage_root = self._storage_current = phone
        for name, button in self._nav_buttons.items():
            if name not in ("Backup & restore", "Activity"):
                button.pack_forget()
        import customtkinter as ctk
        ctk.CTkLabel(self._nav, text="SAMPLE BACKUP", text_color="#63e6bf").pack(anchor="w", padx=16, pady=(26, 0))
        ctk.CTkLabel(self._nav, text="Weekend trip", font=ctk.CTkFont(size=17, weight="bold")).pack(anchor="w", padx=16)
        ctk.CTkLabel(self._nav, text="Choose Preview and enter the sample password.",
                     justify="left", wraplength=170).pack(anchor="w", padx=16, pady=(6, 4))
        ctk.CTkLabel(self._nav, text=PASSWORD, font=ctk.CTkFont(size=17, weight="bold")).pack(anchor="w", padx=16)
        ctk.CTkLabel(self._nav, text="Find the missing ticket. Restore it to Demo phone, then compare again.",
                     wraplength=170, justify="left").pack(anchor="w", padx=16, pady=10)
        self.show("Backup & restore")


if __name__ == "__main__":
    PreviewApp(*prepare(HERE)).mainloop()
