import { format } from "date-fns";
import { Download, Printer } from "lucide-react";
import { PageIntro } from "@/components/auditor/chrome";
import { evaluate } from "@/lib/auditor/evaluate";
import { buildReport, reportToHtml, reportToJson } from "@/lib/auditor/reports";
import { useAuditor } from "@/lib/auditor/store";

export function Reports() {
  const station = useAuditor((state) => state.station);
  const logs = useAuditor((state) => state.logs);
  const settings = useAuditor((state) => state.settings);
  const evaluation = evaluate(station);
  const generatedAt = format(new Date(), "yyyy-MM-dd HH:mm:ss");
  const model = buildReport(station, evaluation, logs, settings, generatedAt);

  function save(kind: "json" | "html") {
    const stamp = format(new Date(), "yyyyMMdd-HHmmss");
    if (kind === "json") {
      download(`adha-report-${stamp}.json`, reportToJson(model), "application/json");
      return;
    }
    download(`adha-report-${stamp}.html`, reportToHtml(model), "text/html");
  }

  return (
    <div>
      <div className="no-print">
        <PageIntro
          title="Reports"
          hint="JSON and HTML download immediately. Print saves a PDF from the browser dialog. The report includes the PC, drivers, devices, conflicts, and recommended fixes."
        />
        <div className="mb-4 flex flex-wrap gap-2">
          <button type="button" className="btn btn-primary" onClick={() => save("json")}>
            <Download className="size-4" aria-hidden />
            JSON
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => save("html")}>
            <Download className="size-4" aria-hidden />
            HTML
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => window.print()}>
            <Printer className="size-4" aria-hidden />
            Print / PDF
          </button>
        </div>
      </div>
      <article className="panel" id="report-sheet">
        <h2 className="text-lg font-medium">Android Driver Health Auditor Pro</h2>
        <p className="mt-1 text-sm text-muted">
          {model.bench} · {model.generatedAt}
        </p>
        <p className="mt-3 text-sm">{model.description}</p>
        <p className="mt-4 text-base font-medium">
          Readiness {model.readiness.score} · {model.readiness.label}
        </p>
        <p className="mt-2 text-sm text-muted">
          {model.computer.computerName} · {model.computer.os} · {model.computer.cpu} · {model.computer.ramGb} GB ·{" "}
          {model.computer.isAdmin ? "Administrator" : "Standard user"}
        </p>
        <h3 className="mt-5 text-sm font-medium">Devices</h3>
        {model.devices.length === 0 ? (
          <p className="mt-2 text-sm text-muted">None on the bus.</p>
        ) : (
          <ul className="mt-2 text-sm">
            {model.devices.map((device) => (
              <li key={device.id}>
                {device.name} · {device.mode} · {device.serial} · {device.vid}:{device.pid}
                {device.comPort ? ` · ${device.comPort}` : ""} · bootloader {device.bootloader}
              </li>
            ))}
          </ul>
        )}
        <h3 className="mt-5 text-sm font-medium">Drivers</h3>
        <ul className="mt-2 text-sm">
          {model.drivers.map((driver) => (
            <li key={driver.id}>
              {driver.name} · {driver.status} · {driver.version} · {driver.provider} · {driver.signature} · {driver.binding}
            </li>
          ))}
        </ul>
        <h3 className="mt-5 text-sm font-medium">Conflicts</h3>
        {model.conflicts.length === 0 ? (
          <p className="mt-2 text-sm text-muted">None.</p>
        ) : (
          <ul className="mt-2 list-disc pl-4 text-sm">
            {model.conflicts.map((conflict) => (
              <li key={conflict.id}>{conflict.title}</li>
            ))}
          </ul>
        )}
        <h3 className="mt-5 text-sm font-medium">Recommended fixes</h3>
        {model.recommendedFixes.length === 0 ? (
          <p className="mt-2 text-sm text-muted">None.</p>
        ) : (
          <ul className="mt-2 list-disc pl-4 text-sm">
            {model.recommendedFixes.map((fix) => (
              <li key={fix.id}>{fix.label}</li>
            ))}
          </ul>
        )}
        <h3 className="mt-5 text-sm font-medium">Troubleshooting</h3>
        <div className="mt-2 flex flex-col gap-3">
          {model.advice.map((item) => (
            <section key={item.id}>
              <p className="text-sm font-medium">{item.problem}</p>
              <ol className="mt-1 list-decimal pl-4 text-sm text-muted">
                {item.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            </section>
          ))}
        </div>
      </article>
    </div>
  );
}

function download(filename: string, content: string, type: string) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
