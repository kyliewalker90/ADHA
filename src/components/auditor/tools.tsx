import { useEffect, useRef, useState } from "react";
import { ConfirmDialog } from "@/components/auditor/confirm";
import { ConsolePane, PageIntro } from "@/components/auditor/chrome";
import {
  executeAdb,
  executeFastboot,
  executeMtk,
  type AdbAction,
  type CommandResult,
  type FastbootAction,
} from "@/lib/auditor/commands";
import { mtkReadiness, mtkReady } from "@/lib/auditor/evaluate";
import { useAuditor } from "@/lib/auditor/store";
import type { ConsoleChannel } from "@/lib/auditor/types";

interface Pending {
  title: string;
  body: string;
  confirmLabel: string;
  run: () => void;
}

export function MtkToolkit() {
  const station = useAuditor((state) => state.station);
  const backupDir = useAuditor((state) => state.settings.backupDir);
  const lines = useAuditor((state) => state.consoles.mtk);
  const ready = mtkReady(station);
  const checks = mtkReadiness(station);
  const device = station.devices.find((item) => item.mode === "mtk-preloader");

  const play = usePlayer("mtk");

  return (
    <div className="flex flex-col gap-4">
      <PageIntro
        title="MTK toolkit"
        hint="Detect, read, dump, unlock, and backup run only when Python, PATH, UsbDk, both MediaTek drivers, and libusb are clear."
      />
      <section className="panel">
        <h2 className="text-sm font-medium">Readiness</h2>
        <ul className="mt-3 grid gap-2 sm:grid-cols-2">
          {checks.map((check) => (
            <li key={check.id} className="flex items-start gap-2 text-sm">
              <span className={check.ok ? "tone-ok check-dot mt-1.5" : "tone-bad check-dot mt-1.5"} aria-hidden />
              <span>
                <span className="block">{check.label}</span>
                <span className="block text-xs text-muted">{check.detail}</span>
              </span>
            </li>
          ))}
        </ul>
        {!ready ? (
          <p className="mt-3 text-sm text-muted">Actions stay off until every indicator is clear. Install the MediaTek package. It repairs the preloader, UsbDk, and Python PATH together.</p>
        ) : null}
      </section>
      <ActionGrid
        disabled={!ready || play.busy}
        actions={[
          ["Detect device", () => play.run(executeMtk(useAuditor.getState().station, "detect", backupDir))],
          ["Read device info", () => play.run(executeMtk(useAuditor.getState().station, "info", backupDir))],
          [
            "Dump partitions",
            () =>
              play.ask({
                title: "Dump partitions?",
                body: `The bench lists the partition map for ${device?.name ?? "the device"} under ${backupDir}. No firmware is written.`,
                confirmLabel: "Dump",
                run: () => play.run(executeMtk(useAuditor.getState().station, "dump", backupDir)),
              }),
          ],
          [
            "Unlock bootloader",
            () =>
              play.ask({
                title: "Unlock the MediaTek bootloader?",
                body: "On a real device this can wipe user data and blow a fuse policy. The bench only flips the simulated lock flag after you confirm.",
                confirmLabel: "Unlock",
                run: () => play.run(executeMtk(useAuditor.getState().station, "unlock", backupDir)),
              }),
          ],
          [
            "Backup firmware",
            () =>
              play.ask({
                title: "Back up firmware?",
                body: `Partition names are listed under ${backupDir}. The bench does not copy images.`,
                confirmLabel: "Back up",
                run: () => play.run(executeMtk(useAuditor.getState().station, "backup", backupDir)),
              }),
          ],
        ]}
      />
      <ConsolePane lines={lines} onClear={play.clear} />
      <ConfirmDialog
        open={play.pending !== null}
        title={play.pending?.title ?? ""}
        body={play.pending?.body ?? ""}
        confirmLabel={play.pending?.confirmLabel ?? "Continue"}
        onConfirm={() => play.confirm()}
        onOpenChange={(next) => {
          if (!next) play.setPending(null);
        }}
      />
    </div>
  );
}

export function AdbToolkit() {
  const lines = useAuditor((state) => state.consoles.adb);
  const play = usePlayer("adb");
  const device = useAuditor((state) => state.station.devices.find((item) => item.mode === "adb"));

  const run = (action: AdbAction) => play.run(executeAdb(useAuditor.getState().station, action));

  return (
    <div className="flex flex-col gap-4">
      <PageIntro
        title="ADB"
        hint={device ? `${device.name} · ${device.serial} · ${device.stateLabel}` : "No device is in Android mode on this bench."}
      />
      <ActionGrid
        disabled={play.busy}
        actions={[
          ["Start ADB", () => run("start")],
          ["Kill server", () => run("kill")],
          ["Reconnect", () => run("reconnect")],
          ["Reboot system", () => run("reboot")],
          ["Reboot recovery", () => run("recovery")],
          ["Reboot bootloader", () => run("bootloader")],
        ]}
      />
      <ConsolePane lines={lines} onClear={play.clear} />
    </div>
  );
}

export function FastbootToolkit() {
  const lines = useAuditor((state) => state.consoles.fastboot);
  const device = useAuditor((state) => state.station.devices.find((item) => item.mode === "fastboot"));
  const play = usePlayer("fastboot");
  const [partition, setPartition] = useState("boot");
  const [image, setImage] = useState("D:\\ADHA\\images\\boot.img");

  const run = (action: FastbootAction, args?: { partition?: string; image?: string }) =>
    play.run(executeFastboot(useAuditor.getState().station, action, args));

  return (
    <div className="flex flex-col gap-4">
      <PageIntro
        title="Fastboot"
        hint={
          device
            ? `${device.name} · ${device.serial} · bootloader ${device.bootloader}`
            : "No device is in the bootloader. Reboot one from ADB first."
        }
      />
      <section className="panel grid gap-3 sm:grid-cols-2">
        <label>
          <span className="lbl">Partition</span>
          <select className="field" value={partition} onChange={(event) => setPartition(event.target.value)}>
            {["boot", "recovery", "vbmeta", "dtbo", "vendor_boot", "super"].map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="lbl">Image path</span>
          <input className="field" value={image} onChange={(event) => setImage(event.target.value)} />
        </label>
      </section>
      <ActionGrid
        disabled={play.busy}
        actions={[
          ["Get device info", () => run("info")],
          [
            "Unlock bootloader",
            () =>
              play.ask({
                title: "Unlock bootloader?",
                body: `On a real ${device?.name ?? "device"} this erases user data. The bench only changes the simulated lock flag for ${device?.serial ?? "the current device"}.`,
                confirmLabel: "Unlock",
                run: () => run("unlock"),
              }),
          ],
          [
            "Flash image",
            () =>
              play.ask({
                title: `Flash ${partition}?`,
                body: `The command would write ${image || "(no path)"} to ${partition}. The bench records it and does not open the file. A locked bootloader is rejected.`,
                confirmLabel: "Flash",
                run: () => run("flash", { partition, image }),
              }),
          ],
          [
            "Flash recovery",
            () =>
              play.ask({
                title: "Flash recovery?",
                body: `This targets the recovery partition with ${image || "(no path)"}. Simulated only.`,
                confirmLabel: "Flash recovery",
                run: () => run("recovery", { image }),
              }),
          ],
          ["Reboot device", () => run("reboot")],
        ]}
      />
      <ConsolePane lines={lines} onClear={play.clear} />
      <ConfirmDialog
        open={play.pending !== null}
        title={play.pending?.title ?? ""}
        body={play.pending?.body ?? ""}
        confirmLabel={play.pending?.confirmLabel ?? "Continue"}
        onConfirm={() => play.confirm()}
        onOpenChange={(next) => {
          if (!next) play.setPending(null);
        }}
      />
    </div>
  );
}

function ActionGrid({
  actions,
  disabled,
}: {
  actions: [string, () => void][];
  disabled: boolean;
}) {
  return (
    <div className="flex flex-wrap gap-2">
      {actions.map(([label, run]) => (
        <button key={label} type="button" className="btn btn-secondary" disabled={disabled} onClick={run}>
          {label}
        </button>
      ))}
    </div>
  );
}

function usePlayer(channel: ConsoleChannel) {
  const pushConsole = useAuditor((state) => state.pushConsole);
  const clearConsole = useAuditor((state) => state.clearConsole);
  const applyResult = useAuditor((state) => state.applyResult);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<Pending | null>(null);
  const jobRef = useRef<Pending | null>(null);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  async function run(result: CommandResult) {
    setBusy(true);
    for (const line of result.lines) {
      pushConsole(channel, line);
      await wait(70);
      if (!alive.current) break;
    }
    applyResult({ station: result.station, log: result.log, kind: result.kind });
    if (alive.current) setBusy(false);
  }

  return {
    busy,
    pending,
    setPending,
    run,
    clear: () => clearConsole(channel),
    ask: (next: Pending) => {
      jobRef.current = next;
      setPending(next);
    },
    confirm: () => {
      const job = jobRef.current;
      jobRef.current = null;
      setPending(null);
      job?.run();
    },
  };
}

function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
