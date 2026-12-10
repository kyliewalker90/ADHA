import { useState } from "react";
import { toast } from "sonner";
import { PageIntro } from "@/components/auditor/chrome";
import { PACKAGES, packageReady } from "@/lib/auditor/actions";
import { downloadLocalPackage, isLocalPackage, type LocalPackageId } from "@/lib/auditor/local-packages";
import { useAuditor } from "@/lib/auditor/store";

const STEPS = ["Resolving catalog", "Checking signature", "Staging package", "Installing", "Binding devices", "Verifying"];

export function Installer() {
  const station = useAuditor((state) => state.station);
  const fix = useAuditor((state) => state.fix);
  const buildLocal = useAuditor((state) => state.buildLocal);
  const localBuilds = useAuditor((state) => state.localBuilds);
  const [job, setJob] = useState<{ name: string; step: number } | null>(null);
  const [note, setNote] = useState<string | null>(null);

  async function install(name: string, fixId: string) {
    if (job) return;
    const message = fix(fixId);
    if (message === "No repair matched that issue.") {
      toast(message);
      return;
    }
    setNote(message);
    for (let step = 0; step < STEPS.length; step += 1) {
      setJob({ name, step });
      await wait(180);
    }
    setJob(null);
    toast(message);
  }

  function build(id: LocalPackageId, name: string) {
    if (job) return;
    const message = buildLocal(id);
    downloadLocalPackage(id);
    setNote(`${name}: ${message}`);
    toast(message);
  }

  return (
    <div>
      <PageIntro
        title="Installer"
        hint="Build local writes MediaTek, Qualcomm, Samsung, and UsbDk into D:\\ADHA\\driver-repository and installs them. The download is that package as a zip."
      />
      {job ? (
        <section className="panel mb-4">
          <p className="text-sm font-medium">{job.name}</p>
          <p className="mt-1 text-sm text-muted">{STEPS[job.step]}</p>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-elevated">
            <div
              className="h-full bg-fg"
              style={{ width: `${((job.step + 1) / STEPS.length) * 100}%` }}
            />
          </div>
        </section>
      ) : null}
      {note && !job ? <p className="mb-4 text-sm text-muted">{note}</p> : null}
      <div className="grid gap-3 lg:grid-cols-2">
        {PACKAGES.map((pkg) => {
          const ready = packageReady(station, pkg.id);
          const local = isLocalPackage(pkg.id);
          const built = isLocalPackage(pkg.id) ? localBuilds[pkg.id] : undefined;
          return (
            <article key={pkg.id} className="panel flex flex-col gap-3">
              <div className="flex items-start justify-between gap-3">
                <h2 className="text-base font-medium">{pkg.name}</h2>
                <span className={ready ? "pill pill-ok" : "pill pill-warn"}>{ready ? "Ready" : built ? "Local" : "Needed"}</span>
              </div>
              <p className="text-sm text-muted">{pkg.summary}</p>
              <ul className="text-sm text-muted">
                {pkg.includes.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <div className="flex flex-wrap gap-2">
                {local ? (
                  <button type="button" className="btn btn-secondary" disabled={Boolean(job)} onClick={() => build(pkg.id as LocalPackageId, pkg.name)}>
                    {built ? "Rebuild local" : "Build local"}
                  </button>
                ) : null}
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={Boolean(job) || ready}
                  onClick={() => void install(pkg.name, pkg.fixId)}
                >
                  {ready ? "Installed" : "Install"}
                </button>
              </div>
              {built ? <p className="font-mono text-xs text-subtle">{built.path}</p> : null}
            </article>
          );
        })}
      </div>
    </div>
  );
}

function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
