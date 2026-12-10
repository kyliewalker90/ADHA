import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { localPackageFiles, localPackageZip } from "./local-packages.ts";

describe("local packages", () => {
  it("builds a MediaTek package with the VCOM INFs", () => {
    const files = localPackageFiles("mediatek");
    const manifest = files.find((file) => file.name === "package.json");
    assert.ok(manifest);
    const parsed = JSON.parse(manifest.text) as { source: string; infs: string[] };
    assert.equal(parsed.source, "local");
    assert.deepEqual(parsed.infs, ["usbvcom.inf", "usb2ser_Win7.inf"]);
    const preloader = files.find((file) => file.name === "usb2ser_Win7.inf");
    assert.ok(preloader?.text.includes("USB\\VID_0E8D&PID_2000"));
    assert.ok(preloader?.text.includes("MediaTek PreLoader USB VCOM (Android)"));
  });

  it("builds a Qualcomm package with the QDLoader INF", () => {
    const files = localPackageFiles("qualcomm");
    const parsed = JSON.parse(files[0].text) as { infs: string[]; version: string };
    assert.deepEqual(parsed.infs, ["qcusbser.inf"]);
    assert.equal(parsed.version, "2.2.6.0");
    const inf = files.find((file) => file.name === "qcusbser.inf");
    assert.ok(inf?.text.includes("USB\\VID_05C6&PID_9008"));
    assert.ok(inf?.text.includes("Qualcomm HS-USB QDLoader 9008"));
  });

  it("builds a Samsung package with the composite and ADB INFs", () => {
    const files = localPackageFiles("samsung");
    const parsed = JSON.parse(files[0].text) as { infs: string[] };
    assert.deepEqual(parsed.infs, ["ssudbus.inf", "ssudadb.inf"]);
    const bus = files.find((file) => file.name === "ssudbus.inf");
    const adb = files.find((file) => file.name === "ssudadb.inf");
    assert.ok(bus?.text.includes("USB\\VID_04E8&PID_685D"));
    assert.ok(bus?.text.includes("Samsung Mobile USB Composite Device"));
    assert.ok(adb?.text.includes("Samsung Android ADB Interface"));
  });

  it("lists the UsbDk MSI", () => {
    const parsed = JSON.parse(localPackageFiles("usbdk")[0].text) as { infs: string[]; version: string };
    assert.equal(parsed.version, "1.0.22");
    assert.deepEqual(parsed.infs, ["UsbDk_1.0.22_x64.msi"]);
  });

  it("writes a zip archive", () => {
    const zip = localPackageZip("mediatek");
    assert.equal(zip[0], 0x50);
    assert.equal(zip[1], 0x4b);
    assert.ok(zip.length > 100);
  });
});
