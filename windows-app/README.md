# Android Driver Health Auditor Pro

Windows 10 and Windows 11 service-bench toolkit for ADB, Fastboot, MediaTek, Qualcomm, Samsung, and UsbDk.

The in-browser preview is a simulated station with the same scoring rules. This folder is the desktop build. It reads the PC it runs on.

## Windows online setup (1.4.4 preview)

Build with Windows PowerShell using `./build-setup.ps1` on x64 Windows 10 or 11. The build creates `outputs/ADHAPro-Setup.exe` and runs an archive extraction test. This unsigned per-user setup downloads revision `33277cbfd6f75352e7f71d0a6ef0338c227ab0c8` from GitHub, uses Python 3.12 (installs the signed x64 runtime when missing), installs dependencies from PyPI into a virtual environment and runs setup_check.py. Update the revision constant in Setup.cs when publishing newer application code. The older installer.cfg targets 1.0 only.

Launch ADHA Pro 1.4 from Start. Logs for installation are in `%LOCALAPPDATA%\Programs\ADHA Pro\setup.log`. Uninstall via Windows Installed apps. Backups, logs, drivers and Python remain.

Google USB devices can appear before File Transfer when Windows exposes a USB node. A power-only connection cannot identify the phone. For shared storage, unlock the phone, choose USB File Transfer and select its storage from Files or Backup & restore. Native MTP support is experimental. Test a small folder and restore it to an empty location before relying on backups. Private app data and system partitions are excluded. APK operations require an authorized ADB connection.

## Reboot to

Setup downloads Android platform-tools from Google. In Devices, select Reboot to on the phone card. The same menu is available on ADB and Fastboot. Confirm the serial number and destination. The app checks the transport again before sending a single reboot request.

Authorized Android devices can request System, Recovery, Bootloader and Fastbootd. Samsung devices offer Download mode instead of the Fastboot options. Recovery requires a working ADB session. Fastboot devices can request System, Recovery, Bootloader or Fastbootd depending on mode. Firmware support varies. USB-only, offline, unauthorized and sideload sessions cannot issue these commands. A successful request does not verify the subsequent boot.

## Run from source

```powershell
cd windows-app
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m adha_pro
```

Python 3.12 or newer. Launch the window as administrator before installing drivers or starting UsbDk.

## What it does

- Scans with `pnputil /enum-drivers`, `driverquery /v`, and WMI (`Win32_PnPEntity`)
- Lists ADB, Fastboot, MediaTek preloader (VID `0E8D`), and Qualcomm QDLoader 9008
- Scores the station from 0 to 100
- Explains likely causes when MTKClient cannot see a device
- Installs Android platform-tools from Google’s official zip and adds that folder to the user PATH
- Ships local MediaTek, Qualcomm, and Samsung packages in `packages/`, plus UsbDk 1.0.22 (Apache-2.0). On startup they are copied to `%LOCALAPPDATA%\ADHA\driver-repository`
- MediaTek and Qualcomm bind to inbox `usbser.sys`. Samsung `VID_04E8` binds to inbox WinUSB. **Build local** or **Install** runs `pnputil` for those INFs
- UsbDk installs with `msiexec /i UsbDk_1.0.22_x64.msi /qn /norestart`
- These INFs are not a Microsoft-signed catalog. Odin may still want Samsung's signed bus driver if the WinUSB binding is not enough
- Runs MTKClient, ADB, and Fastboot when those tools are on PATH
- Asks twice before an unlock. Flash asks for a file and a confirmation
- Writes activity, error, and install rows to `%LOCALAPPDATA%\ADHA\adha.sqlite`
- Exports JSON, HTML, and a text PDF

MediaTek, Qualcomm, and Samsung use Windows inbox drivers. UsbDk is the upstream daynix MSI. `pnputil` refuses an unsigned INF while driver signature enforcement is on.

## Package

```powershell
pip install pyinstaller
pyinstaller --noconfirm adha.spec
```

`build.ps1` does the same. Output is `dist\ADHAPro\`.

## Tests

```powershell
python -m unittest discover -s tests
```

## Layout

```text
adha_pro/
  ui/            CustomTkinter shell
  core/          models, score, troubleshooting
  drivers/       driver-store notes
  diagnostics/   pnputil, WMI, adb, fastboot, PATH, services
  installers/    repository installs and PATH edits
  reports/       JSON, HTML, PDF
  database/      SQLite log
packages/        local MediaTek and Qualcomm INF packages
schema.sql
adha.spec
```

## Updates

Open Settings and choose Check for updates. ADHA checks GitHub releases and, on Windows, the Windows branch version. Use stable tags like v1.4.5 with a Windows .exe or Linux .deb asset. Checks run only on request. The user reviews downloads on GitHub.
