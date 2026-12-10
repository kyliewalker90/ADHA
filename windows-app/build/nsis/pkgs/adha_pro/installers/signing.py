"""Sign local INF packages with a test certificate.

Windows test mode still rejects an INF that has no catalog. pnputil accepts the
package after the INF points at a catalog signed by a certificate in the
machine TrustedPublisher store.
"""

from __future__ import annotations

import ctypes
from pathlib import Path

from adha_pro.diagnostics.probes import run_cmd


def ensure_catalog_file(inf: Path) -> str:
    """Point the INF at a same-folder catalog. Returns the catalog file name."""
    catalog = f"{inf.stem}.cat"
    text = inf.read_text(encoding="utf-8", errors="replace")
    directive = f"CatalogFile={catalog}"
    if directive.lower() in text.lower():
        return catalog
    lines = text.splitlines()
    rewritten: list[str] = []
    in_version = False
    inserted = False
    for line in lines:
        if in_version and line.strip().startswith("[") and not inserted:
            rewritten.append(directive)
            inserted = True
            in_version = False
        rewritten.append(line)
        if line.strip().lower() == "[version]":
            in_version = True
    if not inserted:
        rewritten.append(directive)
    inf.write_text("\n".join(rewritten) + "\n", encoding="ascii", errors="replace")
    return catalog


def _write_cdf(inf: Path, catalog: str) -> Path:
    cdf = inf.with_suffix(".cdf")
    inf_path = str(inf.resolve())
    body = "\r\n".join(
        [
            "[CatalogHeader]",
            f"Name={catalog}",
            f"ResultDir={inf.parent.resolve()}",
            "PublicVersion=0x0000001",
            "EncodingType=0x00010001",
            "CatalogVersion=2",
            "HashAlgorithms=SHA256",
            "CATATTR1=0x10010001:OSAttr:2:6.1,2:6.2,2:6.3,2:10.0",
            "",
            "[CatalogFiles]",
            f"<hash>{inf.name}={inf_path}",
            "",
        ]
    )
    cdf.write_text(body, encoding="utf-16")
    return cdf


def _make_catalog(cdf: Path) -> None:
    callback_type = ctypes.WINFUNCTYPE(None, ctypes.c_uint, ctypes.c_uint, ctypes.c_wchar_p)
    errors: list[str] = []

    def on_error(area: int, code: int, line: str) -> None:
        errors.append(f"{area}:{code}:{line}")

    wintrust = ctypes.WinDLL("wintrust")
    opener = wintrust.CryptCATCDFOpen
    opener.argtypes = [ctypes.c_wchar_p, callback_type]
    opener.restype = ctypes.c_void_p
    closer = wintrust.CryptCATCDFClose
    closer.argtypes = [ctypes.c_void_p]
    closer.restype = ctypes.c_bool
    handle = opener(str(cdf.resolve()), callback_type(on_error))
    if not handle:
        detail = "; ".join(errors) or f"win32 error {ctypes.get_last_error()}"
        raise OSError(f"Could not build the driver catalog. {detail}")
    closer(handle)


def _sign_catalog(catalog: Path) -> str:
    script = catalog.with_suffix(".sign.ps1")
    script.write_text(
        "\n".join(
            [
                '$ErrorActionPreference = "Stop"',
                '$subject = "CN=ADHA Local Driver"',
                '$mine = "Cert:\\LocalMachine\\My"',
                '$cert = Get-ChildItem $mine -ErrorAction SilentlyContinue | Where-Object { $_.Subject -eq $subject } | Select-Object -First 1',
                "if (-not $cert) {",
                "  $cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject $subject -CertStoreLocation $mine -HashAlgorithm SHA256 -KeyUsage DigitalSignature -NotAfter (Get-Date).AddYears(5)",
                "}",
                '$cer = Join-Path $env:TEMP "adha-local-driver.cer"',
                "Export-Certificate -Cert $cert -FilePath $cer -Force | Out-Null",
                'foreach ($store in @("Cert:\\LocalMachine\\Root", "Cert:\\LocalMachine\\TrustedPublisher")) {',
                "  Import-Certificate -FilePath $cer -CertStoreLocation $store | Out-Null",
                "}",
                "$sig = Set-AuthenticodeSignature -FilePath $args[0] -Certificate $cert -HashAlgorithm SHA256",
                'if ($sig.Status -ne "Valid") { throw "Signature status $($sig.Status): $($sig.StatusMessage)" }',
                'Write-Output "Signed $($args[0])"',
                "",
            ]
        ),
        encoding="utf-8-sig",
    )
    code, text = run_cmd(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), str(catalog)],
        timeout=60,
    )
    if code != 0:
        raise OSError(text or f"powershell exit {code}")
    return text


def sign_infs(infs: list[Path]) -> str:
    """Create and test-sign a catalog for each INF. Requires an elevated Windows session."""
    notes: list[str] = []
    for inf in infs:
        catalog_name = ensure_catalog_file(inf)
        cdf = _write_cdf(inf, catalog_name)
        _make_catalog(cdf)
        catalog = inf.with_name(catalog_name)
        if not catalog.is_file():
            raise OSError(f"Catalog was not written: {catalog}")
        notes.append(_sign_catalog(catalog))
    return "\n".join(notes)
