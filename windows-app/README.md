# Android Driver Health Auditor Pro

Windows 10 and Windows 11 service-bench toolkit for ADB, Fastboot, MediaTek, Qualcomm, Samsung, and UsbDk.

The in-browser preview is a simulated station with the same scoring rules. This folder is the desktop build. It reads the PC it runs on.

## 1.8 candidate · Driver health and developer readiness

- **Connection Doctor:** Choose ADB development, Fastboot visibility, or USB file access. See what the last scan actually verified, what is blocking the goal, and what to do next. For scripting, use `adha-pro --doctor adb|fastboot|files` (choose one option) for JSON without device serials.
- **Driver Health Baselines:** Save a local, identifier-free baseline before changing drivers, then compare observed status and tool changes after a fresh scan. ADHA does not infer that a driver was removed when a scan was incomplete.
- **Checks:** Effective and shadowed Platform-tools, SDK/JDK layout with optional project requirements, Windows Device Manager problem codes, safer signed-driver guidance, and visible scan freshness. No score means a device is safe to flash.
- Existing file transfer, backup and restore remain available. For current stable installers use GitHub Releases.

## 1.7 · Recover interrupted work

- **Reconnect and resume batches:** Under **Files**, choose **Queue multiple files…**. Pick a destination and open **Transfers** to start, pause, or resume. ADHA checks the saved source identity and file contents before copying. After a restart, reconnect the original storage; a different device is not accepted. A filesystem that changes identity when remounted may require a new batch.
- **Restore Rehearsal:** Choose **Rehearse restore…** in **Backup & restore** or in Restore Preview. ADHA restores into a fresh local scratch folder, re-reads the files to check their hashes, and reports counts. Rehearsal writes temporary plaintext and then deletes it; ordinary deletion is not secure erasure.
- **Transfer improvements:** Persistent per-file checkpoints, staged uploads on compatible destinations, actionable failure messages, independent file retry, and space/overlap checks before queueing. Native MTP uploads remain one-shot. Partial files are plaintext.
- The Windows installer updates the existing **ADHA Pro 1.6** Start-menu shortcut so upgrades retain rollback support. The application and installed version are 1.7.0.

## 1.6.5 • Restore Preview

Open **Backup & restore** and choose **Open backup** to authenticate and search an encrypted archive without a phone. Select a local folder or phone storage to compare by file contents. Use a separate empty destination if you need an older version of a file that already exists.

- **Missing** files can be recovered individually or as a filtered group across pages. Confirm the count and destination before writing.
- **Identical** and **Different** files are preserved. A **Blocked** path may be unreadable, linked or occupied by a directory.
- Available space is an estimate. Portable devices may report no capacity. The preview is read-only. A confirmed restore rechecks the archive and skips newly arrived files.
- New encrypted backups get a second verification pass. Cancelling during verification leaves the saved archive unverified. Verify it before relying on it.

Run `python preview.py` in a development environment with dependencies installed to try the sample. It creates a synthetic backup and destination inside `Preview data` alongside the script. Use the sample password `restore-demo` only for this exercise. The demo opens Backup & restore and Activity with device scanning disabled. Selecting another folder for a confirmed restore can write files there.

See the [release roadmap](../ROADMAP.md) for the proposed 1.8.5, 1.9.0, 1.9.5, and 1.9.9 milestones, each with five major improvements and two new features, followed by the 2.0 Change Rehearsal Lab proposal.

## Windows setup (1.6.5 stable)

On Windows 10 or 11 x64, download ADHAPro-Setup-1.6.5.exe from the GitHub release and compare its SHA-256 with SHA256SUMS. The installer is unsigned. Use your normal Windows account. Setup includes a private Python 3.12 runtime and the application dependencies. It needs an internet connection for Google's Android platform tools.

Open **ADHA Pro 1.6** from Start. Setup keeps 1.4 separate. Reinstalling 1.6 builds a new private directory and checks startup before switching the shortcut. If activation fails, Setup restores the previous shortcut and uninstall entry. See %LOCALAPPDATA%\Programs\ADHA Pro\setup.log for details. Uninstall through Windows Installed apps. Existing backups, logs, system Python and drivers remain.

### Build and verify

Use a Git checkout with Python 3.12 or newer on PATH and run ./build-setup.ps1 in Windows PowerShell. The build verifies the standalone Python archive and wheel hashes, embeds the tracked application files, tests extraction and injects an activation failure to exercise rollback. The installer is written to outputs\ADHAPro-Setup.exe. Early installer.cfg and NSIS files are legacy builds.

Run test-clean-install.ps1 with the installer on two clean standard-user Windows guests. Test once without system Python and once with registered Python 3.12. Both runs check the installed version, system Python registration, private interpreter, Start shortcut and first launch.

Google USB devices can appear before File Transfer when Windows exposes a USB node. A power-only connection cannot identify the phone. For shared storage, unlock the phone, choose USB File Transfer and select its storage from Files or Backup & restore. Native MTP support is experimental. Test a small folder and restore it to an empty location before relying on backups. Private app data and system partitions are excluded. APK operations require an authorized ADB connection.

## Reboot to

Setup downloads Android platform-tools from Google. In Devices, select Reboot to on the phone card. The same menu is available on ADB and Fastboot. Confirm the serial number and destination. The app checks the transport again before sending a single reboot request.

Authorized Android devices can request System, Recovery, Bootloader and Fastbootd. Samsung devices offer Download mode instead of the Fastboot options. Recovery requires a working ADB session. Fastboot devices can request System, Recovery, Bootloader or Fastbootd depending on mode. Firmware support varies. USB-only, offline, unauthorized and sideload sessions cannot issue these commands. ADHA can observe transport loss and reacquisition for the same device until timeout or cancellation; a command being accepted is not completion evidence, and unsupported transitions remain unverified.

## Developer readiness

Developer readiness inspects Android project metadata without executing Gradle scripts, compares declared SDK, Build-tools, Gradle and Android Gradle Plugin requirements against a versioned compatibility matrix, and leaves dynamic or unsupported requirements unknown. The ADB application inventory is scoped to one selected device; changing devices clears the selection. APK backup and restore do not include application data.

Developer session profiles save project, SDK, JDK and Platform-tools directories only. Launch requires a user-entered command and an explicit review of its working directory, process-only environment changes and conflicts. This is not a security sandbox, and the host ADB server can still be shared.

Wireless endpoints use Android's displayed Wireless debugging pairing and connection endpoints. ADHA does not scan networks, enable legacy TCP debugging, or save pairing codes. Changed device identity requires explicit confirmation; disconnecting or forgetting ADHA's local record does not revoke pairing on Android. Use Developer options → Wireless debugging → Forget this computer to revoke it on the phone.

Driver, development, file-access and service-mode readiness are separate evidence-based assessments. A visible USB/MTP interface is not proof that storage can be read, and a manual hardware check is labelled as technician-reported evidence rather than a device measurement.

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

`build.ps1` does the same. Output is `dist\ADHAPro`.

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

Open Settings and choose Check for updates. ADHA checks GitHub releases and, on Windows, the Windows branch version. Use stable tags like v1.6.5 with a Windows .exe or Linux .deb asset. Checks run only on request. The user reviews downloads on GitHub.
