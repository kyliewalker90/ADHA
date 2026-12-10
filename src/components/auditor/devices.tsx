import { PageIntro } from "@/components/auditor/chrome";
import { useAuditor } from "@/lib/auditor/store";

const MODE: Record<string, string> = {
  adb: "Android normal mode",
  fastboot: "Fastboot",
  "mtk-preloader": "MediaTek preloader",
  edl: "Qualcomm EDL (QDLoader 9008)",
};

export function Devices({ onScan }: { onScan: () => void }) {
  const devices = useAuditor((state) => state.station.devices);
  return (
    <div>
      <PageIntro
        title="Devices"
        hint="ADB, Fastboot, MediaTek preloader, and Qualcomm EDL are matched from USB VID/PID and the tool that answers."
      />
      <div className="mb-4">
        <button type="button" className="btn btn-primary" onClick={onScan}>
          Scan USB
        </button>
      </div>
      {devices.length === 0 ? (
        <section className="panel">
          <p className="text-sm text-muted">No Android, preloader, or QDLoader device is on the bus.</p>
        </section>
      ) : (
        <div className="grid gap-4">
          {devices.map((device) => (
            <article key={device.id} className="panel">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-medium">{device.name}</h2>
                  <p className="text-sm text-muted">{MODE[device.mode] ?? device.mode}</p>
                </div>
                <span className="pill">{device.stateLabel || device.mode}</span>
              </div>
              <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-sm">
                <Field label="Model" value={device.model} />
                <Field label="Manufacturer" value={device.manufacturer} />
                <Field label="Android" value={device.androidVersion} />
                <Field label="Serial" value={device.serial} mono />
                <Field label="Bootloader" value={device.bootloader} />
                <Field label="VID / PID" value={`${device.vid}:${device.pid}`} mono />
                <Field label="COM port" value={device.comPort || "—"} mono />
              </dl>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

function Field({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <dt className="text-xs text-muted">{label}</dt>
      <dd className={mono ? "font-mono text-xs" : undefined}>{value}</dd>
    </div>
  );
}
