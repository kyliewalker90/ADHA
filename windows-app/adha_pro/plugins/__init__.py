"""Offline, allowlisted plugin contracts for native ADHA integrations."""

from adha_pro.plugins.contracts import (
    BenchOperationPlugin,
    DiagnosticRulePlugin,
    EvidenceFormatPlugin,
    HardwareCheckupPlugin,
    PluginCategory,
    PluginError,
    PluginManifest,
    ToolchainProvider,
    VendorDeviceProvider,
)
from adha_pro.plugins.registry import PluginRegistry, RegisteredPlugin

__all__ = [
    "BenchOperationPlugin",
    "DiagnosticRulePlugin",
    "EvidenceFormatPlugin",
    "HardwareCheckupPlugin",
    "PluginCategory",
    "PluginError",
    "PluginManifest",
    "PluginRegistry",
    "RegisteredPlugin",
    "ToolchainProvider",
    "VendorDeviceProvider",
]
