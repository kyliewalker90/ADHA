import { useState } from "react";
import { format } from "date-fns";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/auditor/confirm";
import { PageIntro } from "@/components/auditor/chrome";
import { useAuditor } from "@/lib/auditor/store";
import type { LogKind, Settings } from "@/lib/auditor/types";

const THEMES: { id: Settings["theme"]; label: string; detail: string }[] = [
  { id: "carbon", label: "Carbon", detail: "Dark bench" },
  { id: "paper", label: "Paper", detail: "Light settings" },
  { id: "contrast", label: "Contrast", detail: "High contrast" },
];

export function SettingsView() {
  const settings = useAuditor((state) => state.settings);
  const updateSettings = useAuditor((state) => state.updateSettings);
  const resetStation = useAuditor((state) => state.resetStation);
  const clearLogs = useAuditor((state) => state.clearLogs);
  const [resetOpen, setResetOpen] = useState(false);

  return (
    <div className="flex flex-col gap-4">
      <PageIntro
        title="Settings"
        hint="Theme, catalog channel, and the backup folder used by MTK dump paths. The Windows project is a separate download."
      />
      <section className="panel">
        <h2 className="text-sm font-medium">Theme</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {THEMES.map((theme) => (
            <button
              key={theme.id}
              type="button"
              className={settings.theme === theme.id ? "btn btn-primary" : "btn btn-secondary"}
              onClick={() => updateSettings({ theme: theme.id })}
            >
              {theme.label}
            </button>
          ))}
        </div>
      </section>
      <section className="panel flex items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-medium">Catalog check on scan</h2>
          <p className="text-sm text-muted">Notes how many packages differ from the stable repository. Nothing is downloaded.</p>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={settings.autoUpdates}
          className={settings.autoUpdates ? "switch switch-on" : "switch"}
          onClick={() => updateSettings({ autoUpdates: !settings.autoUpdates })}
        >
          <span className="switch-knob" />
          <span className="sr-only">Catalog check</span>
        </button>
      </section>
      <section className="panel grid gap-4 sm:grid-cols-2">
        <label>
          <span className="lbl">Driver repository</span>
          <input
            className="field"
            value={settings.repository}
            onChange={(event) => updateSettings({ repository: event.target.value })}
          />
        </label>
        <label>
          <span className="lbl">Backup directory</span>
          <input
            className="field"
            value={settings.backupDir}
            onChange={(event) => updateSettings({ backupDir: event.target.value })}
          />
        </label>
      </section>
      <section className="panel">
        <h2 className="text-sm font-medium">This bench</h2>
        <p className="mt-1 text-sm text-muted">
          Profiles are simulated stations. Switching or resetting throws away repairs made in the preview. It does not touch Windows or a phone.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" className="btn btn-secondary" onClick={() => setResetOpen(true)}>
            Reset bench
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              clearLogs();
              toast("Activity log cleared");
            }}
          >
            Clear log
          </button>
        </div>
      </section>
      <section className="panel">
        <h2 className="text-sm font-medium">Desktop installers</h2>
        <p className="mt-1 text-sm text-muted">
          Windows uses the setup program. Linux uses the .deb: open it and click Install. It adds ADHA Pro to the app menu and udev rules for MediaTek, Qualcomm, Samsung, and Google phones.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <a className="btn btn-primary" href="https://github.com/kyliewalker90/ADHA/releases/download/v1.6.0/ADHAPro-Setup-1.6.0.exe">
            <Download className="size-4" aria-hidden />
            Download Windows installer
          </a>
          <a className="btn btn-primary" href="https://github.com/kyliewalker90/ADHA/releases/download/v1.6.0/adha-pro_1.6.0_amd64.deb">
            <Download className="size-4" aria-hidden />
            Download Linux .deb
          </a>
          <a className="btn btn-secondary" href="https://github.com/kyliewalker90/ADHA/releases/download/v1.6.0/ADHAPro-Windows-1.6.0.zip">
            <Download className="size-4" aria-hidden />
            Download Windows ZIP
          </a>
        </div>
      </section>
      <ConfirmDialog
        open={resetOpen}
        title="Reset this bench?"
        body="Repairs, flashed flags, and tool output for this profile go back to the original station."
        confirmLabel="Reset"
        onConfirm={() => {
          resetStation();
          setResetOpen(false);
          toast("Bench reset");
        }}
        onOpenChange={setResetOpen}
      />
    </div>
  );
}

export function Activity() {
  const logs = useAuditor((state) => state.logs);
  const [kind, setKind] = useState<LogKind | "all">("all");
  const rows = logs.filter((log) => kind === "all" || log.kind === kind);

  return (
    <div>
      <PageIntro title="Activity" hint="Activity, errors, and driver installs stay in this browser. The Windows build stores the same kinds of rows in SQLite." />
      <div className="mb-4 flex flex-wrap gap-2">
        {(["all", "activity", "install", "error"] as const).map((id) => (
          <button key={id} type="button" className={kind === id ? "btn btn-primary" : "btn btn-secondary"} onClick={() => setKind(id)}>
            {id === "all" ? "All" : id === "activity" ? "Activity" : id === "install" ? "Installs" : "Errors"}
          </button>
        ))}
      </div>
      <section className="panel">
        {rows.length === 0 ? (
          <p className="text-sm text-muted">No rows in this filter.</p>
        ) : (
          <ul className="flex flex-col">
            {rows.map((log) => (
              <li key={log.id} className="grid gap-1 border-t border-border py-3 first:border-t-0 sm:grid-cols-[160px_90px_minmax(0,1fr)] sm:items-baseline">
                <time className="font-mono text-xs text-subtle" dateTime={log.at}>
                  {format(new Date(log.at), "MMM d, HH:mm:ss")}
                </time>
                <span className="text-xs text-muted">{log.kind}</span>
                <span className="text-sm">{log.message}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
