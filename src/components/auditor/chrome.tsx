import {
  Cpu,
  FileText,
  LayoutDashboard,
  Package,
  ScrollText,
  Settings,
  ShieldCheck,
  Terminal,
  Usb,
  Wrench,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { cn } from "@/lib/cn";
import type { DriverStatus, ViewId } from "@/lib/auditor/types";

export const VIEWS: { id: ViewId; label: string; icon: LucideIcon }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "devices", label: "Devices", icon: Usb },
  { id: "audit", label: "Driver audit", icon: ShieldCheck },
  { id: "installer", label: "Installer", icon: Package },
  { id: "repair", label: "Repair", icon: Wrench },
  { id: "mtk", label: "MTK toolkit", icon: Cpu },
  { id: "adb", label: "ADB", icon: Terminal },
  { id: "fastboot", label: "Fastboot", icon: Zap },
  { id: "reports", label: "Reports", icon: FileText },
  { id: "activity", label: "Activity", icon: ScrollText },
  { id: "settings", label: "Settings", icon: Settings },
];

export function NavList({
  view,
  onSelect,
}: {
  view: ViewId;
  onSelect: (view: ViewId) => void;
}) {
  return (
    <nav className="flex flex-col gap-1" aria-label="Sections">
      {VIEWS.map((item) => {
        const Icon = item.icon;
        const active = item.id === view;
        return (
          <button
            key={item.id}
            type="button"
            className={cn("nav-item", active && "nav-item-active")}
            aria-current={active ? "page" : undefined}
            onClick={() => onSelect(item.id)}
          >
            <Icon className="size-4 shrink-0" aria-hidden />
            <span>{item.label}</span>
          </button>
        );
      })}
    </nav>
  );
}

export function BrandMark() {
  return (
    <div className="px-3 pb-4">
      <p className="text-xs font-medium tracking-wide text-subtle">ADHA</p>
      <p className="text-base font-medium leading-snug">Driver Health Auditor</p>
      <p className="text-xs text-muted">Pro · service bench</p>
    </div>
  );
}

const STATUS_TEXT: Record<DriverStatus, [string, string]> = {
  installed: ["pill-ok", "Installed"],
  missing: ["pill-bad", "Missing"],
  outdated: ["pill-warn", "Outdated"],
  conflict: ["pill-bad", "Conflict"],
};

export function StatusPill({ status }: { status: DriverStatus }) {
  const [tone, label] = STATUS_TEXT[status];
  return <span className={cn("pill", tone)}>{label}</span>;
}

export function ScoreRing({ score }: { score: number }) {
  const radius = 52;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (Math.max(0, Math.min(100, score)) / 100) * circ;
  const tone = score >= 90 ? "tone-ok" : score >= 50 ? "tone-warn" : "tone-bad";
  return (
    <div className={cn("score-ring", tone)} aria-label={`Readiness score ${score}`}>
      <svg viewBox="0 0 120 120" className="score-svg" aria-hidden>
        <circle cx="60" cy="60" r={radius} className="score-track" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          className="score-value"
          strokeDasharray={circ}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="score-num">{score}</div>
    </div>
  );
}

export function PageIntro({ title, hint }: { title: string; hint: string }) {
  return (
    <div className="mb-4">
      <h1 className="text-xl font-medium tracking-tight">{title}</h1>
      <p className="mt-1 max-w-3xl text-sm text-muted">{hint}</p>
    </div>
  );
}

export function ConsolePane({
  lines,
  onClear,
}: {
  lines: string[];
  onClear: () => void;
}) {
  return (
    <section className="panel">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-sm font-medium">Output</h2>
        <button type="button" className="btn btn-ghost" onClick={onClear}>
          Clear
        </button>
      </div>
      <pre className="console" aria-live="polite">
        {lines.length > 0 ? lines.join("\n") : "No output yet."}
      </pre>
    </section>
  );
}
