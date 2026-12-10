import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import { applyFix, type FixResult } from "./actions.ts";
import { evaluate } from "./evaluate.ts";
import { localPackagePath, type LocalPackageId } from "./local-packages.ts";
import { createScenario, DEFAULT_SCENARIO } from "./scenarios.ts";
import type { ConsoleChannel, LogEntry, LogKind, Settings, Station, ViewId } from "./types.ts";

const memory = new Map<string, string>();
const storage = createJSONStorage(() =>
  typeof window === "undefined"
    ? {
        getItem: (key: string) => memory.get(key) ?? null,
        setItem: (key: string, value: string) => {
          memory.set(key, value);
        },
        removeItem: (key: string) => {
          memory.delete(key);
        },
      }
    : window.localStorage,
);

export const DEFAULT_SETTINGS: Settings = {
  theme: "carbon",
  autoUpdates: true,
  repository: "stable",
  backupDir: "D:\\ADHA\\Backups",
};

function uid(): string {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

function entry(kind: LogKind, message: string): LogEntry {
  return { id: uid(), at: new Date().toISOString(), kind, message };
}

function withLogs(logs: LogEntry[], items: LogEntry[]): LogEntry[] {
  return [...items, ...logs].slice(0, 300);
}

interface LocalBuild {
  at: string;
  path: string;
}

interface AuditorState {
  scenarioId: string;
  station: Station;
  logs: LogEntry[];
  view: ViewId;
  settings: Settings;
  lastScan: string | null;
  consoles: Record<ConsoleChannel, string[]>;
  localBuilds: Partial<Record<LocalPackageId, LocalBuild>>;
  setView: (view: ViewId) => void;
  selectScenario: (id: string) => void;
  resetStation: () => void;
  updateSettings: (patch: Partial<Settings>) => void;
  clearLogs: () => void;
  recordScan: () => void;
  fix: (fixId: string) => string;
  fixAll: () => string;
  buildLocal: (id: LocalPackageId) => string;
  applyResult: (result: { station: Station; log: string; kind: LogKind }) => void;
  pushConsole: (channel: ConsoleChannel, line: string) => void;
  clearConsole: (channel: ConsoleChannel) => void;
}

const emptyConsoles = (): Record<ConsoleChannel, string[]> => ({ adb: [], fastboot: [], mtk: [] });

export const useAuditor = create<AuditorState>()(
  persist(
    (set, get) => ({
      scenarioId: DEFAULT_SCENARIO,
      station: createScenario(DEFAULT_SCENARIO),
      logs: [entry("activity", "Loaded bench Redmi Note 12 · preloader")],
      view: "dashboard",
      settings: DEFAULT_SETTINGS,
      lastScan: null,
      consoles: emptyConsoles(),
      localBuilds: {},
      setView: (view) => set({ view }),
      selectScenario: (id) => {
        const station = createScenario(id);
        set((state) => ({
          scenarioId: id,
          station,
          consoles: emptyConsoles(),
          lastScan: null,
          logs: withLogs(state.logs, [entry("activity", `Loaded bench ${station.label}`)]),
        }));
      },
      resetStation: () => {
        const station = createScenario(get().scenarioId);
        set((state) => ({
          station,
          consoles: emptyConsoles(),
          logs: withLogs(state.logs, [entry("activity", `Reset bench ${station.label}`)]),
        }));
      },
      updateSettings: (patch) => set((state) => ({ settings: { ...state.settings, ...patch } })),
      clearLogs: () => set({ logs: [] }),
      recordScan: () => {
        const station = get().station;
        const result = evaluate(station);
        const lines = [
          "pnputil /enum-drivers: driver store enumerated",
          "driverquery /v: completed",
          "WMI Win32_PnPEntity: Android, MediaTek, and Qualcomm nodes matched",
          `Readiness ${result.score} · ${result.label}`,
        ];
        if (get().settings.autoUpdates) {
          const drift = station.drivers.filter((driver) => driver.status === "outdated" || driver.status === "missing").length;
          lines.push(
            drift === 0
              ? "Catalog check: station matches the stable repository."
              : `Catalog check: ${drift} package${drift === 1 ? "" : "s"} differ from the stable repository.`,
          );
        }
        set((state) => ({
          lastScan: new Date().toISOString(),
          logs: withLogs(
            state.logs,
            lines.map((message) => entry("activity", message)),
          ),
        }));
      },
      fix: (fixId) => {
        const applied = applyFix(get().station, fixId);
        if (!applied) {
          set((state) => ({
            logs: withLogs(state.logs, [entry("error", `No repair is registered for ${fixId}`)]),
          }));
          return "No repair matched that issue.";
        }
        commit(set, applied);
        return applied.message;
      },
      fixAll: () => {
        let station = get().station;
        const notes: string[] = [];
        for (let guard = 0; guard < 16; guard += 1) {
          const next = evaluate(station).conflicts[0];
          if (!next) break;
          const applied = applyFix(station, next.fixId);
          if (!applied) break;
          station = applied.station;
          notes.push(applied.message);
        }
        if (notes.length === 0) return "Nothing to repair.";
        set((state) => ({
          station,
          logs: withLogs(
            state.logs,
            notes.map((message) => entry("install", message)),
          ),
        }));
        return `Applied ${notes.length} repair${notes.length === 1 ? "" : "s"}.`;
      },
      buildLocal: (id) => {
        const path = localPackagePath(id);
        const fixId = {
          mediatek: "install-mediatek",
          qualcomm: "install-qualcomm",
          samsung: "install-samsung",
          usbdk: "install-usbdk",
        }[id];
        const label = { mediatek: "MediaTek", qualcomm: "Qualcomm", samsung: "Samsung", usbdk: "UsbDk" }[id];
        const applied = applyFix(get().station, fixId);
        const message = `Built local ${label} package at ${path}`;
        set((state) => ({
          station: applied?.station ?? state.station,
          settings: { ...state.settings, repository: "local" },
          localBuilds: { ...state.localBuilds, [id]: { at: new Date().toISOString(), path } },
          logs: withLogs(state.logs, [
            entry("install", applied ? `${message}. ${applied.message}` : message),
          ]),
        }));
        return message;
      },
      applyResult: (result) => {
        set((state) => ({
          station: result.station,
          logs: withLogs(state.logs, [entry(result.kind, result.log)]),
        }));
      },
      pushConsole: (channel, line) =>
        set((state) => ({
          consoles: {
            ...state.consoles,
            [channel]: [...state.consoles[channel], line].slice(-400),
          },
        })),
      clearConsole: (channel) =>
        set((state) => ({
          consoles: { ...state.consoles, [channel]: [] },
        })),
    }),
    {
      name: "adha-pro",
      storage,
      partialize: (state) => ({
        scenarioId: state.scenarioId,
        station: state.station,
        logs: state.logs,
        view: state.view,
        settings: state.settings,
        lastScan: state.lastScan,
        consoles: state.consoles,
        localBuilds: state.localBuilds,
      }),
    },
  ),
);

function commit(
  set: (partial: Partial<AuditorState> | ((state: AuditorState) => Partial<AuditorState>)) => void,
  applied: FixResult,
) {
  set((state) => ({
    station: applied.station,
    logs: withLogs(state.logs, [entry(applied.kind, applied.message)]),
  }));
}
