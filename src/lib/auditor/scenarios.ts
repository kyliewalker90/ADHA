import { HEALTHY_ENV, healthyDrivers, installedDriver, missingDriver } from "./catalog.ts";
import type { Station } from "./types.ts";

function clone<T>(value: T): T {
  return structuredClone(value);
}

const pixel: Station = {
  id: "pixel-ready",
  label: "Pixel 8 Pro · flash ready",
  description: "Google phone in Android mode. One signed driver stack and platform-tools on PATH. Samsung package is one revision behind.",
  drivers: healthyDrivers().map((driver) =>
    driver.id === "samsung"
      ? {
          ...driver,
          status: "outdated",
          version: "1.7.23.0",
          date: "2021-03-02",
        }
      : driver,
  ),
  extraInterfaces: [],
  devices: [
    {
      id: "pixel8",
      mode: "adb",
      name: "Pixel 8 Pro",
      model: "GP4BC",
      manufacturer: "Google",
      androidVersion: "15",
      serial: "3A2F91C8B1",
      bootloader: "locked",
      vid: "18D1",
      pid: "4EE7",
      comPort: "",
      stateLabel: "device",
    },
  ],
  env: { ...HEALTHY_ENV, computerName: "ADHA-BENCH-01" },
};

const shop: Station = {
  id: "shop-fastboot",
  label: "Shop PC · Pixel 7 fastboot",
  description: "Bootloader cable session. Fastboot and Samsung packages are old, Python is off PATH, and UsbDk is stopped.",
  drivers: healthyDrivers().map((driver) => {
    if (driver.id === "fastboot") {
      return { ...driver, status: "outdated" as const, version: "10.0", date: "2021-01-08" };
    }
    if (driver.id === "samsung") {
      return { ...driver, status: "outdated" as const, version: "1.7.23.0", date: "2021-03-02" };
    }
    return driver;
  }),
  extraInterfaces: [],
  devices: [
    {
      id: "pixel7",
      mode: "fastboot",
      name: "Pixel 7",
      model: "GVU6C",
      manufacturer: "Google",
      androidVersion: "15",
      serial: "28111JECF01234",
      bootloader: "locked",
      vid: "18D1",
      pid: "4EE0",
      comPort: "",
      stateLabel: "fastboot",
    },
  ],
  env: {
    ...HEALTHY_ENV,
    computerName: "SHOP-PC-04",
    cpu: "Intel Core i5-12400",
    ramGb: 16,
    javaInstalled: false,
    javaVersion: "",
    pythonVersion: "3.11.9",
    pythonOnPath: false,
    usbdkService: "stopped",
  },
};

const galaxy: Station = {
  id: "galaxy-adb",
  label: "Galaxy S23 · ADB conflict",
  description: "Samsung handset with Google, Samsung, and a legacy ClockworkMod ADB interface all present.",
  drivers: healthyDrivers().map((driver) => {
    if (driver.id === "adb") {
      return {
        ...driver,
        status: "conflict" as const,
        binding: "Android ADB Interface (ambiguous)",
      };
    }
    if (driver.id === "samsung") {
      return { ...driver, status: "outdated" as const, version: "1.7.23.0", date: "2021-03-02" };
    }
    return driver;
  }),
  extraInterfaces: [
    {
      id: "adb-samsung",
      name: "Samsung Android ADB Interface",
      provider: "Samsung Electronics Co., Ltd.",
      version: "1.7.23.0",
      date: "2021-03-02",
      signature: "signed",
      kind: "adb",
    },
    {
      id: "adb-koush",
      name: "ClockworkMod Android Interface",
      provider: "Koushik Dutta",
      version: "2.0",
      date: "2013-04-11",
      signature: "unsigned",
      kind: "adb",
    },
  ],
  devices: [
    {
      id: "s23",
      mode: "adb",
      name: "Galaxy S23",
      model: "SM-S911U",
      manufacturer: "Samsung",
      androidVersion: "14",
      serial: "R5CW21ABCDE",
      bootloader: "locked",
      vid: "04E8",
      pid: "6860",
      comPort: "",
      stateLabel: "device",
    },
  ],
  env: {
    ...HEALTHY_ENV,
    computerName: "SAM-BENCH-03",
    usbdkService: "stopped",
  },
};

const redmi: Station = {
  id: "redmi-preloader",
  label: "Redmi Note 12 · preloader",
  description: "MediaTek preloader grabbed by the inbox USB serial driver. Qualcomm and UsbDk are absent. Python is not on PATH.",
  drivers: healthyDrivers().map((driver) => {
    if (driver.id === "mtk-preloader") {
      return {
        ...driver,
        status: "conflict" as const,
        version: "10.0.26100.1",
        provider: "Microsoft",
        date: "2026-10-01",
        signature: "invalid" as const,
        inf: "usbser.inf",
        binding: "USB Serial Device (usbser.sys)",
      };
    }
    if (driver.id === "qualcomm" || driver.id === "usbdk") return missingDriver(driver.id);
    return driver;
  }),
  extraInterfaces: [],
  devices: [
    {
      id: "redmi",
      mode: "mtk-preloader",
      name: "Redmi Note 12",
      model: "23021RAAEG",
      manufacturer: "Xiaomi",
      androidVersion: "14",
      serial: "MT6769-0E8D2000",
      bootloader: "unknown",
      vid: "0E8D",
      pid: "2000",
      comPort: "COM3",
      stateLabel: "preloader",
    },
  ],
  env: {
    ...HEALTHY_ENV,
    computerName: "MTK-BENCH-07",
    cpu: "AMD Ryzen 5 5600",
    ramGb: 16,
    pythonOnPath: false,
    usbdkService: "missing",
  },
};

const nothing: Station = {
  id: "nothing-edl",
  label: "Nothing Phone (2) · EDL",
  description: "Qualcomm 9008 emergency mode on a station missing QDLoader, platform-tools, and elevation.",
  drivers: [
    missingDriver("adb"),
    missingDriver("fastboot"),
    installedDriver("mtk-vcom"),
    installedDriver("mtk-preloader"),
    {
      ...installedDriver("qualcomm"),
      status: "conflict",
      version: "10.0.26100.1",
      provider: "Microsoft",
      date: "2026-02-01",
      signature: "invalid",
      inf: "usbser.inf",
      binding: "USB Serial Device (usbser.sys)",
    },
    missingDriver("samsung"),
    missingDriver("usbdk"),
  ],
  extraInterfaces: [],
  devices: [
    {
      id: "nothing2",
      mode: "edl",
      name: "Nothing Phone (2)",
      model: "A065",
      manufacturer: "Nothing",
      androidVersion: "14",
      serial: "QDLOADER9008",
      bootloader: "unknown",
      vid: "05C6",
      pid: "9008",
      comPort: "COM5",
      stateLabel: "qdloader",
    },
  ],
  env: {
    ...HEALTHY_ENV,
    computerName: "EDL-BENCH-02",
    os: "Windows 11 Home 24H2",
    build: "26100.1742",
    cpu: "AMD Ryzen 5 5600",
    ramGb: 16,
    pythonInstalled: false,
    pythonVersion: "",
    pythonOnPath: false,
    javaInstalled: false,
    javaVersion: "",
    platformToolsInstalled: false,
    platformToolsVersion: "",
    platformToolsOnPath: false,
    adbResponds: false,
    fastbootResponds: false,
    isAdmin: false,
    usbdkService: "missing",
  },
};

const SCENARIOS: Record<string, Station> = {
  [pixel.id]: pixel,
  [shop.id]: shop,
  [galaxy.id]: galaxy,
  [redmi.id]: redmi,
  [nothing.id]: nothing,
};

export const SCENARIO_LIST: { id: string; label: string; blurb: string }[] = [
  pixel,
  shop,
  galaxy,
  redmi,
  nothing,
].map((station) => ({ id: station.id, label: station.label, blurb: station.description }));

export const DEFAULT_SCENARIO = redmi.id;

export function createScenario(id: string): Station {
  const station = SCENARIOS[id];
  if (!station) throw new Error(`Unknown bench ${id}`);
  return clone(station);
}
