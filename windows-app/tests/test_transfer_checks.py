import errno
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adha_pro.core.transfer_checks import (
    ACTIVE_OVERLAP, DUPLICATE_TARGET, NESTED_TARGET, OUTSIDE_DESTINATION,
    classify_error, format_preflight, preflight,
)


class CapacityTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)

    def test_unverified_partial_is_not_credited(self):
        (self.root / "a.adha-part").write_bytes(b"123")
        with patch("adha_pro.core.transfer_checks.shutil.disk_usage") as usage:
            usage.return_value.free = 12
            result = preflight(self.root, [(self.root / "a", 8), ("b", 7)])
            self.assertEqual((result.required_bytes, result.available_bytes), (15, 12))
            self.assertFalse(result.enough_space)
            self.assertIn("Free space or choose", format_preflight(result))
            self.assertEqual(result.conflicts, ())
            usage.assert_called_once_with(self.root.resolve())

    def test_verified_credit_and_exact_fit(self):
        with patch("adha_pro.core.transfer_checks.shutil.disk_usage") as usage:
            usage.return_value.free = 14
            result = preflight(self.root, {"a": 12, "b": 7}, verified_partial_bytes={"b": 5})
            self.assertEqual(result.required_bytes, 14)
            self.assertTrue(result.enough_space)

    def test_unknown_capacity_does_not_leak_paths(self):
        with patch("adha_pro.core.transfer_checks.shutil.disk_usage", side_effect=OSError("private path")):
            result = preflight(self.root, {"a": 0})
        self.assertIsNone(result.available_bytes)
        self.assertIsNone(result.enough_space)
        self.assertIn("could not be checked", format_preflight(result))
        self.assertNotIn("private path", format_preflight(result))

    def test_invalid_capacity_numbers(self):
        for amount in (-1, 1.5, True):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                preflight(self.root, {"a": amount})
        with self.assertRaises(ValueError):
            preflight(self.root, {"a": 1}, verified_partial_bytes={"a": 2})

    def test_duplicates_nested_and_active_overlap(self):
        result = preflight(self.root,
                           [("DCIM/Photo.jpg", 1), ("DCIM/photo.JPG", 1),
                            ("nested", 0), ("nested/child", 1), ("reserved/sub/leaf", 1),
                            ("exact", 1), ("contains", 1)],
                           active_targets=["reserved", self.root / "EXACT", "contains/folder"])
        self.assertEqual(set(result.conflicts), {DUPLICATE_TARGET, NESTED_TARGET, ACTIVE_OVERLAP})
        self.assertNotIn(str(self.root), format_preflight(result))

    def test_exact_duplicate_rows_are_rejected(self):
        result = preflight(self.root, [("same", 1), ("same", 1)])
        self.assertEqual(result.conflicts, (DUPLICATE_TARGET,))

    def test_siblings_are_not_overlaps(self):
        result = preflight(self.root, {"DCIM/one": 1, "DCIM/two": 1, "DCIMextra/one": 1},
                           active_targets=[self.root / "DCIM" / "three", "Music/one"])
        self.assertEqual(result.conflicts, ())

    def test_selected_destinations_must_stay_under_root(self):
        self.assertEqual(preflight(self.root, {"../escape": 1}).conflicts, (OUTSIDE_DESTINATION,))
        self.assertEqual(preflight(self.root, {".": 1}).conflicts, (OUTSIDE_DESTINATION,))

    def test_symlink_target_alias_is_detected_if_supported(self):
        original = self.root / "original"
        original.mkdir()
        try:
            (self.root / "alias").symlink_to(original, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable")
        result = preflight(self.root, [("alias/one", 1), ("original/one", 1)])
        self.assertEqual(result.conflicts, (DUPLICATE_TARGET,))


class TransferFailureTests(unittest.TestCase):
    def test_typed_errors_and_safe_actions(self):
        cases = [(InterruptedError("secret"), "cancelled", "Resume"),
                 (PermissionError(errno.EACCES, "secret", "/private"), "permission", "writable"),
                 (OSError(errno.ENOSPC, "secret"), "disk_full", "Free space"),
                 (OSError(errno.ENODEV, "secret"), "disconnected", "Reconnect"),
                 (FileExistsError("secret"), "conflict", "different destination"),
                 (OSError(errno.EBUSY, "secret"), "busy", "Wait"),
                 (ValueError("Partial file differs from source; secret"), "source_changed", "original"),
                 (OSError(errno.EIO, "secret"), "io_error", "retry")]
        for error, code, action in cases:
            with self.subTest(code=code):
                failure = classify_error(error)
                self.assertEqual(failure.code, code)
                self.assertIn(action, failure.next_action)
                self.assertNotIn("secret", failure.note)
                self.assertNotIn("/private", failure.note)

    def test_windows_provider_hresult(self):
        for number, code in ((-2147023729, "disconnected"), (0x80070070, "disk_full"),
                             (0x80070005, "permission"), (183, "conflict")):
            error = OSError("provider")
            error.winerror = number
            with self.subTest(number=number):
                self.assertEqual(classify_error(error).code, code)
