from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from adha_pro.plugins.contracts import (
    BenchObservation,
    DeviceObservation,
    HardwareObservation,
    PluginCategory,
    PluginError,
    PluginManifest,
    ToolchainRecord,
)
from adha_pro.plugins.registry import PluginRegistry, read_manifest


class DeviceAdapter:
    def enumerate_devices(self):
        return ()

    def inspect_device(self, device_id):
        return DeviceObservation(device_id, "adb", "test device")


class EvidenceAdapter:
    def parse(self, content, format_version):
        return {"text": content.decode("utf-8")}

    def serialize(self, fields, format_version):
        return fields["text"].encode("utf-8")


class RuleAdapter:
    def evaluate(self, evidence, format_version):
        return ()


class BenchAdapter:
    def inspect_connection(self, device_id):
        return BenchObservation("connection", "observed", "read-only")

    def record_marker(self, case_id, marker):
        return None


class ToolchainAdapter:
    def inspect(self):
        return ()

    def resolve(self, name):
        return ToolchainRecord(name, "/tools/" + name, None)


class HardwareAdapter:
    def record_observation(self, check_id, outcome, notes):
        return HardwareObservation(check_id, outcome, "technician")

    def read_measurement(self, device_id, measurement):
        return None


class PluginTests(unittest.TestCase):
    def manifest(self, plugin_id, category, operations, payload=b"", formats=()):
        return PluginManifest(
            plugin_id=plugin_id,
            category=category,
            version="1.0.0",
            api_version=1,
            operations=tuple(operations),
            format_versions=tuple(formats),
            payload_sha256=hashlib.sha256(payload).hexdigest(),
        )

    def test_all_six_categories_register_only_through_host_adapters(self):
        definitions = (
            ("vendor.demo", PluginCategory.VENDOR_DEVICE_PROVIDER, ("enumerate",), (), DeviceAdapter()),
            ("evidence.demo", PluginCategory.EVIDENCE_FORMAT, ("parse", "serialize"), (1,), EvidenceAdapter()),
            ("rules.demo", PluginCategory.DIAGNOSTIC_RULE, ("evaluate",), (1, 2), RuleAdapter()),
            ("bench.demo", PluginCategory.BENCH_OPERATION, ("inspect_connection",), (), BenchAdapter()),
            ("tools.demo", PluginCategory.TOOLCHAIN_PROVIDER, ("inspect", "resolve"), (), ToolchainAdapter()),
            ("checkup.demo", PluginCategory.HARDWARE_CHECKUP, ("record_observation",), (), HardwareAdapter()),
        )
        manifests = [
            self.manifest(plugin_id, category, operations, formats=formats)
            for plugin_id, category, operations, formats, _adapter in definitions
        ]
        registry = PluginRegistry(
            {manifest.plugin_id: manifest.digest for manifest in manifests},
            {
                plugin_id: adapter
                for plugin_id, _category, _operations, _formats, adapter in definitions
            },
        )
        registered = [
            registry.register(manifest, b"")
            for manifest in manifests
        ]
        self.assertEqual(len(registered), 6)
        self.assertEqual(len(registry.list_registered()), 6)
        self.assertEqual(
            registry.get("vendor.demo").adapter.inspect_device("opaque-id").mode,
            "adb",
        )
        self.assertEqual(
            PluginManifest.from_json(json.dumps(manifests[1].to_dict())),
            manifests[1],
        )

    def test_rejects_untrusted_manifest_and_payload_tampering(self):
        payload = b"declarative evidence"
        manifest = self.manifest(
            "evidence.demo",
            PluginCategory.EVIDENCE_FORMAT,
            ("parse",),
            payload,
            (1,),
        )
        registry = PluginRegistry({}, {"evidence.demo": EvidenceAdapter()})
        with self.assertRaisesRegex(PluginError, "trusted allowlist"):
            registry.register(manifest, payload)

        registry = PluginRegistry(
            {"evidence.demo": manifest.digest},
            {"evidence.demo": EvidenceAdapter()},
        )
        with self.assertRaisesRegex(PluginError, "integrity"):
            registry.register(manifest, b"modified")

    def test_payload_is_never_evaluated_as_code(self):
        payload = b"raise RuntimeError('plugin payload must stay data')"
        manifest = self.manifest(
            "evidence.demo",
            PluginCategory.EVIDENCE_FORMAT,
            ("parse",),
            payload,
            (1,),
        )
        registry = PluginRegistry(
            {"evidence.demo": manifest.digest},
            {"evidence.demo": EvidenceAdapter()},
        )
        registered = registry.register(manifest, payload)
        self.assertIs(registered.adapter, registry.get("evidence.demo").adapter)

    def test_rejects_unknown_operations_and_unversioned_data_formats(self):
        with self.assertRaisesRegex(PluginError, "outside its category"):
            self.manifest(
                "bench.bad",
                PluginCategory.BENCH_OPERATION,
                ("run_shell_command",),
            )
        with self.assertRaisesRegex(PluginError, "require positive format"):
            self.manifest(
                "rules.bad",
                PluginCategory.DIAGNOSTIC_RULE,
                ("evaluate",),
            )

    def test_manifest_parser_rejects_unknown_duplicate_and_wrong_version_fields(self):
        valid = self.manifest(
            "evidence.demo",
            PluginCategory.EVIDENCE_FORMAT,
            ("parse",),
            formats=(1,),
        ).to_dict()
        valid["unexpected"] = True
        with self.assertRaisesRegex(PluginError, "missing or unsupported"):
            PluginManifest.from_json(json.dumps(valid))

        duplicate = (
            '{"schema_version":1,"schema_version":1,"plugin_id":"evidence.demo",'
            '"category":"evidence_format","version":"1.0.0","api_version":1,'
            '"operations":["parse"],"format_versions":[1],"payload_sha256":"'
            + hashlib.sha256(b"").hexdigest()
            + '"}'
        )
        with self.assertRaisesRegex(PluginError, "unambiguous"):
            PluginManifest.from_json(duplicate)

    def test_rejects_incompatible_host_adapter_and_manifest_file_symlink(self):
        manifest = self.manifest(
            "vendor.demo",
            PluginCategory.VENDOR_DEVICE_PROVIDER,
            ("enumerate",),
        )
        registry = PluginRegistry(
            {"vendor.demo": manifest.digest},
            {"vendor.demo": EvidenceAdapter()},
        )
        with self.assertRaisesRegex(PluginError, "compatible ADHA host adapter"):
            registry.register(manifest, b"")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outside = root / "outside.json"
            outside.write_text(json.dumps(manifest.to_dict()), encoding="utf-8")
            link = root / "manifest.json"
            try:
                link.symlink_to(outside)
            except OSError:
                self.skipTest("Symlink creation unavailable")
            with self.assertRaisesRegex(PluginError, "non-symlink"):
                read_manifest(link)


if __name__ == "__main__":
    unittest.main()
