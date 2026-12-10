import { mtkReady } from "./evaluate.ts";
import type { Device, Station } from "./types.ts";

export type AdbAction = "start" | "kill" | "reconnect" | "reboot" | "recovery" | "bootloader";

export type FastbootAction = "info" | "unlock" | "flash" | "recovery" | "reboot";

export type MtkAction = "detect" | "info" | "dump" | "unlock" | "backup";

export interface CommandResult {
  ok: boolean;
  lines: string[];
  station: Station;
  log: string;
  kind: "activity" | "error";
}

function clone(station: Station): Station {
  return structuredClone(station);
}

function toolsMissing(station: Station): string | null {
  if (!station.env.platformToolsInstalled) return "'adb' is not recognized as an internal or external command.";
  if (!station.env.platformToolsOnPath) {
    return "adb is installed but not on PATH. Add the platform-tools folder, then open a new terminal.";
  }
  return null;
}

function adbDevice(station: Station): Device | undefined {
  return station.devices.find((device) => device.mode === "adb");
}

function fastbootDevice(station: Station): Device | undefined {
  return station.devices.find((device) => device.mode === "fastboot");
}

function mtkDevice(station: Station): Device | undefined {
  return station.devices.find((device) => device.mode === "mtk-preloader");
}

export function executeAdb(station: Station, action: AdbAction): CommandResult {
  const next = clone(station);
  const blocked = toolsMissing(next);
  if (blocked || !next.env.adbResponds) {
    const line = blocked ?? "error: protocol fault, ADB server did not respond";
    return { ok: false, lines: [`$ adb`, line], station: next, log: line, kind: "error" };
  }

  const device = adbDevice(next);
  const serial = device?.serial ?? "";

  if (action === "start") {
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: "ADB server started",
      lines: [
        "$ adb start-server",
        "Android Debug Bridge version 1.0.41",
        `Version ${next.env.platformToolsVersion}-adha`,
        "* daemon not running; starting now at tcp:5037",
        "* daemon started successfully",
      ],
    };
  }

  if (action === "kill") {
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: "ADB server stopped",
      lines: ["$ adb kill-server", "* server stopped *"],
    };
  }

  if (!device) {
    return {
      ok: false,
      station: next,
      kind: "error",
      log: "ADB found no device",
      lines: ["$ adb devices", "List of devices attached", "", "error: no devices/emulators found"],
    };
  }

  if (action === "reconnect") {
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `Reconnected ${serial}`,
      lines: ["$ adb reconnect", "disconnected all", `reconnected ${serial}`],
    };
  }

  if (action === "reboot") {
    device.stateLabel = "device";
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `Reboot sent to ${serial}`,
      lines: [`$ adb -s ${serial} reboot`, `sent to ${serial}`, "[bench] Simulated. The handset was not rebooted."],
    };
  }

  if (action === "recovery") {
    device.stateLabel = "recovery";
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `${serial} marked recovery`,
      lines: [
        `$ adb -s ${serial} reboot recovery`,
        `sent to ${serial}`,
        "[bench] Simulated. State label set to recovery.",
      ],
    };
  }

  device.mode = "fastboot";
  device.pid = "4EE0";
  device.stateLabel = "fastboot";
  return {
    ok: true,
    station: next,
    kind: "activity",
    log: `${serial} moved to fastboot`,
    lines: [
      `$ adb -s ${serial} reboot bootloader`,
      `sent to ${serial}`,
      "[bench] Simulated. Mode is now fastboot.",
    ],
  };
}

const PRODUCTS: Record<string, string> = {
  "Pixel 8 Pro": "husky",
  "Pixel 7": "panther",
  "Galaxy S23": "dm1q",
  "Redmi Note 12": "topaz",
  "Nothing Phone (2)": "Pong",
};

export function executeFastboot(
  station: Station,
  action: FastbootAction,
  args: { partition?: string; image?: string } = {},
): CommandResult {
  const next = clone(station);
  if (!next.env.platformToolsInstalled || !next.env.platformToolsOnPath || !next.env.fastbootResponds) {
    const line = !next.env.platformToolsInstalled
      ? "'fastboot' is not recognized as an internal or external command."
      : "fastboot is not on PATH or did not respond.";
    return { ok: false, lines: ["$ fastboot", line], station: next, log: line, kind: "error" };
  }
  const device = fastbootDevice(next);
  if (!device) {
    return {
      ok: false,
      station: next,
      kind: "error",
      log: "Fastboot found no device",
      lines: ["$ fastboot devices", "", "error: no devices in fastboot"],
    };
  }

  const product = PRODUCTS[device.name] ?? device.model.toLowerCase();

  if (action === "info") {
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `fastboot getvar ${device.serial}`,
      lines: [
        `$ fastboot -s ${device.serial} getvar all`,
        `(bootloader) product:${product}`,
        `(bootloader) serialno:${device.serial}`,
        `(bootloader) unlocked:${device.bootloader === "unlocked" ? "yes" : "no"}`,
        `(bootloader) secure:${device.bootloader === "unlocked" ? "no" : "yes"}`,
        `(bootloader) version-bootloader:${product}-16.2-13239512`,
        `(bootloader) version-os:${device.androidVersion}`,
        `(bootloader) current-slot:a`,
        "(bootloader) max-download-size:0x10000000",
        "Finished. Total time: 0.084s",
      ],
    };
  }

  if (action === "unlock") {
    if (!next.env.isAdmin) {
      return {
        ok: false,
        station: next,
        kind: "error",
        log: "Unlock refused: not elevated",
        lines: ["$ fastboot flashing unlock", "FAILED (command write failed (No such device or address))", "Not running as administrator."],
      };
    }
    device.bootloader = "unlocked";
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `Bootloader unlock flag set on ${device.serial}`,
      lines: [
        `$ fastboot -s ${device.serial} flashing unlock`,
        "(bootloader) WARNING: Unlocking the bootloader will erase user data.",
        "OKAY [ 12.441s]",
        "Finished. Total time: 12.448s",
        "[bench] Simulated lock flag only. No user data was erased.",
      ],
    };
  }

  if (action === "reboot") {
    device.mode = "adb";
    device.pid = device.manufacturer === "Samsung" ? "6860" : "4EE7";
    device.stateLabel = "device";
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `Fastboot reboot ${device.serial}`,
      lines: [`$ fastboot -s ${device.serial} reboot`, "Rebooting", "Finished. Total time: 0.021s", "[bench] Simulated. Mode is now ADB."],
    };
  }

  const partition = action === "recovery" ? "recovery" : args.partition || "boot";
  const image = args.image?.trim() || "";
  if (!image) {
    return {
      ok: false,
      station: next,
      kind: "error",
      log: "Flash blocked: image path empty",
      lines: ["$ fastboot flash", "error: image path is required"],
    };
  }
  if (device.bootloader === "locked" && partition !== "recovery") {
    return {
      ok: false,
      station: next,
      kind: "error",
      log: `Flash blocked: ${device.serial} bootloader locked`,
      lines: [
        `$ fastboot -s ${device.serial} flash ${partition} ${image}`,
        "Sending",
        "FAILED (remote: 'not allowed in locked state')",
        "Finished. Total time: 0.011s",
      ],
    };
  }
  return {
    ok: true,
    station: next,
    kind: "activity",
    log: `Simulated flash ${partition} on ${device.serial}`,
    lines: [
      `$ fastboot -s ${device.serial} flash ${partition} ${image}`,
      `Sending '${partition}' (98304 KB)            OKAY [  2.104s]`,
      `Writing '${partition}'                       OKAY [  0.331s]`,
      "Finished. Total time: 2.448s",
      "[bench] Simulated write. The image file was not opened.",
    ],
  };
}

export function executeMtk(station: Station, action: MtkAction, backupDir: string): CommandResult {
  const next = clone(station);
  if (!mtkReady(next)) {
    const line = "Blocked. MTKClient dependencies are not satisfied.";
    return { ok: false, lines: ["$ mtkclient", line], station: next, log: line, kind: "error" };
  }
  if (!next.env.isAdmin && (action === "unlock" || action === "dump" || action === "backup")) {
    const line = "This MTKClient action needs an elevated process.";
    return { ok: false, lines: ["$ mtkclient", line], station: next, log: line, kind: "error" };
  }
  const device = mtkDevice(next);
  if (!device) {
    return {
      ok: false,
      station: next,
      kind: "error",
      log: "No preloader device",
      lines: [
        "$ python -m mtkclient",
        "[mtkclient] Waiting for preloader... timeout 15s",
        "[mtkclient] No MTK device. Power off, hold Volume Down, connect USB.",
      ],
    };
  }

  const header = [
    "$ python -m mtkclient",
    "[mtkclient] Port - Device detected",
    "[mtkclient] Preloader - CPU: MT6769/MT6768",
    "[mtkclient] Preloader - HW code: 0x707",
    "[mtkclient] Preloader - Target config: 0xe5",
    "[mtkclient] Preloader - SBC enabled: True",
    "[mtkclient] DA - Upload acknowledged",
    `[mtkclient] Device: ${device.name} (${device.model})`,
    `[mtkclient] Port: ${device.comPort || "USB"}  VID ${device.vid} PID ${device.pid}`,
  ];

  if (action === "detect" || action === "info") {
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `MTK info ${device.model}`,
      lines: [
        ...header,
        `[mtkclient] Android: ${device.androidVersion}`,
        `[mtkclient] Bootloader: ${device.bootloader}`,
        `[mtkclient] Serial: ${device.serial}`,
      ],
    };
  }

  if (action === "unlock") {
    device.bootloader = "unlocked";
    return {
      ok: true,
      station: next,
      kind: "activity",
      log: `MTK unlock flag set on ${device.model}`,
      lines: [
        ...header,
        "[mtkclient] Sej - HACC init",
        "[mtkclient] Unlock: seccfg rewritten (simulated)",
        "[mtkclient] Bootloader status: unlocked",
        "[bench] Simulated. User data was not wiped and no partition was written.",
      ],
    };
  }

  const dest = backupDir.replace(/\\$/u, "");
  const parts = ["boot", "vbmeta", "dtbo", "vendor_boot", "super", "nvram", "nvcfg", "protect1", "protect2", "lk", "tee", "gz"];
  const verb = action === "dump" ? "Dumping" : "Backing up";
  return {
    ok: true,
    station: next,
    kind: "activity",
    log: `MTK ${action} listed for ${device.model}`,
    lines: [
      ...header,
      ...parts.map((part) => `[mtkclient] ${verb} ${part} -> ${dest}\\${device.model}\\${part}.img`),
      `[mtkclient] ${parts.length} partitions listed.`,
      "[bench] Simulated. No firmware bytes were written.",
    ],
  };
}
