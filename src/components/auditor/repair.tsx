import { useState } from "react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/auditor/confirm";
import { PageIntro } from "@/components/auditor/chrome";
import { evaluate } from "@/lib/auditor/evaluate";
import { useAuditor } from "@/lib/auditor/store";

export function Repair() {
  const station = useAuditor((state) => state.station);
  const fix = useAuditor((state) => state.fix);
  const fixAll = useAuditor((state) => state.fixAll);
  const [open, setOpen] = useState(false);
  const result = evaluate(station);
  const env = station.env;

  return (
    <div>
      <PageIntro
        title="Repair"
        hint="Each warning has a fix. Path repairs add Python, ADB, and Fastboot. Service repair starts UsbDk. Nothing here talks to a real phone."
      />
      <div className="mb-4 flex flex-wrap gap-2">
        <button type="button" className="btn btn-primary" onClick={() => setOpen(true)} disabled={result.conflicts.length === 0}>
          Fix all
        </button>
      </div>
      <div className="flex flex-col gap-3">
        {result.conflicts.length === 0 ? (
          <section className="panel">
            <p className="text-sm text-muted">No conflicts on this bench.</p>
          </section>
        ) : (
          result.conflicts.map((conflict) => (
            <article key={conflict.id} className="panel">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-medium uppercase tracking-wide text-subtle">
                    {conflict.severity === "critical" ? "Critical" : "Warning"}
                  </p>
                  <h2 className="mt-1 text-sm font-medium">{conflict.title}</h2>
                  <p className="mt-1 text-sm text-muted">{conflict.detail}</p>
                </div>
                <button type="button" className="btn btn-secondary" onClick={() => toast(fix(conflict.fixId))}>
                  Fix
                </button>
              </div>
            </article>
          ))
        )}
      </div>

      <section className="panel mt-4">
        <h2 className="text-sm font-medium">PATH and services</h2>
        <ul className="mt-3 flex flex-col gap-3">
          <PathRow
            label="Python"
            ok={env.pythonInstalled && env.pythonOnPath}
            detail={env.pythonInstalled ? env.pythonVersion || "Installed" : "Missing"}
            action={env.pythonInstalled ? "Add to PATH" : "Install Python"}
            onFix={() => toast(fix(env.pythonInstalled ? "fix-python-path" : "fix-python-install"))}
          />
          <PathRow
            label="ADB"
            ok={env.platformToolsInstalled && env.platformToolsOnPath && env.adbResponds}
            detail={env.platformToolsInstalled ? env.platformToolsVersion : "platform-tools missing"}
            action="Repair PATH"
            onFix={() => toast(fix("fix-platform-tools"))}
          />
          <PathRow
            label="Fastboot"
            ok={env.platformToolsInstalled && env.platformToolsOnPath && env.fastbootResponds}
            detail={env.fastbootResponds ? "Responds" : "No response"}
            action="Repair PATH"
            onFix={() => toast(fix("fix-platform-tools"))}
          />
          <PathRow
            label="UsbDk service"
            ok={env.usbdkService === "running"}
            detail={env.usbdkService}
            action={env.usbdkService === "missing" ? "Install UsbDk" : "Start service"}
            onFix={() => toast(fix(env.usbdkService === "missing" ? "fix-usbdk" : "fix-usbdk-service"))}
          />
        </ul>
      </section>

      <ConfirmDialog
        open={open}
        title="Apply every recommended repair?"
        body="This rebinds drivers and repairs PATH on the simulated bench. It does not change a real Windows PC."
        confirmLabel="Repair bench"
        onConfirm={() => {
          toast(fixAll());
          setOpen(false);
        }}
        onOpenChange={setOpen}
      />
    </div>
  );
}

function PathRow({
  label,
  ok,
  detail,
  action,
  onFix,
}: {
  label: string;
  ok: boolean;
  detail: string;
  action: string;
  onFix: () => void;
}) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3 first:border-t-0 first:pt-0">
      <div>
        <p className="text-sm font-medium">{label}</p>
        <p className="text-xs text-muted">
          {ok ? "OK" : "Needs repair"} · {detail}
        </p>
      </div>
      <button type="button" className="btn btn-secondary" disabled={ok} onClick={onFix}>
        {ok ? "OK" : action}
      </button>
    </li>
  );
}
