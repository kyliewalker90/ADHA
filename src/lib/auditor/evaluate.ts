import { driverOf } from "./catalog.ts";
import type {
  Advice,
  Check,
  Conflict,
  Driver,
  Evaluation,
  Factor,
  Station,
} from "./types.ts";

export function readinessLabel(score: number): string {
  if (score >= 90) return "Flash Ready";
  if (score >= 75) return "Minor Issues";
  if (score >= 50) return "Driver Problems";
  return "Serious Conflicts";
}

function adbInterfaceCount(station: Station): number {
  const primary = driverOf(station, "adb").status === "missing" ? 0 : 1;
  const extras = station.extraInterfaces.filter((item) => item.kind === "adb").length;
  return primary + extras;
}

export function mtkReadiness(station: Station): Check[] {
  const pre = driverOf(station, "mtk-preloader");
  const vcom = driverOf(station, "mtk-vcom");
  const usbdk = driverOf(station, "usbdk");
  return [
    {
      id: "py",
      group: "Environment",
      label: "Python installed",
      ok: station.env.pythonInstalled,
      detail: station.env.pythonInstalled
        ? station.env.pythonVersion
        : "Python 3.12 is required for MTKClient",
    },
    {
      id: "pypath",
      group: "Environment",
      label: "Python on PATH",
      ok: station.env.pythonInstalled && station.env.pythonOnPath,
      detail: station.env.pythonOnPath ? "Interpreter resolves from PATH" : "PATH entry missing",
    },
    {
      id: "usbdk",
      group: "Drivers",
      label: "UsbDk installed",
      ok: usbdk.status === "installed" && usbdk.signature === "signed",
      detail: usbdk.status === "installed" ? `${usbdk.version} · ${usbdk.provider}` : "Package missing",
    },
    {
      id: "usbdk-svc",
      group: "Permissions",
      label: "UsbDk service",
      ok: station.env.usbdkService === "running",
      detail: station.env.usbdkService,
    },
    {
      id: "pre",
      group: "Drivers",
      label: "Preloader driver",
      ok: pre.status === "installed" && pre.signature === "signed",
      detail: pre.binding,
    },
    {
      id: "vcom",
      group: "Drivers",
      label: "VCOM driver",
      ok: vcom.status === "installed" && vcom.signature === "signed",
      detail: vcom.binding,
    },
    {
      id: "libusb",
      group: "Drivers",
      label: "libusb backend",
      ok: station.env.libusbOk,
      detail: station.env.libusbOk ? "Compatible" : "Backend unavailable",
    },
  ];
}

export function mtkReady(station: Station): boolean {
  return mtkReadiness(station).every((check) => check.ok);
}

function advise(station: Station, conflicts: Conflict[]): Advice[] {
  const out: Advice[] = [];
  const pre = driverOf(station, "mtk-preloader");
  const usbdk = driverOf(station, "usbdk");
  const mtkDevice = station.devices.some((device) => device.mode === "mtk-preloader");

  if (mtkDevice && !mtkReady(station)) {
    const causes: string[] = [];
    if (pre.status === "conflict" || /usbser|generic/i.test(pre.binding)) {
      causes.push(
        "Windows assigned the preloader (VID 0E8D PID 2000) to usbser.sys or another generic inbox driver.",
      );
    }
    if (pre.signature === "unsigned" || pre.signature === "invalid") {
      causes.push(
        "The MediaTek INF is unsigned or its catalog hash does not match, so Plug and Play rejected it while signature enforcement is on.",
      );
    }
    if (usbdk.status !== "installed" || station.env.usbdkService !== "running") {
      causes.push("UsbDk is missing or the service is stopped, so MTKClient cannot claim the interface.");
    }
    if (!station.env.libusbOk) {
      causes.push("The libusb backend MTKClient expects is not available.");
    }
    if (!station.env.pythonInstalled) {
      causes.push("Python is not installed, so MTKClient cannot start.");
    } else if (!station.env.pythonOnPath) {
      causes.push("Python is installed but the interpreter is not on PATH for this process.");
    }
    if (!station.env.isAdmin) {
      causes.push("The session is not elevated. Driver-store edits and the UsbDk service will fail.");
    }
    if (causes.length === 0) {
      causes.push("The phone is not in the short preloader window. Power it off before connecting.");
    }
    const steps: string[] = [];
    if (pre.status !== "installed" || pre.signature !== "signed") {
      steps.push(
        "Install the signed MediaTek preloader package and confirm the port is MediaTek PreLoader USB VCOM, not USB Serial Device.",
      );
    }
    if (usbdk.status !== "installed") steps.push("Install UsbDk and confirm the service is running.");
    else if (station.env.usbdkService !== "running") steps.push("Start the UsbDk service, then replug the cable.");
    if (!station.env.pythonInstalled || !station.env.pythonOnPath) {
      steps.push("Install Python 3.12 and add the interpreter to the system PATH.");
    }
    if (!station.env.libusbOk) steps.push("Repair the UsbDk / libusb backend, then retry.");
    steps.push("Power the phone off, hold Volume Down, and connect USB until the preloader port enumerates.");
    out.push({
      id: "mtk-detect",
      problem: "MTKClient cannot detect device.",
      likelyCauses: causes,
      steps,
      fixId: pre.status !== "installed" ? "fix-preloader" : "fix-usbdk",
    });
  }

  const edl = station.devices.find((device) => device.mode === "edl");
  const qd = driverOf(station, "qualcomm");
  if (edl && qd.status !== "installed") {
    out.push({
      id: "edl",
      problem: "QFIL cannot open the QDLoader port.",
      likelyCauses: [
        "HS-USB QDLoader 9008 is bound to a generic USB serial driver.",
        "The Qualcomm driver package is missing from the driver store.",
        station.env.isAdmin
          ? "The COM port is present but no signed QDLoader INF owns VID 05C6 PID 9008."
          : "The process is not elevated, so the COM port cannot be claimed.",
      ],
      steps: [
        "Install the Qualcomm HS-USB QDLoader 9008 package from the driver repository.",
        `Confirm Device Manager shows Qualcomm HS-USB QDLoader 9008${edl.comPort ? ` on ${edl.comPort}` : ""}.`,
        "Reconnect the device with the EDL key combo or test points still held, then rescan.",
      ],
      fixId: "fix-qdloader",
    });
  }

  if (conflicts.some((conflict) => conflict.id === "multi-adb")) {
    out.push({
      id: "multi-adb",
      problem: "ADB drops the device or lists it as unauthorized at random.",
      likelyCauses: [
        "More than one driver exposes an ADB interface.",
        "A legacy ClockworkMod or stale OEM interface enumerates before the intended package.",
      ],
      steps: [
        "Remove the extra ADB interfaces and keep one signed package.",
        "Kill the ADB server, replug the cable, then list devices again.",
        "Do not stack a second composite ADB function on top of Google WinUSB.",
      ],
      fixId: "fix-duplicate-adb",
    });
  }

  if (!station.env.platformToolsInstalled || !station.env.platformToolsOnPath) {
    out.push({
      id: "path-tools",
      problem: "ADB and Fastboot are not available from a terminal.",
      likelyCauses: [
        station.env.platformToolsInstalled
          ? "platform-tools is installed but its folder is not on PATH."
          : "Android platform-tools is not installed.",
      ],
      steps: [
        "Install platform-tools and add that folder to the system PATH.",
        "Open a new elevated terminal so the updated PATH is visible.",
      ],
      fixId: "fix-platform-tools",
    });
  }

  if (!station.env.isAdmin) {
    out.push({
      id: "admin",
      problem: "Driver repairs will be denied.",
      likelyCauses: ["pnputil, the driver store, and service control require an elevated token."],
      steps: ["Relaunch the auditor as administrator, then run the scan again."],
      fixId: "fix-admin",
    });
  }

  if (out.length === 0) {
    out.push({
      id: "clear",
      problem: "No blocking fault is detected.",
      likelyCauses: ["Bindings, PATH, and services match a flash-ready station."],
      steps: ["Connect the phone in the mode you need and use ADB, Fastboot, or the matching OEM tool."],
    });
  }

  return out;
}

function pushDriverGaps(station: Station, conflicts: Conflict[]) {
  const skip = new Set<string>();
  if (conflicts.some((conflict) => conflict.id === "mtk-generic")) skip.add("mtk-preloader");
  if (conflicts.some((conflict) => conflict.id === "edl-qdloader")) skip.add("qualcomm");

  for (const driver of station.drivers) {
    if (skip.has(driver.id)) continue;
    const critical = isCriticalGap(station, driver);
    if (driver.status === "missing") {
      conflicts.push({
        id: `gap-${driver.id}`,
        severity: critical ? "critical" : "warning",
        title: `${driver.name} is missing.`,
        detail: critical
          ? "A connected device needs this package before the matching tool can open it."
          : "The station catalog expects this package even though the current phone does not require it.",
        fixId: fixForDriver(driver.id),
      });
    } else if (driver.status === "outdated") {
      conflicts.push({
        id: `old-${driver.id}`,
        severity: "warning",
        title: `${driver.name} is outdated (${driver.version}).`,
        detail: `Catalog version is newer than the copy dated ${driver.date}.`,
        fixId: fixForDriver(driver.id),
      });
    }
    if (driver.status !== "missing" && (driver.signature === "unsigned" || driver.signature === "invalid")) {
      conflicts.push({
        id: `sig-${driver.id}`,
        severity: driver.signature === "invalid" ? "critical" : "warning",
        title: `${driver.name} has an ${driver.signature} signature.`,
        detail:
          "Windows can refuse the package while signature enforcement is on, then fall back to a generic inbox driver.",
        fixId: driver.id === "mtk-preloader" ? "fix-preloader" : "fix-signatures",
      });
    }
  }
}

function isCriticalGap(station: Station, driver: Driver): boolean {
  const modes = new Set(station.devices.map((device) => device.mode));
  if (driver.id === "adb" && modes.has("adb")) return true;
  if (driver.id === "fastboot" && modes.has("fastboot")) return true;
  if ((driver.id === "mtk-preloader" || driver.id === "mtk-vcom") && modes.has("mtk-preloader")) return true;
  if (driver.id === "qualcomm" && modes.has("edl")) return true;
  if (driver.id === "samsung" && station.devices.some((device) => /samsung/i.test(device.manufacturer))) {
    return true;
  }
  if (driver.id === "usbdk" && modes.has("mtk-preloader")) return true;
  return false;
}

function fixForDriver(id: Driver["id"]): string {
  switch (id) {
    case "adb":
      return "fix-adb";
    case "fastboot":
      return "fix-fastboot";
    case "mtk-vcom":
      return "fix-vcom";
    case "mtk-preloader":
      return "fix-preloader";
    case "qualcomm":
      return "fix-qdloader";
    case "samsung":
      return "fix-samsung";
    case "usbdk":
      return "fix-usbdk";
  }
}

export function evaluate(station: Station): Evaluation {
  const factors: Factor[] = [];
  let score = 100;
  const deduct = (label: string, delta: number) => {
    if (delta === 0) return;
    factors.push({ label, delta });
    score += delta;
  };

  for (const driver of station.drivers) {
    if (driver.status === "missing") deduct(`${driver.name} missing`, -8);
    else if (driver.status === "outdated") deduct(`${driver.name} outdated`, -5);
    else if (driver.status === "conflict") deduct(`${driver.name} conflict`, -14);
    if (driver.status !== "missing" && driver.signature === "unsigned") {
      deduct(`${driver.name} unsigned`, -6);
    }
    if (driver.status !== "missing" && driver.signature === "invalid") {
      deduct(`${driver.name} invalid signature`, -8);
    }
  }

  const extras = station.extraInterfaces.filter((item) => item.kind === "adb");
  if (extras.length > 0) {
    deduct(
      `${extras.length} extra ADB interface${extras.length === 1 ? "" : "s"}`,
      -4 * extras.length,
    );
  }
  for (const extra of extras) {
    if (extra.signature === "unsigned") deduct(`${extra.name} unsigned`, -6);
    if (extra.signature === "invalid") deduct(`${extra.name} invalid signature`, -8);
  }

  const env = station.env;
  if (!env.platformToolsInstalled) deduct("Platform-tools missing", -12);
  else if (!env.platformToolsOnPath) deduct("Platform-tools not on PATH", -6);
  if (!env.pythonInstalled) deduct("Python missing", -4);
  else if (!env.pythonOnPath) deduct("Python not on PATH", -3);
  if (!env.javaInstalled) deduct("Java missing", -2);
  if (!env.isAdmin) deduct("Not running as administrator", -4);
  const usbdk = driverOf(station, "usbdk");
  if (usbdk.status !== "missing" && env.usbdkService === "stopped") deduct("UsbDk service stopped", -5);
  if (!env.libusbOk) deduct("libusb backend unavailable", -4);
  if (!env.signatureEnforcement) deduct("Signature enforcement disabled", -4);
  if (station.devices.some((device) => device.mode === "adb") && env.platformToolsInstalled && !env.adbResponds) {
    deduct("ADB server not responding", -5);
  }
  if (
    station.devices.some((device) => device.mode === "fastboot") &&
    env.platformToolsInstalled &&
    !env.fastbootResponds
  ) {
    deduct("Fastboot not responding", -5);
  }

  score = Math.max(0, Math.min(100, score));

  const conflicts: Conflict[] = [];
  const pre = driverOf(station, "mtk-preloader");
  if (pre.status === "conflict" || /usbser|generic microsoft/i.test(pre.binding)) {
    conflicts.push({
      id: "mtk-generic",
      severity: "critical",
      title: "MediaTek Preloader device is currently assigned to a generic Microsoft USB driver.",
      detail: `Binding is “${pre.binding}”. SP Flash Tool and MTKClient will not open the port until the MediaTek INF owns VID 0E8D.`,
      fixId: "install-vcom",
    });
  }

  if (adbInterfaceCount(station) > 1) {
    const names = [
      driverOf(station, "adb").status === "missing" ? null : driverOf(station, "adb").binding,
      ...extras.map((item) => item.name),
    ].filter(Boolean);
    conflicts.push({
      id: "multi-adb",
      severity: "warning",
      title: "Multiple ADB interfaces detected. Flashing issues may occur.",
      detail: `Interfaces: ${names.join(", ")}.`,
      fixId: "fix-duplicate-adb",
    });
  }

  if (station.devices.some((device) => device.mode === "edl") && driverOf(station, "qualcomm").status !== "installed") {
    const port = station.devices.find((device) => device.mode === "edl")?.comPort;
    conflicts.push({
      id: "edl-qdloader",
      severity: "critical",
      title: "Qualcomm HS-USB QDLoader 9008 is on the bus without a working QDLoader driver.",
      detail: `QFIL needs the Qualcomm driver on VID 05C6 PID 9008${port ? ` (${port})` : ""}, not a generic serial driver.`,
      fixId: "fix-qdloader",
    });
  }

  if (!env.pythonInstalled || !env.pythonOnPath) {
    conflicts.push({
      id: "python-path",
      severity: "warning",
      title: env.pythonInstalled ? "Python is installed but not on PATH." : "Python is not installed.",
      detail: "MTKClient resolves the interpreter from PATH.",
      fixId: env.pythonInstalled ? "fix-python-path" : "fix-python-install",
    });
  }

  if (!env.platformToolsInstalled || !env.platformToolsOnPath) {
    conflicts.push({
      id: "tools-path",
      severity: env.platformToolsInstalled ? "warning" : "critical",
      title: env.platformToolsInstalled
        ? "ADB and Fastboot are installed but not on PATH."
        : "Android platform-tools is missing.",
      detail: "The auditor and every flash console call adb.exe and fastboot.exe from PATH.",
      fixId: "fix-platform-tools",
    });
  }

  if (!env.isAdmin) {
    conflicts.push({
      id: "admin",
      severity: "warning",
      title: "Auditor is not running elevated.",
      detail: "pnputil, driver-store changes, and UsbDk service control need an administrator token.",
      fixId: "fix-admin",
    });
  }

  if (usbdk.status !== "missing" && env.usbdkService === "stopped") {
    conflicts.push({
      id: "usbdk-stopped",
      severity: "warning",
      title: "UsbDk is installed but the service is stopped.",
      detail: "MTKClient cannot claim the preloader interface until UsbDk is running.",
      fixId: "fix-usbdk-service",
    });
  }

  if (!env.libusbOk) {
    conflicts.push({
      id: "libusb",
      severity: "warning",
      title: "libusb compatibility check failed.",
      detail: "MTKClient’s UsbDk backend did not respond. Reinstall UsbDk rather than a random libusb filter.",
      fixId: "fix-libusb",
    });
  }

  if (!env.signatureEnforcement) {
    conflicts.push({
      id: "testsigning",
      severity: "warning",
      title: "Driver signature enforcement is disabled.",
      detail: "Test-signing lets unsigned packages load. Turn enforcement back on after the signed catalog is installed.",
      fixId: "fix-enforcement",
    });
  }

  for (const extra of extras) {
    if (extra.signature === "unsigned" || extra.signature === "invalid") {
      conflicts.push({
        id: `sig-${extra.id}`,
        severity: extra.signature === "invalid" ? "critical" : "warning",
        title: `${extra.name} has an ${extra.signature} signature.`,
        detail: "Remove this interface. Do not disable signature enforcement to keep it.",
        fixId: "fix-duplicate-adb",
      });
    }
  }

  pushDriverGaps(station, conflicts);

  return {
    score,
    label: readinessLabel(score),
    factors,
    conflicts,
    advice: advise(station, conflicts),
  };
}

export function readinessChecks(station: Station): Check[] {
  const env = station.env;
  const checks: Check[] = [
    {
      id: "python",
      group: "Environment",
      label: "Python",
      ok: env.pythonInstalled && env.pythonOnPath,
      detail: env.pythonInstalled ? `${env.pythonVersion}${env.pythonOnPath ? "" : " · not on PATH"}` : "Not installed",
    },
    {
      id: "java",
      group: "Environment",
      label: "Java",
      ok: env.javaInstalled,
      detail: env.javaInstalled ? env.javaVersion : "Not installed",
    },
    {
      id: "tools",
      group: "Environment",
      label: "Platform-tools",
      ok: env.platformToolsInstalled && env.platformToolsOnPath,
      detail: env.platformToolsInstalled
        ? `${env.platformToolsVersion}${env.platformToolsOnPath ? "" : " · not on PATH"}`
        : "Not installed",
    },
    {
      id: "env-adb",
      group: "Environment",
      label: "ADB",
      ok: env.adbResponds && env.platformToolsOnPath,
      detail: env.adbResponds ? "Server responds" : "No response",
    },
    {
      id: "env-fastboot",
      group: "Environment",
      label: "Fastboot",
      ok: env.fastbootResponds && env.platformToolsOnPath,
      detail: env.fastbootResponds ? "Binary responds" : "No response",
    },
  ];

  for (const driver of station.drivers) {
    checks.push({
      id: `driver-${driver.id}`,
      group: "Drivers",
      label: driver.name,
      ok: driver.status === "installed" && driver.signature === "signed",
      detail: `${driver.status} · ${driver.version}`,
    });
  }

  checks.push(
    {
      id: "admin",
      group: "Permissions",
      label: "Administrator",
      ok: env.isAdmin,
      detail: env.isAdmin ? "Elevated" : "Standard user",
    },
    {
      id: "sig",
      group: "Permissions",
      label: "Signature enforcement",
      ok: env.signatureEnforcement,
      detail: env.signatureEnforcement ? "Enforced" : "Disabled",
    },
    {
      id: "usbdk-svc",
      group: "Permissions",
      label: "UsbDk service",
      ok: env.usbdkService === "running",
      detail: env.usbdkService,
    },
  );

  return checks;
}
