import { CATALOG, installedDriver } from "./catalog.ts";
import type { DriverId, ExtraInterface, Station } from "./types.ts";

export interface FixResult {
  station: Station;
  message: string;
  kind: "activity" | "install";
}

export const FIX_LABELS: Record<string, string> = {
  "fix-preloader": "Reinstall the MediaTek preloader driver and rebind the port",
  "fix-vcom": "Install MediaTek USB VCOM",
  "fix-duplicate-adb": "Remove extra ADB interfaces",
  "fix-adb": "Install the Google ADB driver",
  "fix-fastboot": "Install the fastboot driver",
  "fix-qdloader": "Install Qualcomm HS-USB QDLoader 9008",
  "fix-samsung": "Install the Samsung USB driver",
  "fix-usbdk": "Install UsbDk and start the service",
  "fix-usbdk-service": "Start the UsbDk service",
  "fix-platform-tools": "Install platform-tools and add them to PATH",
  "fix-python-path": "Add Python to PATH",
  "fix-python-install": "Install Python 3.12 and add it to PATH",
  "fix-admin": "Relaunch elevated",
  "fix-signatures": "Replace unsigned packages with signed catalog copies",
  "fix-libusb": "Restore the libusb backend",
  "fix-enforcement": "Turn signature enforcement back on",
  "install-platform-tools": "Install the Android platform-tools package",
  "install-mediatek": "Install the MediaTek package",
  "install-vcom": "Install MTK VCOM Drivers",
  "install-qualcomm": "Install the Qualcomm package",
  "install-samsung": "Install the Samsung package",
  "install-usbdk": "Install the UsbDk package",
};

function clone(station: Station): Station {
  return structuredClone(station);
}

function put(station: Station, id: DriverId, over: Partial<Station["drivers"][number]> = {}): Station {
  const next = installedDriver(id, over);
  const has = station.drivers.some((driver) => driver.id === id);
  return {
    ...station,
    drivers: has ? station.drivers.map((driver) => (driver.id === id ? next : driver)) : [...station.drivers, next],
  };
}

function signAll(station: Station): Station {
  return {
    ...station,
    drivers: station.drivers.map((driver) =>
      driver.status !== "missing" && driver.signature !== "signed"
        ? { ...driver, signature: "signed", provider: CATALOG[driver.id].provider }
        : driver,
    ),
    extraInterfaces: station.extraInterfaces.map(
      (item): ExtraInterface => ({ ...item, signature: "signed" }),
    ),
  };
}

export function applyFix(station: Station, fixId: string): FixResult | null {
  let next = clone(station);
  let kind: FixResult["kind"] = "activity";
  let message = FIX_LABELS[fixId] ?? fixId;

  switch (fixId) {
    case "fix-preloader":
    case "fix-vcom":
    case "fix-adb":
    case "fix-fastboot":
    case "fix-qdloader":
    case "fix-samsung": {
      const id: DriverId =
        fixId === "fix-preloader"
          ? "mtk-preloader"
          : fixId === "fix-vcom"
            ? "mtk-vcom"
            : fixId === "fix-adb"
              ? "adb"
              : fixId === "fix-fastboot"
                ? "fastboot"
                : fixId === "fix-qdloader"
                  ? "qualcomm"
                  : "samsung";
      next = put(next, id);
      kind = "install";
      break;
    }
    case "fix-usbdk":
    case "install-usbdk":
      next = put(next, "usbdk");
      next.env = { ...next.env, usbdkService: "running", libusbOk: true };
      kind = "install";
      break;
    case "fix-usbdk-service":
      next.env = { ...next.env, usbdkService: "running" };
      break;
    case "fix-duplicate-adb":
      next = put(next, "adb");
      next = { ...next, extraInterfaces: next.extraInterfaces.filter((item) => item.kind !== "adb") };
      kind = "install";
      break;
    case "fix-platform-tools":
      next = put(next, "adb");
      next = put(next, "fastboot");
      next.env = {
        ...next.env,
        platformToolsInstalled: true,
        platformToolsOnPath: true,
        platformToolsVersion: next.env.platformToolsVersion || "36.0.0",
        adbResponds: true,
        fastbootResponds: true,
      };
      kind = "install";
      break;
    case "install-platform-tools":
      next = put(next, "adb");
      next = put(next, "fastboot");
      next = { ...next, extraInterfaces: next.extraInterfaces.filter((item) => item.kind !== "adb") };
      next.env = {
        ...next.env,
        platformToolsInstalled: true,
        platformToolsOnPath: true,
        platformToolsVersion: "36.0.0",
        adbResponds: true,
        fastbootResponds: true,
        isAdmin: true,
      };
      kind = "install";
      message = "Android platform-tools installed. ADB and Fastboot are on PATH, and extra ADB interfaces were removed.";
      break;
    case "install-mediatek":
      next = put(next, "mtk-vcom");
      next = put(next, "mtk-preloader");
      next = put(next, "usbdk");
      next.env = {
        ...next.env,
        usbdkService: "running",
        libusbOk: true,
        pythonInstalled: true,
        pythonOnPath: true,
        pythonVersion: next.env.pythonVersion || "3.12.6",
        isAdmin: true,
      };
      kind = "install";
      message = "MediaTek package installed. Preloader, UsbDk, and Python 3.12 are ready for MTKClient.";
      break;
    case "install-vcom":
      next = put(next, "mtk-vcom");
      next = put(next, "mtk-preloader");
      next.env = { ...next.env, isAdmin: true };
      kind = "install";
      message = "MTK VCOM drivers installed. VID 0E8D is MediaTek PreLoader USB VCOM, not USB Serial Device.";
      break;
    case "install-qualcomm":
      next = put(next, "qualcomm");
      next.env = { ...next.env, isAdmin: true };
      kind = "install";
      message = "Qualcomm package installed. HS-USB QDLoader 9008 is bound to the signed driver.";
      break;
    case "install-samsung":
      next = put(next, "samsung");
      next.env = { ...next.env, isAdmin: true };
      kind = "install";
      message = "Samsung package installed. The composite USB driver is the current signed catalog copy.";
      break;
    case "fix-python-path":
      next.env = {
        ...next.env,
        pythonInstalled: true,
        pythonOnPath: true,
        pythonVersion: next.env.pythonVersion || "3.12.6",
      };
      break;
    case "fix-python-install":
      next.env = { ...next.env, pythonInstalled: true, pythonOnPath: true, pythonVersion: "3.12.6" };
      kind = "install";
      break;
    case "fix-admin":
      next.env = { ...next.env, isAdmin: true };
      break;
    case "fix-signatures":
      next = signAll(next);
      kind = "install";
      break;
    case "fix-libusb":
      next.env = { ...next.env, libusbOk: true };
      break;
    case "fix-enforcement":
      next.env = { ...next.env, signatureEnforcement: true };
      break;
    default:
      return null;
  }

  return { station: next, message, kind };
}

export interface PackageSpec {
  id: "vcom" | "platform-tools" | "mediatek" | "qualcomm" | "samsung" | "usbdk";
  name: string;
  summary: string;
  includes: string[];
  fixId: string;
}

export const PACKAGES: PackageSpec[] = [
  {
    id: "vcom",
    name: "MTK VCOM Drivers",
    summary: "Signed MediaTek USB VCOM set. Rebinds the preloader off usbser.sys.",
    includes: ["usbvcom.inf", "MediaTek USB Port", "MediaTek PreLoader USB VCOM"],
    fixId: "install-vcom",
  },
  {
    id: "platform-tools",
    name: "Android platform-tools",
    summary: "ADB, Fastboot, and the Google USB bootloader interfaces.",
    includes: ["ADB", "Fastboot", "Google USB driver 11.0"],
    fixId: "install-platform-tools",
  },
  {
    id: "mediatek",
    name: "MediaTek package",
    summary: "VCOM, preloader, UsbDk, and the Python runtime MTKClient needs.",
    includes: ["MTK USB driver", "VCOM driver", "Preloader driver", "UsbDk", "Python 3.12 on PATH"],
    fixId: "install-mediatek",
  },
  {
    id: "qualcomm",
    name: "Qualcomm package",
    summary: "HS-USB QDLoader 9008 for EDL and QFIL.",
    includes: ["QDLoader driver 2.2.6.0"],
    fixId: "install-qualcomm",
  },
  {
    id: "samsung",
    name: "Samsung package",
    summary: "Samsung Mobile USB composite driver for Download mode and ADB.",
    includes: ["Samsung USB Driver 1.7.61.0"],
    fixId: "install-samsung",
  },
  {
    id: "usbdk",
    name: "UsbDk package",
    summary: "UsbDk filter used by MTKClient. Starts and verifies the service.",
    includes: ["UsbDk 1.0.22", "Service autostart"],
    fixId: "install-usbdk",
  },
];

export function packageReady(station: Station, id: PackageSpec["id"]): boolean {
  const driver = (key: DriverId) => station.drivers.find((item) => item.id === key);
  const healthy = (key: DriverId) => {
    const item = driver(key);
    return item?.status === "installed" && item.signature === "signed";
  };
  if (id === "platform-tools") {
    return (
      station.env.platformToolsInstalled &&
      station.env.platformToolsOnPath &&
      station.env.adbResponds &&
      station.env.fastbootResponds &&
      healthy("adb") &&
      healthy("fastboot")
    );
  }
  if (id === "vcom") return healthy("mtk-vcom") && healthy("mtk-preloader");
  if (id === "mediatek") {
    return (
      healthy("mtk-vcom") &&
      healthy("mtk-preloader") &&
      healthy("usbdk") &&
      station.env.usbdkService === "running" &&
      station.env.libusbOk &&
      station.env.pythonInstalled &&
      station.env.pythonOnPath
    );
  }
  if (id === "qualcomm") return healthy("qualcomm");
  if (id === "samsung") return healthy("samsung");
  return healthy("usbdk") && station.env.usbdkService === "running";
}
