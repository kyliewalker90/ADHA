# ADHA: 1.8.1 to 2.0

**Status: roadmap approved on 2026-12-18; 2.0 approved as a research direction only.** Current release: **1.8.1**. This document defines scope, not completed functionality or promised release dates.

**Execution authorization:** Implement 1.8.5 and run its automated tests while physical validation remains outstanding. Physical validation is mandatory before 1.9.0: only after all 1.8.5 acceptance criteria and release gates pass, reassess 1.9.0 against those results before implementing and validating it. A blocked required check remains blocked, not passed; do not waive it or advance past its release gate. Stop after 1.9.0. Do not start later milestones, open a pull request, or publish anything.

ADHA is a driver-health and Android developer-readiness enabler, an all-in-one device manager, and a repair-shop tool. Driver and connection reliability remain its foundation; file recovery supports that mission rather than replacing it.

## Release contract

The sequence is **1.8.1 -> 1.8.5 -> 1.9.0 -> 1.9.5 -> 1.9.9 -> 2.0**.

- Each of the four releases before 2.0 delivers **five major improvements to existing features and two completely new features**: **20 improvements and eight new features total**.
- An improvement must materially extend an existing workflow. Routine bug fixes, dependency updates, visual polish, documentation, and release engineering do not fill one of the five slots.
- A new feature must introduce a user capability absent from every earlier release. Renaming, exposing an existing function in another screen, or improving a previous release's new feature does not earn another new-feature slot.
- Every numbered item below has an acceptance outcome. A preview, button, or simulated success is not a shipped desktop feature.
- If an item proves infeasible, agree on a replacement in the same category before releasing; do not silently reduce the count.
- These are sequential releases, not one large implementation or one installer labelled with several versions.

| Version | Theme | Improvements | New features |
| --- | --- | --- | --- |
| 1.8.5 | Trust the diagnosis | 5 | Connection Flight Recorder; Repair Casebook |
| 1.9.0 | Ready to develop | 5 | Isolated Developer Sessions; Wireless Pairing Manager |
| 1.9.5 | Service with evidence | 5 | Guided Hardware Checkup; APK Compatibility Inspector |
| 1.9.9 | Prove repeatability | 5 | Offline Diagnostic Replay; Multi-device Bench |
| 2.0 | Remote bench evidence exchange | Separately scoped below | Breakthrough: Repair Bench Handoff |

## Existing capabilities: do not count these as new

Repository review establishes the following starting point:

- **1.6.5:** Restore Preview, authenticated encrypted-backup inspection, missing-file recovery, and post-save backup verification.
- **1.7.0:** Persistent transfer batches, reconnect/resume, individual retry, staged uploads where supported, space/overlap checks, and offline Restore Rehearsal.
- **1.8.0:** Connection Doctor for ADB/Fastboot/files, identifier-free Driver Health Baselines, SDK/JDK inspection, tool-path shadow detection, Windows problem-code guidance, and scan freshness.
- **1.8.1:** Windows driver-health recognition for renamed Samsung phones.
- Other existing surfaces include driver installation and PATH repair, device discovery, reboot routing, ADB app listing/install/APK backup and restore, Fastboot and MTK tools, reports, support exports, activity history, update checks, and Windows/Debian packaging.

Evidence comes from the release commits and `windows-app/adha_pro`: `diagnostics/`, `core/`, `ui/app.py`, and `ui/readiness.py`. The React auditor under `src/` is a simulated bench, not proof of desktop hardware support. Recheck feature novelty against the shipped branch before each release.

## 1.8.5 - Trust the diagnosis

**Goal:** Know which interface is failing, whether a repair actually helped, and what happened during an intermittent connection.

### Five major improvements

1. **I185-1 - Device-specific driver health.** Extend the current aggregate driver/problem-code checks into a selected-device interface map: USB parent, ADB, MTP, Fastboot or service interface, observed binding, provider, signing evidence, and problem code. Preserve unknown and ambiguous identities.

- **Accept:** Two connected phones, including a renamed Samsung device, retain separate findings; a healthy MTP interface cannot conceal a broken ADB interface. An incomplete OS scan never becomes a clean bill of health.

2. **I185-2 - Verified repair outcomes.** Extend Repair with an explicit before/action/after flow, package and target review, and post-repair binding/problem-code checks. Distinguish installer success, reboot required, no observed change, regression, and verified improvement.

- **Accept:** A successful installer that leaves the wrong binding is not marked fixed. A failed rescan leaves the result unverified. Keep signing enforcement enabled.

3. **I185-3 - Baseline history and meaningful comparison.** Expand the single saved baseline into named local snapshots, pairwise comparison, regression filtering, and scan-coverage explanations while preserving identifier-free storage.

- **Accept:** Compare three snapshots; missing evidence is shown as unknown, not driver removal. Corrupt snapshots cannot replace valid history.

4. **I185-4 - Consistent tool selection.** Make ADB/Fastboot actions use the same explicitly resolved executable reported by toolchain inspection, rather than independently resolving bare commands through PATH. Show version/path and revalidate before execution.

- **Accept:** With two different Platform-tools installations, inspection, reboot, APK operations, and command output identify and use the same selected copy. Removal of that copy produces an error, not silent fallback.

5. **I185-5 - Reviewable support exports.** Extend reports/support ZIPs with a pre-export contents review, structured allowlisted diagnostic fields, selectable log inclusion, and visible redaction warnings.

- **Accept:** Planted serials, usernames, private paths, and token fixtures are excluded or redacted in every supported export format. Raw logs remain optional and explicitly require review; no claim of perfect automated redaction.

### Two new features

1. **N185-1 - Connection Flight Recorder.** An opt-in, time-bounded session records USB arrival/removal, transport-state transitions, authorization changes, and diagnostic timing in one timeline. Add technician markers such as "changed cable" or "switched port."

- **New because:** Existing scans and activity logs are point-in-time results and app actions, not a continuous connection-transition record.
- **Accept:** Record an unplug/replug and unauthorized-to-authorized transition, preserve ordering, bound disk usage, and stop collection on request. Mark sampling gaps and uncertain cross-mode identity instead of inventing continuity.

2. **N185-2 - Repair Casebook.** Local repair jobs with an opaque case ID, reported symptom, work authorization, technician notes, linked diagnostic evidence, actions, and a closeout checklist. Customer contact information is not required.

- **New because:** ADHA has no repair-job lifecycle or case-scoped evidence collection.
- **Accept:** Resume a case after restart; attach a scan and recorder session; close and export it without including another case's records. Provide explicit retention/deletion controls and disclose local storage protection limits.

**Release gate:** Demonstrate intake -> baseline -> intermittent connection capture -> approved repair -> fresh comparison -> reviewed case export on physical Windows hardware. Include a second vendor, two simultaneous phones, and an unavailable-evidence case.

## 1.9.0 - Ready to develop

**Goal:** Move from "ADB is installed" to a reproducible, device-specific Windows and Linux development setup.
**Scope:** Native desktop behavior only. No Web UI development or Web UI release gate.

### Five major improvements

1. **I190-1 - Project-aware toolchain readiness.** Extend SDK/JDK inspection to read supported project metadata for compile SDK, Build-tools, Gradle wrapper, and Android Gradle Plugin requirements on Windows and Linux. Show a versioned compatibility matrix and actionable gaps.

- **Accept:** Diagnose compatible and incompatible fixture projects without executing Gradle scripts or build configuration. Dynamic or unsupported configuration remains unknown and permits explicit user-supplied requirements.

2. **I190-2 - Usable application management.** Replace raw app-list output with a searchable, selected-device inventory showing package, version, user/system classification where available, and APK/split inventory and backup actions with per-item results.

- **Accept:** Select an installed app without typing its package name, back up a split set, and restore through the existing verified path. Device changes invalidate the selection; APK backup is never described as app-data backup.

3. **I190-3 - Observed reboot completion.** Extend Reboot to with expected destination, elapsed time, transport reacquisition, timeout/cancel controls, and observed completion distinct from command acceptance.

- **Accept:** Exercise Android-to-bootloader and Android-to-recovery on supported Windows and Linux devices. A different returning phone or ambiguous identity cannot complete the original request. Unsupported transitions remain explicit.

4. **I190-4 - Controlled ADB recovery.** Improve Start/Kill/Reconnect with server ownership/version evidence, active-operation checks, disruption warnings, narrowly targeted reconnect where supported, and Windows/Linux process-state reporting.

- **Accept:** Recover an offline target without silently interrupting another device's transfer. A host-wide server restart requires explicit acknowledgement and waits for conflicting ADHA work to stop safely.

5. **I190-5 - Workflow-specific readiness workspace.** Extend the dashboard and existing health score into separate driver, development, file-access, and service-mode assessments with prerequisites, evidence age, coverage, and a stable navigation shell that previews the later evidence-bench workflow.

- **Accept:** A workstation can be ready for files while blocked for development. Unchecked prerequisites cannot count as passed, no score claims firmware compatibility or flashing safety, and the UI labels replay/remote-bench concepts as planned 2.0 capabilities rather than shipped behavior.
- **UI:** Add a persistent "Evidence readiness" summary and a 2.0 foundation marker for later replayable case work; do not add a fake remote or rehearsal execution control.

### Two new features

1. **N190-1 - Isolated Developer Sessions.** Launch an approved developer command in a project-specific environment with chosen SDK, JDK, and Platform-tools, without modifying persistent user/system PATH. Save and reopen the environment definition.

- **New because:** Inspecting tools and editing global PATH do not provide a reproducible, process-scoped development environment.
- **Accept:** Run two sessions requiring different JDKs on one supported host; each resolves its declared tools, and closing them leaves persistent environment settings unchanged. Show command, working directory, environment differences, and unresolved tool conflicts before launch.
- **Boundary:** "Isolated" means environment selection, not a security sandbox. Never auto-run commands from imported profiles or untrusted project files; warn that ADB server state may still be shared.

2. **N190-2 - Wireless Pairing Manager.** Guide Android 11+ wireless-debugging pairing, explicit endpoint connection, trusted-device review, disconnect, and on-device revocation instructions.

- **New because:** Existing transport discovery and ADB server controls do not implement a pairing lifecycle.
- **Accept:** Pair using the device's displayed code, reconnect, handle an expired code and changed address, and disconnect. Never log pairing codes, scan arbitrary networks, silently enable legacy unauthenticated TCP debugging, or silently accept an endpoint after the original identity changes.
- **UI:** Add a "Wireless endpoint" panel that exposes paired/trusted state and later-case evidence only as local state; do not imply remote bench control.

**Release gate:** On physical Windows hardware and applicable Linux USB-access setups, validate two incompatible project toolchains, a wireless-debugging device, interrupted pairing, multi-device recovery, and reboot transitions. Preserve existing USB and file-transfer behavior.

## 1.9.5 - Service with evidence

**Goal:** Make ADHA useful throughout a repair visit on Windows and Linux, from inspection to a defensible handoff.
**Scope:** Native desktop behavior only. No Web UI development or Web UI release gate.

### Five major improvements

1. **I195-1 - Multi-device file workspace.** Extend Files with clearly labelled source/destination panes, independent navigation, queued copy review, persistent storage identity, and visible source/destination provenance.

- **Accept:** Browse two phones and a local destination, review a batch, and unplug/reconnect one phone without redirecting work to the other. Existing destination files remain protected.

2. **I195-2 - Transfer verification receipts.** Extend the persistent transfer queue with user-requested destination readback verification and a durable per-file receipt separating copied, verified, changed, unreadable, and unverified outcomes.

- **Accept:** Detect a deliberately altered destination after copy; resume verification after restart without recopying valid files. Report the cost and limits of MTP readback rather than equating a successful write with verification.

3. **I195-3 - Backup coverage and freshness.** Extend the backup library with category coverage, capture and verification times, source-change warnings, and an explicit map of included/excluded data.

- **Accept:** A backup with files skipped or changed during capture cannot appear complete. Old verification is not proof of present integrity. Private app data and unsupported partitions remain visibly excluded.

4. **I195-4 - Controlled MTK service workflows.** Extend existing MTK operations with reviewed tool provenance, read-only identification before writes, explicit supported/unknown capability states, exact operation/output review, and backup verification where the device permits readback.

- **Accept:** Failed identification, unsupported tool output, inadequate disk space, or uncertain targeting blocks a write. Never bypass device authentication or present a partial partition dump as a full recoverable backup.

5. **I195-5 - Evidence-linked repair handoff workspace.** Extend existing reports and the 1.8.5 Casebook with before/after comparisons, technician observations versus measured results, unresolved limitations, a customer-readable summary, and a preparation view for later 2.0 remote bench exchange.

- **Accept:** Generate a handoff containing only the selected case, with failed/skipped tests visible and links to the underlying local evidence. No unperformed test receives a passing result.
- **UI:** Present a split case timeline and evidence summary with explicit sections for facts, observations, unresolved items, and customer handoff. Use the same evidence model as later replay/remote-bench work; do not simulate remote transfer.

### Two new features

1. **N195-1 - Guided Hardware Checkup.** A repeatable technician-led Windows/Linux case workflow for display, touch, buttons, audio, cameras, charging, and exposed battery/thermal readings. Separate manual observations from supported ADB measurements.

- **New because:** Driver and USB diagnostics do not evaluate the phone's user-facing hardware.
- **Accept:** Complete pre/post-service checkups with pass/fail/skipped/not-supported outcomes and case linkage. OEM-restricted metrics stay unavailable; manual results are labelled technician-reported. No battery-health percentage is inferred without validated evidence.

2. **N195-2 - APK Compatibility Inspector.** Inspect a selected APK or split set before installation: package/version, minimum SDK, native ABIs, required splits, and signer evidence using validated Android tooling. Compare supported fields with the selected device and installed app.

- **New because:** Existing install and APK backup integrity checks do not analyze installation compatibility.
- **Accept:** Explain too-new SDK requirements, incompatible ABI, missing splits, and signer mismatch on fixtures without installing them. Unsupported package formats and unavailable signer evidence remain unknown. Compatibility is not a malware verdict.

**Release gate:** Finish one repair case on supported physical hardware from intake through hardware checkup, backup, verified transfer, APK compatibility review, and handoff. Validate partial failure and cancellation as well as success.

## 1.9.9 - Prove repeatability

**Goal:** Make diagnostics reproducible across Windows and Linux devices and workstations before introducing the 2.0 remote bench feature.
**Scope:** Native desktop behavior only. No Web UI development or Web UI release gate.

### Five major improvements

1. **I199-1 - Evidence-ranked Connection Doctor.** Extend current next-step guidance with competing explanations, evidence for/against each, a recommended next read-only check, and a saved evidence rank in the case timeline.

- **Accept:** Distinguish tool failure, pending authorization, wrong mode, and driver problems in labelled fixtures. Avoid fabricated confidence percentages or blaming a cable from a single disconnect.

2. **I199-2 - Baseline regression watch.** Extend baseline history with opt-in, bounded monitoring against a chosen known-good baseline, change grouping, acknowledgement, actionable regression notices, and replay metadata suitable for later bench exchange.

- **Accept:** Detect a changed tool version or driver problem, avoid repeated identical alerts, and pause notices when scans fail. Monitoring is visible and stoppable; it never automatically repairs the host.

3. **I199-3 - Structured Fastboot inspection.** Extend raw device-info output with supported product, slot, lock-state, userspace/bootloader mode, and partition metadata; strengthen existing operation preconditions using fresh evidence.

- **Accept:** Parse supported responses, preserve unsupported/OEM-specific values as unknown, and invalidate state after reconnect. Product/slot mismatches and unavailable required evidence block guarded writes; no universal "safe to flash" label.

4. **I199-4 - Recovery work packages.** Extend Restore Preview/Rehearsal with saved recovery selections and a combined receipt of archive identity, verification, rehearsal, destination comparison, and subsequent recovery results.

- **Accept:** Reopening a saved selection revalidates the archive and destination. Changed destination files are preserved, and a previous rehearsal cannot substitute for checks at write time.

5. **I199-5 - Scriptable diagnostic contract.** Extend the existing Windows/Linux `--doctor` CLI with versioned JSON schemas and stable exit statuses for toolchain, driver health, baseline comparisons, and reviewed report generation.

- **Accept:** Automated consumers distinguish blocked, unknown, collection failure, and ready states without scraping prose. Desktop UI and CLI agree on shared fixtures; no unexpected interactive prompts or device writes in diagnostic commands.
- **UI:** Add a "Replay and bench preparation" view that opens replayed evidence and a multi-device bench queue in the same desktop shell. It remains read-only until 2.0 and must label remote or external execution as unavailable.

### Two new features

1. **N199-1 - Offline Diagnostic Replay.** Export a reviewed, versioned evidence bundle and reopen its recorded sequence without the original phone. Run supported diagnostic rules against captured facts, preserving rule version, timestamps, and collection gaps.

- **New because:** Existing support ZIPs are documents/logs, and simulated bench profiles are synthetic; neither replays a captured real diagnostic session.
- **Accept:** Replay a redacted fixture on another workstation with matching results under the recorded rule version. Explain differences under newer rules. Reject malformed/oversized bundles and never execute bundled commands or probe the replay machine.

2. **N199-2 - Multi-device Bench.** Run an explicitly selected, read-only diagnostic checklist across several connected devices, with per-device queues, bounded concurrency, case assignment, and separate outcomes.

- **New because:** Listing multiple devices and queueing files do not coordinate a diagnostic workload across devices.
- **Accept:** Run against three devices; disconnect one and fail one check without contaminating the third device's results. Every command uses a verified target. No batch unlock, flashing, wiping, or device-wide reboot automation.

**Release gate:** Reproduce a captured issue offline on a different supported workstation; run a multi-device bench workload on physical devices; compare Windows/Linux desktop UI and CLI outcomes; migrate existing local data through the full release chain.

## 2.0 - Remote Repair Bench Handoff

**Product promise:** "Move the right evidence to the right technician, run only approved read-only checks or narrowly allowed operations, and return a verifiable result."
**Scope:** Windows and Linux native desktop only. No Web UI development or Web UI release scope.

### One breakthrough feature

**N200-1 - Repair Bench Handoff.** A repair shop or developer workstation can package a selected case, its reviewed evidence, rule versions, targets, and technician approval into a bounded, encrypted local handoff. A second Windows or Linux workstation can import it offline or on a controlled local network, verify its integrity and target requirements, run an allowlisted read-only diagnostic checklist or a pre-approved narrow operation plan, and return a separate signed evidence receipt. The original case owner reviews the received result before closing or linking it to the case.

**New because:** Existing casebooks, replay, reports, and multi-device queues preserve evidence locally but do not package an approved bench job for another workstation or return a verifiable execution receipt.

- **Accept:** A technician exports one case without other cases or customer fields, transfers the package to a second Windows or Linux host, and verifies the archive identity and rule version.
- **Accept:** The receiving host validates target identity, supported operations, workstation prerequisites, evidence age, and approval scope before running. Missing or changed prerequisites produce blocked or unknown status.
- **Accept:** The receiving host executes only an allowlisted read-only checklist or a separately reviewed narrow operation; it never accepts arbitrary shell commands, arbitrary scripts, firmware writes, unlocks, wiping, or device-wide reboot automation unless added to a later reviewed release.
- **Accept:** The returned receipt identifies what ran, target results, timestamps, elapsed time, errors, skipped checks, and evidence diffs while preserving the original source package as immutable.
- **Accept:** The original workstation imports the receipt as reviewable work, not as an automatic repair approval or automatic case closure. Identity mismatch, stale evidence, oversized archives, unknown rule versions, duplicate packages, and malformed signatures are rejected.
- **Accept:** Package transfer may use encrypted local files or an explicitly configured controlled network service; no cloud account or anonymous upload is required. No pairing codes, credentials, private paths, or unrelated case data are stored in logs.

**Example:** A Windows bench records mismatched ADB and MTP interfaces and sends one reviewed case to a Linux developer bench. Linux verifies the target and runs the allowlisted read-only toolchain and transport checks. It returns a result showing tool shadowing, authorization state, and failed evidence collection. The Windows technician reviews the receipt, compares it with the original timeline, and decides whether to approve a separate supported repair.

### Major program UI improvements for 2.0

1. **Bench command center.** Replace scattered screens for cases, replay, readiness, and devices with one desktop workspace that shows the active case, selected targets, workstation role, evidence status, and next safe action.
2. **Evidence graph and timeline.** Display connection transitions, scans, baseline comparisons, hardware observations, transfer receipts, and bench results as one case-scoped timeline with source and timestamp provenance.
3. **Handoff approval console.** Add a reviewable package summary, target and prerequisite list, allowlisted operation preview, integrity details, stop conditions, and separate send/import/approve actions.
4. **Received-work review.** Compare returned evidence against the original snapshot with explicit added, changed, missing, and conflicting outcomes; require technician acknowledgment before linking results to a case.
5. **Desktop evidence report surface.** Provide case, technician, customer, and remote-bench report views with selectable fields, visible unresolved evidence, and explicit export redaction warnings.
6. **Recoverable bench UI state.** Resume interrupted review, import, execution, or result-link operations after restart without replaying valid work or changing targets.
7. **Accessible, local desktop polish.** Improve keyboard navigation, focus states, dense-table handling, long evidence text, destructive-action confirmation, and Windows/Linux font/layout behavior. Visual polish does not earn a roadmap feature slot.

### Honesty and boundaries

- **Not remote shell control:** The receiving host cannot execute arbitrary commands, scripts, firmware writes, unlock operations, or wiping.
- **Not an identity claim:** A returned device or host match is based on reviewed evidence and explicit target rules, not a phone name or one USB VID/PID.
- **Not a cloud product:** 2.0 may use local files or a controlled network service, but it requires no account and does not implicitly upload customer data.
- **Not a safety guarantee:** The feature does not prove flashing safety, firmware compatibility, bootloader state, or physical repair success.
- **Not replacement for validation:** Physical device checks, installer checks, evidence review, and user approval remain required for hardware claims and destructive actions.

### 2.0 release gate

1. Demonstrate an approved one-case handoff from Windows to Linux and Linux to Windows, with no unrelated case records included.
2. Run an allowlisted read-only checklist on at least two vendors and return a receipt that can be linked and reviewed after restart.
3. Reject mismatched targets, stale evidence, unsupported operations, malformed packages, duplicate delivery, and unknown rule versions.
4. Show cancellation, network failure, partial collection, and receiving-host restart without contaminating the source case or inventing a pass result.
5. Demonstrate the major UI views with real handoff state, keyboard operation, and a customer-readable evidence report.
6. Complete physical Windows and Linux validation before releasing 2.0. Web UI development is outside the release scope.

## Shared engineering and release gates

- **Desktop first, truthful preview:** Implement real capabilities in the desktop app. Reflect supported workflows in the web demo as explicitly simulated; browser interaction is not hardware validation.
- **Platform coverage:** Windows 10/11 are the primary service-bench targets. Preserve Debian-supported behavior, test shared changes there, and explicitly label Windows-only features rather than promising unsupported parity.
- **Fresh, scoped evidence:** Track source, target, time, coverage, and failure states. Do not silently correlate different devices across transport changes.
- **Safe action boundaries:** Read-only diagnostics by default; review/approval before changes. No disabling driver signing, authentication bypasses, unattended destructive batches, or assurances of universal recovery.
- **Local-first privacy:** No new account or cloud upload requirement. Keep identifiers out of default shared exports; make optional retention and sharing explicit. Do not store pairing codes or credentials in logs or project files.
- **Compatibility:** Test local-data/schema migration, existing backup compatibility, transfer restart/recovery, installer upgrade behavior, and preservation of user data for each release.
- **Validation:** Focused automated tests for every numbered behavior, fixture-based error paths, applicable build/type checks, and physical-device tests for hardware claims. Publish unsupported and untested cases.
- **Release record:** Each release notes all five improvement IDs and both new-feature IDs with acceptance evidence. Do not bump the version or publish a release merely because this roadmap exists.

## Execution checkpoint - 2026-12-18 (historical)

**Stopped at the 1.8.5 physical-validation prerequisite. No 1.8.5 functionality has been implemented in this work session.**

- **Automated baseline, fixture-based only:** `python -m unittest discover -s tests -p test_driver_health.py`, run from `windows-app`, passed all 10 existing tests. These validate existing 1.8.1 behavior; they are not acceptance evidence for the proposed 1.8.5 changes.
- **Physical prerequisite attempted:** A read-only Windows `Get-CimInstance` query of `Win32_PnPEntity`, filtered to USB interfaces, failed with `Access to a CIM resource was not available to the client.` The sandbox session could not access the required Windows device inventory. No alternate access path or elevation was attempted.
- **Still unverified:** Actual connected-device inventory, renamed Samsung and second-vendor separation, two simultaneous phones, real unplug/replug and authorization transitions, and the complete intake-to-repair-to-export hardware workflow. The failed query does not prove that no phones are connected.
- **Gate status:** Blocked, not passed. No physical-device acceptance test has passed, and no simulated result substitutes for one. The remaining 1.8.5 implementation, automated acceptance tests, migration/installer checks, and hardware gates are outstanding.
- **Scope held:** Version remains 1.8.1. No 1.9.0 reassessment or implementation, later milestone work, pull request, or publication was performed.

At that checkpoint, resumption required physical validation or an explicit revision of execution authorization. The subsequent authorization below supersedes that implementation pause, not the physical-validation gate.

## Workspace and authorization update - 2026-12-23

- **Working location:** All future project work is in `E:\ADHA`. The app registered it as a folder project; a `.git` entry was observed, but Git validity is unverified.
- **Authorized next work:** The user subsequently allowed 1.8.5 implementation and automated tests while physical validation remains outstanding. All 1.8.5 acceptance criteria and release gates, including physical validation, must pass before reassessing or starting 1.9.0.
- **Current evidence:** This transfer changes documentation only. No 1.8.5 implementation or new test evidence is claimed; the historical 10 fixture tests are not hardware or 1.8.5 acceptance evidence.
- **Boundaries:** Stop after 1.9.0. No later milestone implementation, pull request, or publication is authorized. The 2.0 direction remains research-only.
- **Inspection limitation:** Sandbox blocked nested-instruction discovery in this workspace. No alternate discovery method was attempted; additional nested instructions remain unverified.
