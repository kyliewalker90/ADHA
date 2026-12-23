# Native plugin foundation

This package defines versioned contracts for six native plugin categories:
vendor device providers, evidence formats, diagnostic rules, bench operations,
toolchain providers, and hardware checkups. It is an offline foundation; it
does not install packages, connect to a registry, or add third-party MCP
services.

Manifests are strict JSON with a schema version, plugin/API versions, a
category-specific operation allowlist, and version numbers for evidence and
diagnostic-rule formats. The local trust store pins the SHA-256 digest of the
canonical manifest, and registration independently verifies the payload hash.
An empty or mismatched allowlist entry is rejected.

Manifests and payload bytes are opaque data. The registry never imports a
plugin module, starts a process, or evaluates package content.
Runtime adapters must be explicitly constructed by ADHA and satisfy the
category's narrow Python protocol. Adding a plugin implementation therefore
requires a reviewed ADHA host integration; a package cannot add executable
behavior on its own. This is an execution boundary, not a claim that arbitrary
native code can be safely sandboxed.

The six interfaces expose only domain operations. None accepts a shell
command, executable string, arbitrary argument vector, or script. Hardware
measurements remain optional and manual observations remain explicitly
technician-recorded. The host remains responsible for authorization, evidence
provenance, and platform-specific checks before implementing operations.
