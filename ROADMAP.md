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

## 1.8.0 • Make backups easier to keep

**New feature — Incremental snapshots.** Save changed files and reuse verified, encrypted content from the same backup set. Let a user export any snapshot as a standalone archive.

1. Add a local backup schedule with a reminder when the phone is absent.
2. Show changes by folder before each backup and distinguish renamed files from duplicates.
3. Explain how much space a retention change would reclaim before applying it.
4. Check snapshot dependencies and prevent deletion of content required by retained versions.
5. Let users rehearse a retained snapshot and its standalone export with the 1.7 verification flow.

**Acceptance test.** Add, edit, rename and delete files over three snapshots. Recover every retained version after pruning. Restore an exported archive on another machine without the original catalog. Keep 1.6 archives readable.

## 1.9.0 • Prepare the new workspace

**New feature — Device handoff.** Create a guided migration plan from a verified backup to another phone, with a comparison before copying and a verified receipt afterwards.

1. Separate device detection, file access and recovery readiness on the dashboard.
2. Remember per-device folder choices locally, with a way to forget them.
3. Keep active work visible in the same position across all pages.
4. Offer keyboard navigation, visible focus and readable high-contrast states at different display scales.
5. Preview the new navigation alongside the current layout. Preserve familiar routes, settings and jobs when switching.

**Acceptance test.** Move a shared-file collection between two vendors without replacing destination files. Complete the workflow with keyboard controls, switch layouts during a copy, and verify that the queue survives.

## 2.0 • Rescue Timeline

**The moment to build toward.** Someone comes home from a trip and discovers a folder of missing photos. They remember the weekend, not the backup name. They choose the weekend in ADHA, see which files disappeared or changed, inspect earlier versions and restore just those photos to a safe folder. If their phone is gone, they can still search the backups on their computer.

The timeline combines authenticated snapshots with an optional live comparison. Show the last *observed* version and the first snapshot where a file was missing. Never infer an exact deletion time from gaps. Match identical content across renames, preserve conflicting versions and show where each recovery came from. Use explicit unlock, local processing, opt-in encrypted indexing and a visible lock action. Do not store passwords or silently send filenames to a service.

### UI direction

- **Home** answers “What can I recover today?” with a device picker, last verified backup and the next useful action.
- **Files** combines browsing, search, transfer planning and destination comparison.
- **Timeline** places a date rail beside a searchable file list and version inspector. The selected recovery set and space estimate remain visible.
- **Activity** keeps interrupted work, verification receipts and diagnostic events together.
- **Tools** keeps driver utilities and advanced maintenance separate from everyday file recovery.

Use the same state labels and controls on every screen. Pair color with text, keep long operations outside the current page, and separate storage operations from presentation. The first reusable building blocks are the authenticated preview model, recovery filters, comparison rows and persistent job controls in 1.6.5.

**2.0 demonstration.** With the phone disconnected and three backups unlocked, recover one deleted photo and one earlier document version to an empty folder. Show the matching checksums and confirm every unrelated file is unchanged. Explain clearly when no backup contains the requested file.

## Release checks

For each milestone, test Windows 10/11 x64 and Debian/Ubuntu amd64 builds, upgrades from the previous release, first launch, cancellation, recovery and compatibility with older archives. Validate storage changes on real Android devices using disposable data. Publish only after release review. A successful desktop demo alone cannot establish phone compatibility.
