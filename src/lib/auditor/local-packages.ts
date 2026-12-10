export type LocalPackageId = "mediatek" | "qualcomm" | "samsung" | "usbdk";

export function isLocalPackage(id: string): id is LocalPackageId {
  return id === "mediatek" || id === "qualcomm" || id === "samsung" || id === "usbdk";
}

export interface LocalFile {
  name: string;
  text: string;
}

function portInf(options: {
  version: string;
  date: string;
  models: { key: string; label: string; ids: string[] }[];
}): string {
  const modelLines = options.models
    .flatMap((model) => model.ids.map((id) => `%${model.key}% = ${model.key}, ${id}`))
    .join("\n");
  const sections = options.models
    .map(
      (model) => `[${model.key}.NT]
Include=usbser.inf
Needs=UsbSerial_Install.NT
AddReg=${model.key}.AddReg

[${model.key}.NT.Services]
Include=usbser.inf
Needs=UsbSerial_Install.NT.Services

[${model.key}.NT.Hw]
Include=usbser.inf
Needs=UsbSerial_Install.NT.Hw
AddReg=${model.key}.AddReg

[${model.key}.AddReg]
HKR,,FriendlyName,,%${model.key}%
`,
    )
    .join("\n");
  const strings = options.models.map((model) => `${model.key}="${model.label}"`).join("\n");
  return `; Local package. Binds the hardware ID to the inbox usbser.sys driver.
[Version]
Signature="$Windows NT$"
Class=Ports
ClassGuid={4D36E978-E325-11CE-BFC1-08002BE10318}
Provider=%Provider%
DriverVer=${options.date},${options.version}
PnpLockdown=1

[Manufacturer]
%Provider%=Models,NTamd64,NTarm64

[Models.NTamd64]
${modelLines}

[Models.NTarm64]
${modelLines}

${sections}
[Strings]
Provider="ADHA Local"
${strings}
`;
}

const USBVCOM = portInf({
  version: "3.0.1632.0",
  date: "11/02/2025",
  models: [
    {
      key: "UsbPort",
      label: "MediaTek USB Port",
      ids: ["USB\\VID_0E8D&PID_0003", "USB\\VID_0E8D&PID_0023&MI_00"],
    },
  ],
});

const PRELOADER = portInf({
  version: "1.0.30.0",
  date: "11/02/2025",
  models: [
    {
      key: "Preloader",
      label: "MediaTek PreLoader USB VCOM (Android)",
      ids: ["USB\\VID_0E8D&PID_2000", "USB\\VID_0E8D&PID_2001", "USB\\VID_0E8D&PID_2007"],
    },
  ],
});

const QDLOADER = portInf({
  version: "2.2.6.0",
  date: "04/18/2024",
  models: [
    {
      key: "QDLoader",
      label: "Qualcomm HS-USB QDLoader 9008",
      ids: ["USB\\VID_05C6&PID_9008", "USB\\VID_05C6&PID_9008&MI_00"],
    },
  ],
});

function winusbInf(options: {
  version: string;
  date: string;
  models: { key: string; label: string; ids: string[] }[];
}): string {
  const modelLines = options.models
    .flatMap((model) => model.ids.map((id) => `%${model.key}% = ${model.key}, ${id}`))
    .join("\n");
  const sections = options.models
    .map(
      (model) => `[${model.key}.NT]
Include=winusb.inf
Needs=WINUSB.NT

[${model.key}.NT.Services]
Include=winusb.inf
Needs=WINUSB.NT.Services

[${model.key}.NT.HW]
Include=winusb.inf
Needs=WINUSB.NT.HW
AddReg=${model.key}.AddReg

[${model.key}.AddReg]
HKR,,FriendlyName,,%${model.key}%
`,
    )
    .join("\n");
  const strings = options.models.map((model) => `${model.key}="${model.label}"`).join("\n");
  return `; Local package. Binds the hardware ID to the inbox WinUSB driver.
[Version]
Signature="$Windows NT$"
Class=USBDevice
ClassGuid={88BAE032-5A81-49f0-BC3D-A4FF138216D6}
Provider=%Provider%
DriverVer=${options.date},${options.version}
PnpLockdown=1

[Manufacturer]
%Provider%=Models,NTamd64,NTarm64

[Models.NTamd64]
${modelLines}

[Models.NTarm64]
${modelLines}

${sections}
[Strings]
Provider="ADHA Local"
${strings}
`;
}

const SAMSUNG_BUS = winusbInf({
  version: "1.7.61.0",
  date: "06/20/2024",
  models: [
    {
      key: "Composite",
      label: "Samsung Mobile USB Composite Device",
      ids: [
        "USB\\VID_04E8&PID_685D",
        "USB\\VID_04E8&PID_6860",
        "USB\\VID_04E8&PID_6864",
        "USB\\VID_04E8&PID_6865",
      ],
    },
  ],
});

const SAMSUNG_ADB = winusbInf({
  version: "1.7.61.0",
  date: "06/20/2024",
  models: [
    {
      key: "Adb",
      label: "Samsung Android ADB Interface",
      ids: ["USB\\VID_04E8&PID_6860&MI_03", "USB\\VID_04E8&PID_685D&MI_02", "USB\\VID_04E8&PID_6860&MI_02"],
    },
  ],
});

const INF_TEXT: Record<LocalPackageId, Record<string, string>> = {
  mediatek: {
    "usbvcom.inf": USBVCOM,
    "usb2ser_Win7.inf": PRELOADER,
  },
  qualcomm: {
    "qcusbser.inf": QDLOADER,
  },
  samsung: {
    "ssudbus.inf": SAMSUNG_BUS,
    "ssudadb.inf": SAMSUNG_ADB,
  },
  usbdk: {},
};

interface Spec {
  title: string;
  version: string;
  note: string;
  files?: string[];
}

const SPECS: Record<LocalPackageId, Spec> = {
  mediatek: {
    title: "MediaTek package",
    version: "3.0.1632.0",
    note: "usbvcom.inf and usb2ser_Win7.inf. VID 0E8D binds to inbox usbser.sys.",
  },
  qualcomm: {
    title: "Qualcomm package",
    version: "2.2.6.0",
    note: "qcusbser.inf. VID 05C6 PID 9008 binds to inbox usbser.sys.",
  },
  samsung: {
    title: "Samsung package",
    version: "1.7.61.0",
    note: "ssudbus.inf and ssudadb.inf. VID 04E8 binds to inbox WinUSB. Odin still prefers Samsung's signed bus driver if this binding is not enough.",
  },
  usbdk: {
    title: "UsbDk package",
    version: "1.0.22",
    note: "UsbDk Runtime Library 1.0.22, Apache-2.0, daynix. The Windows project ships UsbDk_1.0.22_x64.msi. Install runs msiexec /i UsbDk_1.0.22_x64.msi /qn /norestart.",
    files: ["UsbDk_1.0.22_x64.msi"],
  },
};

export function localPackageFiles(id: LocalPackageId): LocalFile[] {
  const spec = SPECS[id];
  const infs = INF_TEXT[id];
  const manifest = {
    id,
    name: spec.title,
    version: spec.version,
    source: "local",
    infs: spec.files ?? Object.keys(infs),
    note: spec.note,
  };
  return [
    { name: "package.json", text: `${JSON.stringify(manifest, null, 2)}\n` },
    {
      name: "README.txt",
      text: [
        `${spec.title} ${spec.version}`,
        "Source: local",
        spec.note,
        "",
      ].join("\n"),
    },
    ...Object.entries(infs).map(([name, text]) => ({ name, text })),
  ];
}

export function localPackagePath(id: LocalPackageId): string {
  return `D:\\ADHA\\driver-repository\\${id}`;
}

export function localPackageZip(id: LocalPackageId): Uint8Array {
  return zipStored(localPackageFiles(id).map((file) => ({ name: `${id}/${file.name}`, data: encode(file.text) })));
}

export function downloadLocalPackage(id: LocalPackageId): void {
  const bytes = localPackageZip(id);
  const blob = new Blob([Uint8Array.from(bytes)], { type: "application/zip" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `adha-${id}-local.zip`;
  link.click();
  URL.revokeObjectURL(url);
}

function encode(text: string): Uint8Array {
  return new TextEncoder().encode(text);
}

function zipStored(files: { name: string; data: Uint8Array }[]): Uint8Array {
  const locals: Uint8Array[] = [];
  const centrals: Uint8Array[] = [];
  let offset = 0;
  for (const file of files) {
    const name = encode(file.name);
    const crc = crc32(file.data);
    const local = new Uint8Array(30 + name.length + file.data.length);
    const view = new DataView(local.buffer);
    view.setUint32(0, 0x04034b50, true);
    view.setUint16(4, 20, true);
    view.setUint16(8, 0, true);
    view.setUint32(14, crc, true);
    view.setUint32(18, file.data.length, true);
    view.setUint32(22, file.data.length, true);
    view.setUint16(26, name.length, true);
    local.set(name, 30);
    local.set(file.data, 30 + name.length);
    locals.push(local);
    const central = new Uint8Array(46 + name.length);
    const centralView = new DataView(central.buffer);
    centralView.setUint32(0, 0x02014b50, true);
    centralView.setUint16(4, 20, true);
    centralView.setUint16(6, 20, true);
    centralView.setUint32(16, crc, true);
    centralView.setUint32(20, file.data.length, true);
    centralView.setUint32(24, file.data.length, true);
    centralView.setUint16(28, name.length, true);
    centralView.setUint32(42, offset, true);
    central.set(name, 46);
    centrals.push(central);
    offset += local.length;
  }
  const centralSize = centrals.reduce((sum, part) => sum + part.length, 0);
  const end = new Uint8Array(22);
  const endView = new DataView(end.buffer);
  endView.setUint32(0, 0x06054b50, true);
  endView.setUint16(8, files.length, true);
  endView.setUint16(10, files.length, true);
  endView.setUint32(12, centralSize, true);
  endView.setUint32(16, offset, true);
  const total = offset + centralSize + end.length;
  const out = new Uint8Array(total);
  let cursor = 0;
  for (const part of [...locals, ...centrals, end]) {
    out.set(part, cursor);
    cursor += part.length;
  }
  return out;
}

const CRC_TABLE = new Uint32Array(256);
for (let index = 0; index < 256; index += 1) {
  let value = index;
  for (let bit = 0; bit < 8; bit += 1) value = value & 1 ? 0xedb88320 ^ (value >>> 1) : value >>> 1;
  CRC_TABLE[index] = value >>> 0;
}

function crc32(data: Uint8Array): number {
  let crc = 0xffffffff;
  for (const byte of data) crc = CRC_TABLE[(crc ^ byte) & 0xff] ^ (crc >>> 8);
  return (crc ^ 0xffffffff) >>> 0;
}
