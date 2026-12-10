from __future__ import annotations

import os
import shutil
import sys
import zipfile
from pathlib import Path

from adha_pro.diagnostics.probes import run_cmd

PACKAGE_INFS = {
    "vcom": ("usbvcom.inf", "usb2ser_Win7.inf"),
    "mediatek": ("usbvcom.inf", "usb2ser_Win7.inf"),
    "qualcomm": ("qcusbser.inf",),
    "samsung": ("ssudbus.inf", "ssudadb.inf"),
    "usbdk": ("UsbDk_1.0.22_x64.msi",),
    "google-usb": ("android_winusb.inf",),
    "platform-tools": (),
}

LOCAL_SOURCE = {
    "vcom": "mediatek",
    "mediatek": "mediatek",
    "qualcomm": "qualcomm",
    "samsung": "samsung",
    "usbdk": "usbdk",
    "google-usb": "google",
}

PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
PLATFORM_TOOLS_LINUX_URL = "https://dl.google.com/android/repository/platform-tools-latest-linux.zip"

DRIVER_PACKAGE = {
    "adb": "google-usb",
    "fastboot": "google-usb",
    "mtk-vcom": "vcom",
    "mtk-preloader": "vcom",
    "qualcomm": "qualcomm",
    "samsung": "samsung",
    "usbdk": "usbdk",
}

FIX_PACKAGE = {
    "fix-preloader": "vcom",
    "fix-vcom": "vcom",
    "fix-qdloader": "qualcomm",
}


def _linux_access_note(package_id: str) -> str:
    if package_id == "usbdk":
        return "Linux uses libusb instead of UsbDk. The ADHA Pro package grants access with udev rules. Unplug the phone and plug it back in."
    return (
        "Linux does not use Windows INF drivers. "
        "The ADHA Pro package installs udev rules for MediaTek, Qualcomm, Samsung, and Google. "
        "Unplug the phone and plug it back in."
    )


def signature_blocked(text: str) -> bool:
    lowered = text.lower()
    return "digital signature" in lowered or "0xe000024f" in lowered


def format_install_result(ok: bool, note: str) -> tuple[bool, str]:
    if ok or not signature_blocked(note):
        return ok, note
    return False, (
        "Windows blocked this driver because the INF is not signed.\n\n"
        "The files are already in the local driver repository. "
        "pnputil will refuse them while driver signature enforcement is on.\n\n"
        "Reboot once with signature enforcement disabled, then click Install again. "
        "On the blue screen choose Troubleshoot, Advanced options, Startup Settings, Restart, "
        "then press 7.\n\n"
        + note
    )


def bundle_dir() -> Path:
    """Folder that ships with the app. PyInstaller extracts it under _MEIPASS.

    Source checkouts keep it next to ``adha_pro``. The NSIS install puts the
    package under ``pkgs`` and the driver files beside the launcher, one level up.
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS")) / "packages"
    here = Path(__file__).resolve()
    candidates = [here.parents[2] / "packages", here.parents[3] / "packages"]
    for path in candidates:
        if path.is_dir():
            return path
    return candidates[0]


class PackageInstaller:
    """Installs INFs from a local repository. Does not download OEM driver binaries."""

    def __init__(self, repository: Path, tools_dir: Path) -> None:
        self.repository = repository
        self.tools_dir = tools_dir

    def install(self, package_id: str) -> tuple[bool, str]:
        if package_id == "platform-tools" or (package_id == "google-usb" and os.name != "nt"):
            return self.install_platform_tools()
        if package_id == "usbdk":
            return self._install_usbdk()
        if package_id not in PACKAGE_INFS:
            return False, f"Unknown package {package_id}"
        notes: list[str] = []
        if package_id in LOCAL_SOURCE:
            copied, note = self.copy_local(package_id)
            notes.append(note)
            if not copied:
                return False, note
        if os.name != "nt":
            return True, "\n".join([*notes, _linux_access_note(package_id)])
        ok, note = self._pnputil(package_id)
        return format_install_result(ok, "\n".join([*notes, note]))

    def copy_local(self, package_id: str) -> tuple[bool, str]:
        source_id = LOCAL_SOURCE.get(package_id)
        if source_id is None:
            return False, "That package is not bundled."
        source = bundle_dir() / source_id
        if not source.is_dir():
            return False, f"Bundled package is missing: {source}"
        dest = self.repository / source_id
        dest.mkdir(parents=True, exist_ok=True)
        copied = 0
        for item in source.rglob("*"):
            if not item.is_file():
                continue
            target = dest / item.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            copied += 1
        if copied == 0:
            return False, f"Nothing to copy from {source}"
        return True, f"Built local {source_id} package at {dest} ({copied} files)"

    def stage_local(self, package_id: str) -> tuple[bool, str]:
        if package_id == "google-usb" and os.name != "nt":
            return self.install_platform_tools()
        if package_id not in {"mediatek", "qualcomm", "samsung", "usbdk", "google-usb"}:
            return False, "That package is not built locally."
        copied, note = self.copy_local(package_id)
        if not copied:
            return False, note
        if os.name != "nt":
            return True, f"{note}\n{_linux_access_note(package_id)}"
        if package_id == "usbdk":
            ok, install_note = self._usbdk_msi()
        else:
            ok, install_note = self._pnputil(package_id)
        return format_install_result(ok, f"{note}\n{install_note}")

    def _install_usbdk(self) -> tuple[bool, str]:
        copied, note = self.copy_local("usbdk")
        if not copied:
            return False, note
        if os.name != "nt":
            return True, f"{note}\n{_linux_access_note('usbdk')}"
        ok, install_note = self._usbdk_msi()
        return ok, f"{note}\n{install_note}"

    def _usbdk_msi(self) -> tuple[bool, str]:
        msis = sorted((self.repository / "usbdk").glob("*.msi"))
        if not msis:
            return False, "No UsbDk MSI in the package."
        code, text = run_cmd(["msiexec", "/i", str(msis[0]), "/qn", "/norestart"], timeout=180)
        return code in {0, 3010}, f"{msis[0].name}: msiexec exit {code}\n{text}"

    def _pnputil(self, package_id: str) -> tuple[bool, str]:
        names = PACKAGE_INFS[package_id]
        found = [path for name in names for path in self.repository.rglob(name)]
        if not found:
            return False, f"No matching INF in {self.repository}."
        ok, note = self._add_drivers(found)
        if ok or os.name != "nt" or not signature_blocked(note):
            return ok, note
        from adha_pro.installers.signing import sign_infs

        try:
            signed = sign_infs(found)
        except OSError as exc:
            return False, f"{note}\nCould not test-sign the INF: {exc}"
        ok, retry = self._add_drivers(found)
        if ok:
            return True, f"Test-signed the package and installed it.\n{signed}\n{retry}"
        return False, f"{note}\n{signed}\n{retry}"

    def _add_drivers(self, found: list[Path]) -> tuple[bool, str]:
        notes: list[str] = []
        ok = True
        for inf in found:
            code, text = run_cmd(["pnputil", "/add-driver", str(inf), "/install"], timeout=120)
            notes.append(f"{inf.name}: exit {code}\n{text}")
            ok = ok and code == 0
            if code == 0:
                notes.append(self._rebind(inf))
        return ok, "\n".join(note for note in notes if note)

    def _rebind(self, inf: Path) -> str:
        """Point a connected device at the package that was just added."""
        code, text = run_cmd(["pnputil", "/update-driver", str(inf), "/force"], timeout=90)
        if code == 0:
            return f"{inf.name}: Windows is using this driver on the matching device."
        if "no devices" in text.lower() or "not found" in text.lower():
            return f"{inf.name}: in the driver store. Plug the phone in, then scan again."
        return f"{inf.name}: update-driver exit {code}\n{text}"

    def install_platform_tools(self) -> tuple[bool, str]:
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        windows = os.name == "nt"
        binary = "adb.exe" if windows else "adb"
        bundled = bundle_dir() / "platform-tools"
        tool_dir = self.tools_dir / "platform-tools"
        if (bundled / binary).is_file():
            if tool_dir.exists():
                shutil.rmtree(tool_dir)
            shutil.copytree(bundled, tool_dir)
            self._mark_executable(tool_dir, windows)
            note = f"ADB and Fastboot installed from the bundled package at {tool_dir}"
            if not windows:
                note += "\n" + _linux_access_note("google-usb")
            return True, note
        url = PLATFORM_TOOLS_URL if windows else PLATFORM_TOOLS_LINUX_URL
        archive = self.tools_dir / "platform-tools.zip"
        try:
            import requests

            with requests.get(url, timeout=60, stream=True) as response:
                response.raise_for_status()
                with archive.open("wb") as handle:
                    for chunk in response.iter_content(1024 * 256):
                        if chunk:
                            handle.write(chunk)
        except requests.RequestException as exc:
            return False, f"Download failed: {exc}"
        try:
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(self.tools_dir)
        except zipfile.BadZipFile as exc:
            return False, f"Downloaded archive is not a zip: {exc}"
        tool_dir = self.tools_dir / "platform-tools"
        if not (tool_dir / binary).exists():
            return False, f"Archive did not contain {binary}."
        if not windows:
            self._mark_executable(tool_dir, windows)
        return True, f"Extracted to {tool_dir}"

    def _mark_executable(self, tool_dir: Path, windows: bool) -> None:
        if windows:
            return
        for path in tool_dir.iterdir():
            if path.is_file() and path.suffix not in {".txt", ".so"}:
                path.chmod(path.stat().st_mode | 0o755)
