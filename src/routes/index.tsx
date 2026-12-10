import { useEffect, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { AuditorApp } from "@/components/auditor/app";

export const Route = createFileRoute("/")({ component: Home });

function Home() {
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  if (!ready) {
    return (
      <div className="flex h-dvh bg-bg text-fg">
        <div className="hidden w-60 border-r border-border md:block" />
        <main className="flex flex-1 items-center px-6">
          <p className="text-sm text-muted">Loading station…</p>
        </main>
      </div>
    );
  }
  return <AuditorApp />;
}
