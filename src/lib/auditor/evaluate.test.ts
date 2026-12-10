import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { applyFix } from "./actions.ts";
import { executeAdb, executeFastboot } from "./commands.ts";
import { evaluate, mtkReady } from "./evaluate.ts";
import { createScenario } from "./scenarios.ts";

describe("station score", () => {
  it("scores the Pixel bench as flash ready", () => {
    const result = evaluate(createScenario("pixel-ready"));
    assert.equal(result.score, 95);
    assert.equal(result.label, "Flash Ready");
  });

  it("scores the shop fastboot bench as minor issues", () => {
    const result = evaluate(createScenario("shop-fastboot"));
    assert.equal(result.score, 80);
    assert.equal(result.label, "Minor Issues");
  });

  it("flags duplicate ADB interfaces on the Galaxy bench", () => {
    const result = evaluate(createScenario("galaxy-adb"));
    assert.equal(result.score, 62);
    assert.equal(result.label, "Driver Problems");
    assert.ok(
      result.conflicts.some(
        (conflict) => conflict.title === "Multiple ADB interfaces detected. Flashing issues may occur.",
      ),
    );
  });

  it("flags a generic Microsoft binding on the Redmi preloader", () => {
    const station = createScenario("redmi-preloader");
    const result = evaluate(station);
    assert.equal(result.score, 59);
    assert.equal(result.label, "Driver Problems");
    assert.ok(
      result.conflicts.some(
        (conflict) =>
          conflict.title ===
          "MediaTek Preloader device is currently assigned to a generic Microsoft USB driver.",
      ),
    );
    assert.ok(result.advice.some((item) => item.problem === "MTKClient cannot detect device."));
    const fixed = applyFix(station, "fix-preloader");
    assert.ok(fixed);
    const after = evaluate(fixed.station);
    assert.equal(after.conflicts.some((conflict) => conflict.id === "mtk-generic"), false);
    assert.ok(after.score > result.score);
  });

  it("installs MTK VCOM drivers and rebinds the preloader port", () => {
    const station = createScenario("redmi-preloader");
    const fixed = applyFix(station, "install-vcom");
    assert.ok(fixed);
    const pre = fixed.station.drivers.find((driver) => driver.id === "mtk-preloader");
    const vcom = fixed.station.drivers.find((driver) => driver.id === "mtk-vcom");
    assert.equal(pre?.status, "installed");
    assert.equal(pre?.binding, "MediaTek PreLoader USB VCOM (Android)");
    assert.equal(vcom?.name, "MTK VCOM Drivers");
    assert.equal(vcom?.status, "installed");
    assert.equal(evaluate(fixed.station).conflicts.some((conflict) => conflict.id === "mtk-generic"), false);
    assert.equal(mtkReady(fixed.station), false);
  });

  it("installs the MediaTek package as a working MTKClient stack", () => {
    const station = createScenario("redmi-preloader");
    assert.equal(mtkReady(station), false);
    const fixed = applyFix(station, "install-mediatek");
    assert.ok(fixed);
    assert.equal(mtkReady(fixed.station), true);
    assert.equal(fixed.station.env.pythonOnPath, true);
    assert.equal(fixed.station.drivers.find((driver) => driver.id === "mtk-preloader")?.status, "installed");
  });

  it("clears stacked ADB interfaces when platform-tools is installed", () => {
    const station = createScenario("galaxy-adb");
    const fixed = applyFix(station, "install-platform-tools");
    assert.ok(fixed);
    assert.equal(
      fixed.station.extraInterfaces.some((item) => item.kind === "adb"),
      false,
    );
    assert.equal(evaluate(fixed.station).conflicts.some((conflict) => conflict.id === "multi-adb"), false);
  });

  it("scores the EDL bench as a serious conflict", () => {
    const result = evaluate(createScenario("nothing-edl"));
    assert.equal(result.score, 24);
    assert.equal(result.label, "Serious Conflicts");
    assert.ok(result.conflicts.some((conflict) => conflict.id === "edl-qdloader"));
  });
});

describe("commands", () => {
  it("refuses ADB when platform-tools is missing", () => {
    const result = executeAdb(createScenario("nothing-edl"), "start");
    assert.equal(result.ok, false);
    assert.match(result.lines.join("\n"), /not recognized/);
  });

  it("moves an ADB handset into fastboot", () => {
    const result = executeAdb(createScenario("pixel-ready"), "bootloader");
    assert.equal(result.ok, true);
    assert.equal(result.station.devices[0]?.mode, "fastboot");
  });

  it("refuses a locked fastboot flash", () => {
    const result = executeFastboot(createScenario("shop-fastboot"), "flash", {
      partition: "boot",
      image: "D:\\ADHA\\images\\boot.img",
    });
    assert.equal(result.ok, false);
    assert.match(result.lines.join("\n"), /locked state/);
  });
});
