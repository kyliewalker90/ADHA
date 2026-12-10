import { format } from "date-fns";
import { toast } from "sonner";
import { ScoreRing, StatusPill } from "@/components/auditor/chrome";
import { evaluate, readinessChecks } from "@/lib/auditor/evaluate";
import { useAuditor } from "@/lib/auditor/store";
import type { Station } from "@/lib/auditor/types";

export function Dashboard() {
  const station = useAuditor((state) => state.station);
  const lastScan = useAuditor((state) => state.lastScan);
  const fix = useAuditor((state) => state.fix);
  const result = evaluate(station);
  const checks = readinessChecks(station);
  const device = station.devices[0];
  const tone = result.score >= 90 ? "tone-ok" : result.score >= 50 ? "tone-warn" : "tone-bad";

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-4 lg:grid-cols-[240px_minmax(0,1fr)]">
        <section className="panel flex flex-col items-center text-center">
          <ScoreRing score={result.score} />
          <p className={`mt-3 text-base font-medium ${tone}`}>{result.label}</p>
          <p className="mt-1 text-xs text-muted">90 flash ready · 75 minor · 50 driver problems</p>
          <p className="mt-3 text-xs text-subtle">
            {lastScan ? `Scanned ${format(new Date(lastScan), "MMM d, HH:mm:ss")}` : "Not scanned yet"}
          </p>
        </section>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {station.drivers.map((driver) => (
            <article key={driver.id} className="panel flex flex-col gap-2">
              <div className="flex items-start justify-between gap-2">
                <h2 className="text-sm font-medium">{driver.name}</h2>
                <StatusPill status={driver.status} />
              </div>
              <p className="text-xs text-muted">
                {driver.version} · {driver.provider}
              </p>
              <p className="text-xs text-subtle">{driver.binding}</p>
              {driver.id === "mtk-vcom" || driver.id === "mtk-preloader" ? (
                vcomReady(station) ? null : (
                  <button type="button" className="btn btn-secondary mt-1" onClick={() => toast(fix("install-vcom"))}>
                    Install VCOM
                  </button>
                )
              ) : null}
            </article>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="panel">
          <h2 className="text-sm font-medium">Connected device</h2>
          {device ? (
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              <div>
                <dt className="text-xs text-muted">Name</dt>
                <dd>{device.name}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Mode</dt>
                <dd className="capitalize">{device.mode}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Serial</dt>
                <dd className="font-mono text-xs">{device.serial}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">VID / PID</dt>
                <dd className="font-mono text-xs">
                  {device.vid}:{device.pid}
                  {device.comPort ? ` · ${device.comPort}` : ""}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="mt-3 text-sm text-muted">No handset on the bus.</p>
          )}
          <p className="mt-4 text-xs text-subtle">
            {station.env.computerName} · {station.env.os} · {station.env.cpu} · {station.env.ramGb} GB
            {station.env.isAdmin ? " · Administrator" : " · Standard user"}
          </p>
        </section>
        <section className="panel">
          <h2 className="text-sm font-medium">Conflicts</h2>
          {result.conflicts.length === 0 ? (
            <p className="mt-3 text-sm text-muted">No conflicts on this bench.</p>
          ) : (
            <ul className="mt-3 flex flex-col gap-3">
              {result.conflicts.slice(0, 4).map((conflict) => (
                <li key={conflict.id} className="flex flex-col gap-2 border-t border-border pt-3 first:border-t-0 first:pt-0">
                  <p className="text-sm">{conflict.title}</p>
                  <div>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => toast(fix(conflict.fixId))}
                    >
                      Fix
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="panel">
        <h2 className="text-sm font-medium">Troubleshooting</h2>
        <div className="mt-3 grid gap-4 lg:grid-cols-2">
          {result.advice.slice(0, 2).map((item) => (
            <article key={item.id}>
              <h3 className="text-sm font-medium">{item.problem}</h3>
              <ul className="mt-2 list-disc pl-4 text-sm text-muted">
                {item.likelyCauses.slice(0, 3).map((cause) => (
                  <li key={cause}>{cause}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2 className="text-sm font-medium">Readiness</h2>
        <ul className="mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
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
        {result.factors.length > 0 ? (
          <details className="mt-4 text-sm">
            <summary className="cursor-pointer text-muted">Score deductions</summary>
            <ul className="mt-2 font-mono text-xs text-muted">
              {result.factors.map((factor) => (
                <li key={factor.label}>
                  {factor.delta} · {factor.label}
                </li>
              ))}
            </ul>
          </details>
        ) : null}
      </section>
    </div>
  );
}

function vcomReady(station: Station): boolean {
  return station.drivers
    .filter((driver) => driver.id === "mtk-vcom" || driver.id === "mtk-preloader")
    .every((driver) => driver.status === "installed" && driver.signature === "signed");
}
