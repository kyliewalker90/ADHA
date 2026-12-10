import type { Driver, DriverId, Environment, Station } from "./types.ts";

export const CATALOG: Record<DriverId, Omit<Driver, "status">> = {
  adb: {
    id: "adb",
    name: "ADB Driver",
    version: "11.0",
    provider: "Google, Inc.",
    date: "2024-08-13",
    signature: "signed",
    inf: "android_winusb.inf",
    binding: "Android ADB Interface",
  },
  fastboot: {
    id: "fastboot",
    name: "Fastboot Driver",
    version: "11.0",
    provider: "Google, Inc.",
    date: "2024-08-13",
    signature: "signed",
    inf: "android_winusb.inf",
    binding: "Android Bootloader Interface",
  },
  "mtk-vcom": {
    id: "mtk-vcom",
    name: "MTK VCOM Drivers",
    version: "3.0.1632.0",
    provider: "MediaTek Inc.",
    date: "2025-11-02",
    signature: "signed",
    inf: "usbvcom.inf",
    binding: "MediaTek USB Port",
  },
  "mtk-preloader": {
    id: "mtk-preloader",
    name: "MediaTek Preloader",
    version: "1.0.30",
    provider: "MediaTek Inc.",
    date: "2025-11-02",
    signature: "signed",
    inf: "usb2ser_Win7.inf",
    binding: "MediaTek PreLoader USB VCOM (Android)",
  },
  qualcomm: {
    id: "qualcomm",
    name: "Qualcomm HS-USB QDLoader",
    version: "2.2.6.0",
    provider: "Qualcomm Incorporated",
    date: "2024-04-18",
    signature: "signed",
    inf: "qcusbser.inf",
    binding: "Qualcomm HS-USB QDLoader 9008",
  },
  samsung: {
    id: "samsung",
    name: "Samsung USB Driver",
    version: "1.7.61.0",
    provider: "Samsung Electronics Co., Ltd.",
    date: "2024-06-20",
    signature: "signed",
    inf: "ssudbus.inf",
    binding: "Samsung Mobile USB Composite Device",
  },
  usbdk: {
    id: "usbdk",
    name: "UsbDk",
    version: "1.0.22",
    provider: "UsbDk Project",
    date: "2023-01-15",
    signature: "signed",
    inf: "usbdk.inf",
    binding: "UsbDk Device",
  },
};

export const DRIVER_ORDER: DriverId[] = [
  "adb",
  "fastboot",
  "mtk-vcom",
  "mtk-preloader",
  "qualcomm",
  "samsung",
  "usbdk",
];

export function installedDriver(id: DriverId, over: Partial<Driver> = {}): Driver {
  return { ...CATALOG[id], status: "installed", ...over, id };
}

export function missingDriver(id: DriverId): Driver {
  const base = CATALOG[id];
  return {
    ...base,
    status: "missing",
    version: "—",
    provider: "—",
    date: "—",
    signature: "na",
    binding: "Not present",
    inf: "—",
  };
}

export const HEALTHY_ENV: Environment = {
  pythonInstalled: true,
  pythonVersion: "3.12.6",
  pythonOnPath: true,
  javaInstalled: true,
  javaVersion: "17.0.12",
  platformToolsInstalled: true,
  platformToolsVersion: "36.0.0",
  platformToolsOnPath: true,
  adbResponds: true,
  fastbootResponds: true,
  isAdmin: true,
  signatureEnforcement: true,
  usbdkService: "running",
  libusbOk: true,
  os: "Windows 11 Pro 24H2",
  build: "26100.2033",
  cpu: "Intel Core i7-12700",
  ramGb: 32,
  computerName: "ADHA-BENCH-01",
};

export function healthyDrivers(): Driver[] {
  return DRIVER_ORDER.map((id) => installedDriver(id));
}

export function driverOf(station: Station, id: DriverId): Driver {
  const found = station.drivers.find((driver) => driver.id === id);
  if (!found) throw new Error(`Missing driver ${id}`);
  return found;
}
