"""Exercise the desktop transfer handlers with real queues and disposable files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from adha_pro.core.batch import BatchJobs
from adha_pro.core.transfer_checks import Preflight
from adha_pro.ui.app import AuditorWindow


class TransferHandlersTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.source = root / "original" / "DCIM"
        self.source.mkdir(parents=True)
        self.destination = root / "output"
        self.destination.mkdir()
        self.files = tuple(self.source / name for name in ("a.txt", "b.txt"))
        for path in self.files:
            path.write_text(path.name, encoding="utf-8")
        self.results = []
        batches = BatchJobs(root / "queue.sqlite")
        self.app = SimpleNamespace(
            services=SimpleNamespace(batches=batches),
            _cancel_transfer=Event(),
            _job_phase=lambda _text: None,
            _bytes_progress=lambda _done, _total: None,
            _active_transfer_targets=lambda: (),
            _storage_root=root / "other-phone",
            _storage_job=lambda title, work: self.results.append((title, work())),
        )

    def test_desktop_queue_and_resume_use_the_original_nested_folder(self):
        AuditorWindow._queue_batch(self.app, self.source, self.files, self.destination)
        batch = self.app.services.batches.recent()[0]
        self.assertEqual(batch["total"], 2)
        self.assertEqual(list(self.destination.iterdir()), [])
        self.assertIn("queued", self.results[-1][1])
        AuditorWindow._run_batch(self.app, batch["id"])
        self.assertEqual(self.app.services.batches.recent()[0]["completed"], 2)
        for path in self.files:
            self.assertEqual((self.destination / path.name).read_bytes(), path.read_bytes())

    def test_no_batch_is_created_when_preflight_reports_low_space(self):
        with patch("adha_pro.core.transfer_checks.preflight", return_value=Preflight(20, 0, ())):
            with self.assertRaisesRegex(ValueError, "Free space"):
                AuditorWindow._queue_batch(self.app, self.source, self.files, self.destination)
        self.assertEqual(self.app.services.batches.recent(), [])
        self.assertEqual(list(self.destination.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
