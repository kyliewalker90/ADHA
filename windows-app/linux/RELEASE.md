# ADHA Pro 1.8.1

Ubuntu/Debian amd64 desktop utility. Ubuntu 24.04 is the CI target; other distributions are not yet validated.

## Install
Download the Debian package and SHA256SUMS from the GitHub release, verify the package checksum, and run:
```
sudo apt install ./adha-pro_1.8.1_amd64.deb
adha-pro
```
Do not run the GUI as root. Reconnect USB after installation.

## Developer readiness
Open **Developer readiness** and choose ADB development, Fastboot visibility, or USB file access. Run a fresh scan before relying on the result. The SDK/JDK inspector reads the environment and package metadata without executing the executables it discovers. Use `adha-pro --doctor adb` for a short JSON report without device identifiers. Native Device Manager codes apply only to Windows.

## Shared storage
Unlock the phone, select File Transfer, open it in your desktop file manager, then select its internal shared storage in ADHA Files. GVFS/FUSE is required. KDE-only or headless sessions may need additional setup. Storage capacity is filesystem-reported and may be unavailable.

## Backups
Encrypted archives use AES-256-GCM records and scrypt with a random salt. Choose a unique strong password and keep it separately. There is no password recovery. Verify an archive before deleting any original data. Backups cover DCIM, Pictures, Movies, Music, Download, Documents and Recordings, not apps, SMS, contacts, private data or firmware. Existing files are skipped on restore. Cancellation can leave completed restored files; it is not a rollback. Archive size and record lengths are visible. The format has not been independently audited. Unencrypted backup is optional.

## Acceptance checklist before stable release
- CI package build, installed diagnostics, GUI pages, encryption tests, reinstall and removal.
- Physical Pixel: MTP without debugging, file upload/download, storage browsing, encrypted backup, verify, restore, wrong password, cancellation and unplug during transfer.
- Physical second Android vendor and ADB/Fastboot mode transitions.
- Upgrade from 1.8.0 preserving local backups and logs.
- Confirm non-root operation and desktop mounting on supported environments.
- Review destructive legacy service tools; do not test on a phone containing irreplaceable data.
- Independent security review before making strong security assurances.

## Troubleshooting
Run adha-pro --diagnostics and lsusb. Redact serial numbers and personal paths before sharing logs. Remove using sudo apt remove adha-pro; user data is not intentionally deleted.

## Transfer recovery and support
Downloads to local filesystems supporting hard links can be paused and resumed from Transfers. Reconnect and mount the same device first. Partial files are plaintext; do not share them. Uploads can resume only on compatible path-backed filesystems. Native MTP and other unsupported destinations use one-shot uploads. The support center exports a ZIP with best-effort redaction; review before submitting. Run `adha-pro --support /path/to/support.zip` for command-line export.

## Release gate
Do not label this build stable until physical-device acceptance and upgrade checks are recorded. CI success alone does not establish MTP compatibility. Verify the downloaded package using the accompanying SHA256SUMS from the artifact (run from its extraction directory; the listed path may need adjustment). No automatic destructive recovery or device flashing is performed.
