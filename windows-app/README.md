# Android Driver Health Auditor Pro

Windows 10 and Windows 11 service-bench toolkit for ADB, Fastboot, MediaTek, Qualcomm, Samsung, and UsbDk.

The in-browser preview is a simulated station with the same scoring rules. This folder is the desktop build. It reads the PC it runs on.

## Installer

`ADHAPro-Setup.exe` is the Windows 64-bit installer. It bundles Python 3.12.8, the app, and the local driver packages. Run it on Windows 10 or 11, then launch ADHA Pro from the Start menu. Run that shortcut as administrator before installing drivers.

Rebuild it from this folder with NSIS and pynsist:

```powershell
python -m pip install pynsist
python -m nsist installer.cfg
```

The built file is `build\nsis\ADHAPro-Setup.exe`.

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
