import { Fragment, useState } from "react";
import { PageIntro, StatusPill } from "@/components/auditor/chrome";
import { useAuditor } from "@/lib/auditor/store";
import type { DriverStatus, SignatureState } from "@/lib/auditor/types";

type Filter = "all" | "problems" | "unsigned";

interface Row {
  key: string;
  name: string;
  version: string;
  provider: string;
  date: string;
  signature: SignatureState;
  status: DriverStatus | "extra";
  binding: string;
  inf: string;
  problem: boolean;
}

export function Audit({ onScan }: { onScan: () => void }) {
  const station = useAuditor((state) => state.station);
  const [filter, setFilter] = useState<Filter>("all");
  const [open, setOpen] = useState<string | null>(null);

  const rows: Row[] = [
    ...station.drivers.map((driver) => ({
      key: driver.id,
      name: driver.name,
      version: driver.version,
      provider: driver.provider,
      date: driver.date,
      signature: driver.signature,
      status: driver.status,
      binding: driver.binding,
      inf: driver.inf,
      problem: driver.status !== "installed" || driver.signature !== "signed",
    })),
    ...station.extraInterfaces.map((item) => ({
      key: item.id,
      name: item.name,
      version: item.version,
      provider: item.provider,
      date: item.date,
      signature: item.signature,
      status: "extra" as const,
      binding: "Additional interface",
      inf: "—",
      problem: true,
    })),
  ];

  const visible = rows.filter((row) => {
    if (filter === "problems") return row.problem;
    if (filter === "unsigned") return row.signature === "unsigned" || row.signature === "invalid";
    return true;
  });

  return (
    <div>
      <PageIntro
        title="Driver audit"
        hint="The Windows build reads pnputil, driverquery, and WMI. This bench shows the same fields from the loaded station."
      />
      <div className="mb-4 flex flex-wrap gap-2">
        <button type="button" className="btn btn-primary" onClick={onScan}>
          Run audit
        </button>
        {(
          [
            ["all", "All"],
            ["problems", "Problems"],
            ["unsigned", "Unsigned"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={filter === id ? "btn btn-primary" : "btn btn-secondary"}
            onClick={() => setFilter(id)}
          >
            {label}
          </button>
        ))}
      </div>
      <section className="panel">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Driver</th>
                <th>Version</th>
                <th>Provider</th>
                <th>Date</th>
                <th>Signature</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((row) => (
                <Fragment key={row.key}>
                  <tr onClick={() => setOpen(open === row.key ? null : row.key)}>
                    <td>{row.name}</td>
                    <td className="font-mono text-xs">{row.version}</td>
                    <td>{row.provider}</td>
                    <td className="whitespace-nowrap">{row.date}</td>
                    <td>
                      <SignaturePill signature={row.signature} />
                    </td>
                    <td>
                      {row.status === "extra" ? (
                        <span className="pill pill-warn">Extra interface</span>
                      ) : (
                        <StatusPill status={row.status} />
                      )}
                    </td>
                  </tr>
                  {open === row.key ? (
                    <tr>
                      <td colSpan={6} className="text-xs text-muted">
                        Binding {row.binding} · INF {row.inf}
                      </td>
                    </tr>
                  ) : null}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
        {visible.length === 0 ? <p className="mt-3 text-sm text-muted">Nothing in this filter.</p> : null}
      </section>
    </div>
  );
}

function SignaturePill({ signature }: { signature: SignatureState }) {
  if (signature === "signed") return <span className="pill pill-ok">Signed</span>;
  if (signature === "unsigned") return <span className="pill pill-warn">Unsigned</span>;
  if (signature === "invalid") return <span className="pill pill-bad">Invalid</span>;
  return <span className="pill">—</span>;
}
