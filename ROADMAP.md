# ADHA Pro • From 1.6 to 2.0

Four planned releases follow 1.6.0. The first, 1.6.5, introduces Restore Preview. Each milestone adds new capabilities and improvements to existing workflows. These are proposed milestones, with no release dates committed.

## 1.6.5 • See what you can recover

**New feature — Restore Preview.** Open an encrypted backup without a phone. Search the verified contents, compare them with a destination, then recover a single missing file or all missing files matching a filter. A same-name file with different contents stays untouched.

1. Automatically reopen and verify encrypted backups after saving. Distinguish a cancelled check from a failed save.
2. Inventory the source once for encrypted backups. Use the same list for size estimates and copying.
3. Sort the backup library by modification time, show dates and sizes, and page large collections.
4. Check capacity before recovery and recheck the selected files against the archive. Report unknown capacity on portable devices.
5. Keep progress and cancellation visible when changing pages. Use counts in activity history so private filenames stay out of preview logs.

**Acceptance test.** Recover a missing ticket while preserving a changed itinerary and skipping an identical packing list. Repeat on mounted storage and Windows MTP. Test wrong passwords, corruption, low space, cancelled verification and an unplugged device.

## 1.7.0 • Recover interrupted work

**New feature — Reconnect and resume.** Offer to continue a paused job when the original device returns. Confirm device identity and file contents before resuming.

**New feature — Restore Rehearsal.** Run a verified trial restore into temporary local storage without a phone. Report matching checksums without retaining filenames or plaintext.

1. Persist the queue across app restarts, including file counts and the last successful step.
2. Extend pause and resume from downloads to uploads where a provider supports safe staging.
3. Separate connection failures, permission problems and storage limits with specific next actions.
4. Retry failed files individually and preserve completed, verified files.
5. Check required and available space before queueing a batch and flag overlapping destinations.

**Acceptance test.** Disconnect halfway through a multi-file copy, restart the app, connect a different phone, then reconnect the original. Only the original can resume. Compare all completed hashes with the originals.

## 1.8.0 · Driver health and developer readiness

ADHA's primary job is to diagnose Android drivers, USB access, and the desktop toolchain. Maintain the existing backup features as supporting tools rather than making them the release focus.

**New features:** Connection Doctor (read-only workflow checks for ADB, Fastboot, and file access) and local Driver Health Baselines (identifier-free before/after comparisons).

1. Show which ADB and Fastboot installations ADHA and the shell select and flag PATH shadows.
2. Inspect Android SDK and JDK layout and compare it with optional project requirements.
3. Map Windows Device Manager problem codes to interface-specific signed-driver guidance.
4. Separate driver signing, authorization, USB permissions, and connection problems. Never recommend disabling signing to install a driver.
5. Mark unavailable, failed, and stale scans separately. The host-health score does not establish firmware or flashing safety.

**Acceptance test:** Check a clean workstation, a shadowed SDK, and deliberately unauthorized/offline ADB fixtures. Record a baseline, change a driver or tool version, and compare. Validate Windows problem codes against Device Manager and use several Android vendors for physical USB checks.

## 1.9 · Driver repair verification (proposed)
Keep driver changes explicit and user-approved. Guide users to signed official packages, then rescan and compare observed bindings and problem codes. Improve first-run diagnostics, keyboard access, and support report review.

## 2.0 · Android developer workbench (proposed)
Bring host, toolchain, device transport, and driver evidence together. Offer workflow-specific checklists with clear evidence, local history, and privacy-safe support sharing. Keep file transfer and recovery available without making them the primary workflow.
