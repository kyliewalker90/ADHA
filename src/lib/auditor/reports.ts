import { FIX_LABELS } from "./actions.ts";
import { readinessChecks } from "./evaluate.ts";
import type { Evaluation, LogEntry, Settings, Station } from "./types.ts";

export interface ReportModel {
  product: string;
  generatedAt: string;
  bench: string;
  description: string;
  computer: Station["env"];
  readiness: { score: number; label: string; factors: Evaluation["factors"] };
  drivers: Station["drivers"];
  interfaces: Station["extraInterfaces"];
  devices: Station["devices"];
  conflicts: Evaluation["conflicts"];
  advice: Evaluation["advice"];
  checks: ReturnType<typeof readinessChecks>;
  recommendedFixes: { id: string; label: string }[];
  recentLogs: LogEntry[];
  settings: Pick<Settings, "backupDir" | "repository">;
}

export function buildReport(
  station: Station,
  evaluation: Evaluation,
  logs: LogEntry[],
  settings: Settings,
  generatedAt: string,
): ReportModel {
  const ids = [...new Set(evaluation.conflicts.map((conflict) => conflict.fixId))];
  return {
    product: "Android Driver Health Auditor Pro",
    generatedAt,
    bench: station.label,
    description: station.description,
    computer: station.env,
    readiness: { score: evaluation.score, label: evaluation.label, factors: evaluation.factors },
    drivers: station.drivers,
    interfaces: station.extraInterfaces,
    devices: station.devices,
    conflicts: evaluation.conflicts,
    advice: evaluation.advice,
    checks: readinessChecks(station),
    recommendedFixes: ids.map((id) => ({ id, label: FIX_LABELS[id] ?? id })),
    recentLogs: logs.slice(0, 20),
    settings: { backupDir: settings.backupDir, repository: settings.repository },
  };
}

export function reportToJson(model: ReportModel): string {
  return JSON.stringify(model, null, 2);
}

function esc(value: string): string {
  return value
    .replaceAll("&", "\u0026amp;")
    .replaceAll("<", "\u0026lt;")
    .replaceAll(">", "\u0026gt;")
    .replaceAll('"', "\u0026quot;")
    .replaceAll("'", "\u0026#39;");
}

export function reportToHtml(model: ReportModel): string {
  const rows = (cells: string[]) => `<tr>${cells.map((cell) => `<td>${esc(cell)}</td>`).join("")}</tr>`;
  const drivers = model.drivers
    .map((driver) =>
      rows([driver.name, driver.version, driver.provider, driver.date, driver.signature, driver.status, driver.binding]),
    )
    .join("");
  const conflicts = model.conflicts
    .map((conflict) => `<li><strong>${esc(conflict.title)}</strong> ${esc(conflict.detail)}</li>`)
    .join("");
  const fixes = model.recommendedFixes.map((fix) => `<li>${esc(fix.label)}</li>`).join("");
  const advice = model.advice
    .map(
      (item) =>
        `<section><h3>${esc(item.problem)}</h3><p>Likely causes</p><ul>${item.likelyCauses
          .map((cause) => `<li>${esc(cause)}</li>`)
          .join("")}</ul><p>Steps</p><ol>${item.steps.map((step) => `<li>${esc(step)}</li>`).join("")}</ol></section>`,
    )
    .join("");
  const devices = model.devices
    .map((device) =>
      rows([
        device.mode,
        device.name,
        device.model,
        device.manufacturer,
        device.androidVersion,
        device.serial,
        device.bootloader,
        device.vid,
        device.pid,
        device.comPort || "—",
      ]),
    )
    .join("");
  const pc = model.computer;
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>${esc(model.product)} report</title>
<style>
  body { font-family: "Segoe UI", sans-serif; color: #1a1d21; margin: 32px; line-height: 1.45; }
  h1 { font-size: 22px; font-weight: 600; margin: 0 0 4px; }
  h2 { font-size: 16px; margin: 28px 0 8px; }
  p, li { font-size: 14px; }
  .meta { color: #556068; font-size: 13px; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; }
  th, td { border-bottom: 1px solid #d8dce1; text-align: left; padding: 6px 8px; vertical-align: top; }
  th { color: #556068; font-weight: 600; }
</style>
</head>
<body>
  <h1>${esc(model.product)}</h1>
  <p class="meta">${esc(model.bench)} · ${esc(model.generatedAt)}</p>
  <p>${esc(model.description)}</p>
  <h2>Readiness ${model.readiness.score} · ${esc(model.readiness.label)}</h2>
  <ul>${model.readiness.factors.map((factor) => `<li>${esc(factor.label)} (${factor.delta})</li>`).join("") || "<li>No deductions.</li>"}</ul>
  <h2>PC</h2>
  <p>${esc(pc.computerName)} · ${esc(pc.os)} build ${esc(pc.build)} · ${esc(pc.cpu)} · ${pc.ramGb} GB · ${pc.isAdmin ? "Administrator" : "Standard user"}</p>
  <h2>Devices</h2>
  <table><thead><tr><th>Mode</th><th>Name</th><th>Model</th><th>OEM</th><th>Android</th><th>Serial</th><th>Bootloader</th><th>VID</th><th>PID</th><th>COM</th></tr></thead><tbody>${devices || `<tr><td colspan="10">None</td></tr>`}</tbody></table>
  <h2>Drivers</h2>
  <table><thead><tr><th>Name</th><th>Version</th><th>Provider</th><th>Date</th><th>Signature</th><th>Status</th><th>Binding</th></tr></thead><tbody>${drivers}</tbody></table>
  <h2>Conflicts</h2>
  <ul>${conflicts || "<li>None</li>"}</ul>
  <h2>Recommended fixes</h2>
  <ul>${fixes || "<li>None</li>"}</ul>
  <h2>Troubleshooting</h2>
  ${advice}
  <p class="meta">Repository ${esc(model.settings.repository)} · Backup ${esc(model.settings.backupDir)}</p>
</body>
</html>`;
}
