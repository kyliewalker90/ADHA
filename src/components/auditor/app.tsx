import { useEffect, useState } from "react";
import { Menu } from "lucide-react";
import { toast, Toaster } from "sonner";
import { Audit } from "@/components/auditor/audit";
import { BrandMark, NavList, VIEWS } from "@/components/auditor/chrome";
import { Dashboard } from "@/components/auditor/dashboard";
import { Devices } from "@/components/auditor/devices";
import { Installer } from "@/components/auditor/installer";
import { Repair } from "@/components/auditor/repair";
import { Reports } from "@/components/auditor/reports-view";
import { Activity, SettingsView } from "@/components/auditor/settings-view";
import { AdbToolkit, FastbootToolkit, MtkToolkit } from "@/components/auditor/tools";
import { SCENARIO_LIST } from "@/lib/auditor/scenarios";
import { useAuditor } from "@/lib/auditor/store";
import type { ViewId } from "@/lib/auditor/types";

const STAGES = [
  "Win32_PnPEntity",
  "pnputil /enum-drivers",
  "driverquery /v",
  "adb devices",
  "fastboot devices",
  "USB VID/PID",
  "PATH, services, elevation",
];

export function AuditorApp() {
  const view = useAuditor((state) => state.view);
  const setView = useAuditor((state) => state.setView);
  const scenarioId = useAuditor((state) => state.scenarioId);
  const selectScenario = useAuditor((state) => state.selectScenario);
  const settings = useAuditor((state) => state.settings);
  const recordScan = useAuditor((state) => state.recordScan);
  const station = useAuditor((state) => state.station);
  const [navOpen, setNavOpen] = useState(false);
  const [stage, setStage] = useState(-1);

  const safeView: ViewId = VIEWS.some((item) => item.id === view) ? view : "dashboard";

  useEffect(() => {
    document.documentElement.dataset.theme = settings.theme;
  }, [settings.theme]);

  async function scan() {
    if (stage >= 0) return;
    for (let index = 0; index < STAGES.length; index += 1) {
      setStage(index);
      await wait(200);
    }
    recordScan();
    setStage(-1);
    toast("Scan finished");
  }

  function open(next: ViewId) {
    setView(next);
    setNavOpen(false);
  }

  return (
    <div className="app-shell flex h-dvh overflow-hidden bg-bg text-fg">
      <aside className="no-print hidden w-60 shrink-0 flex-col border-r border-border bg-surface p-3 md:flex">
        <BrandMark />
        <NavList view={safeView} onSelect={open} />
        <p className="mt-auto px-3 pt-4 text-xs text-subtle">Simulated station. Not your PC.</p>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print flex flex-wrap items-center gap-2 border-b border-border px-4 py-3 md:px-6">
          <button type="button" className="btn btn-ghost md:hidden" aria-label="Open menu" onClick={() => setNavOpen(true)}>
            <Menu className="size-4" aria-hidden />
          </button>
          <div className="min-w-0 md:hidden">
            <p className="text-sm font-medium">ADHA Pro</p>
          </div>
          <label className="min-w-0 flex-1 md:max-w-xs">
            <span className="sr-only">Bench</span>
            <select
              className="field"
              value={scenarioId}
              onChange={(event) => selectScenario(event.target.value)}
            >
              {SCENARIO_LIST.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <span className="pill">{station.env.isAdmin ? "Administrator" : "Standard user"}</span>
          <button type="button" className="btn btn-primary" onClick={() => void scan()} disabled={stage >= 0}>
            {stage >= 0 ? "Scanning" : "Scan"}
          </button>
        </header>
        {stage >= 0 ? (
          <div className="no-print border-b border-border px-4 py-2 text-xs text-muted md:px-6">
            Scanning {STAGES[stage]} · {stage + 1}/{STAGES.length}
          </div>
        ) : null}
        <main className="app-main min-h-0 flex-1 overflow-y-auto px-4 py-5 md:px-6">
          <div className="mx-auto flex w-full max-w-6xl flex-col gap-4">
            {safeView === "dashboard" ? <Dashboard /> : null}
            {safeView === "devices" ? <Devices onScan={() => void scan()} /> : null}
            {safeView === "audit" ? <Audit onScan={() => void scan()} /> : null}
            {safeView === "installer" ? <Installer /> : null}
            {safeView === "repair" ? <Repair /> : null}
            {safeView === "mtk" ? <MtkToolkit /> : null}
            {safeView === "adb" ? <AdbToolkit /> : null}
            {safeView === "fastboot" ? <FastbootToolkit /> : null}
            {safeView === "reports" ? <Reports /> : null}
            {safeView === "activity" ? <Activity /> : null}
            {safeView === "settings" ? <SettingsView /> : null}
          </div>
        </main>
      </div>
      {navOpen ? (
        <div className="no-print fixed inset-0 z-40 md:hidden">
          <button type="button" className="absolute inset-0 bg-scrim" aria-label="Close menu" onClick={() => setNavOpen(false)} />
          <div className="absolute inset-y-0 left-0 flex w-72 flex-col bg-surface p-3">
            <BrandMark />
            <NavList view={safeView} onSelect={open} />
          </div>
        </div>
      ) : null}
      <Toaster theme={settings.theme === "paper" ? "light" : "dark"} />
    </div>
  );
}

function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
