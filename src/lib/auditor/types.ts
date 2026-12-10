export type DriverId =
  | "adb"
  | "fastboot"
  | "mtk-vcom"
  | "mtk-preloader"
  | "qualcomm"
  | "samsung"
  | "usbdk";

export type DriverStatus = "installed" | "missing" | "outdated" | "conflict";

export type SignatureState = "signed" | "unsigned" | "invalid" | "na";

export interface Driver {
  id: DriverId;
  name: string;
  version: string;
  provider: string;
  date: string;
  signature: SignatureState;
  status: DriverStatus;
  inf: string;
  binding: string;
}

export interface ExtraInterface {
  id: string;
  name: string;
  provider: string;
  version: string;
  date: string;
  signature: Exclude<SignatureState, "na">;
  kind: "adb" | "other";
}

export type DeviceMode = "adb" | "fastboot" | "mtk-preloader" | "edl";

export interface Device {
  id: string;
  mode: DeviceMode;
  name: string;
  model: string;
  manufacturer: string;
  androidVersion: string;
  serial: string;
  bootloader: "locked" | "unlocked" | "unknown";
  vid: string;
  pid: string;
  comPort: string;
  stateLabel: string;
}

export interface Environment {
  pythonInstalled: boolean;
  pythonVersion: string;
  pythonOnPath: boolean;
  javaInstalled: boolean;
  javaVersion: string;
  platformToolsInstalled: boolean;
  platformToolsVersion: string;
  platformToolsOnPath: boolean;
  adbResponds: boolean;
  fastbootResponds: boolean;
  isAdmin: boolean;
  signatureEnforcement: boolean;
  usbdkService: "running" | "stopped" | "missing";
  libusbOk: boolean;
  os: string;
  build: string;
  cpu: string;
  ramGb: number;
  computerName: string;
}

export interface Station {
  id: string;
  label: string;
  description: string;
  drivers: Driver[];
  extraInterfaces: ExtraInterface[];
  devices: Device[];
  env: Environment;
}

export interface Conflict {
  id: string;
  severity: "critical" | "warning";
  title: string;
  detail: string;
  fixId: string;
}

export interface Factor {
  label: string;
  delta: number;
}

export interface Advice {
  id: string;
  problem: string;
  likelyCauses: string[];
  steps: string[];
  fixId?: string;
}

export interface Check {
  id: string;
  group: "Environment" | "Drivers" | "Permissions";
  label: string;
  ok: boolean;
  detail: string;
}

export interface Evaluation {
  score: number;
  label: string;
  factors: Factor[];
  conflicts: Conflict[];
  advice: Advice[];
}

export type ViewId =
  | "dashboard"
  | "devices"
  | "audit"
  | "installer"
  | "repair"
  | "mtk"
  | "adb"
  | "fastboot"
  | "reports"
  | "activity"
  | "settings";

export type LogKind = "activity" | "error" | "install";

export interface LogEntry {
  id: string;
  at: string;
  kind: LogKind;
  message: string;
}

export interface Settings {
  theme: "carbon" | "paper" | "contrast";
  autoUpdates: boolean;
  repository: string;
  backupDir: string;
}

export type ConsoleChannel = "adb" | "fastboot" | "mtk";
