"use client";

import { useEffect, useState } from "react";
import { CircleCheck, CircleX, RotateCcw, ServerCog } from "lucide-react";
import { api } from "@/lib/api";
import type { StatusResponse } from "@/lib/types";
import { Badge, Card, CardHeader, ErrorState, PageHeader } from "@/components/ui";

export default function SettingsPage() {
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [error, setError] = useState("");
  const [resetting, setResetting] = useState(false);
  const [message, setMessage] = useState("");
  const [compact, setCompact] = useState(false);

  useEffect(() => {
    void api.status().then(setStatus).catch((reason: Error) => setError(reason.message));
  }, []);

  const toggleCompact = () => setCompact((value) => !value);

  const reset = async () => {
    if (!window.confirm("Reset all synthetic workspace records and audit events?")) return;
    setResetting(true);
    try {
      await api.resetWorkspace();
      setMessage("Synthetic workspace reset successfully.");
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setResetting(false);
    }
  };

  const rows: Array<{ label: string; value: string; ok: boolean }> = [
    {
      label: "AgntID runtime",
      value: status?.agntid.message ?? "Checking runtime…",
      ok: status?.agntid.reachable ?? false,
    },
    {
      label: "LLM provider",
      value: status?.llm.label ?? "Checking provider…",
      ok: Boolean(status?.llm.label),
    },
    {
      label: "Official SDK",
      value: status ? `agntid-sdk ${status.agntid.sdk_version}` : "Checking…",
      ok: Boolean(status?.agntid.sdk_version),
    },
    {
      label: "Workspace",
      value: "Synthetic local SQLite database",
      ok: true,
    },
  ];

  return (
    <div className="animate-enter" data-compact={compact}>
      <PageHeader
        eyebrow="System / Configuration"
        title="Settings"
        description="Connection diagnostics and workspace controls. Credentials are never displayed or sent to the browser."
      />

      {error ? <div className="mb-4"><ErrorState message={error} /></div> : null}
      {message ? (
        <div className="mb-4 flex items-center gap-2 rounded-md border border-success/25 bg-success/10 px-4 py-3 text-xs text-success">
          <CircleCheck className="h-3.5 w-3.5" aria-hidden="true" /> {message}
        </div>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title="Connection status" subtitle="Live environment diagnostics" />
          <ul className="divide-y divide-line">
            {rows.map((row) => (
              <li key={row.label} className="flex items-start gap-3 px-5 py-4">
                {row.ok ? (
                  <CircleCheck className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden="true" />
                ) : (
                  <CircleX className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden="true" />
                )}
                <div className="min-w-0">
                  <p className="text-xs font-medium text-ink">{row.label}</p>
                  <p className="mt-1 break-words font-mono text-[11px] leading-relaxed text-muted">{row.value}</p>
                </div>
              </li>
            ))}
          </ul>
        </Card>

        <div className="space-y-5">
          <Card>
            <CardHeader title="Application preferences" subtitle="Stored for this browser session" />
            <div className="flex items-center justify-between gap-4 px-5 py-4">
              <div>
                <p className="text-xs font-medium text-ink">Compact audit rows</p>
                <p className="mt-1 text-[11px] text-muted">Reduce vertical padding in audit tables.</p>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={compact}
                onClick={toggleCompact}
                className={`relative h-5 w-9 shrink-0 rounded-full border transition-colors ${compact ? "border-primary bg-primary/30" : "border-line bg-elevated"}`}
                aria-label="Compact audit rows"
              >
                <span className={`absolute top-0.5 h-3.5 w-3.5 rounded-full bg-ink transition-transform ${compact ? "translate-x-[18px]" : "translate-x-0.5"}`} />
              </button>
            </div>
          </Card>

          <Card>
            <CardHeader title="Environment" subtitle="Non-sensitive values only" />
            <dl className="divide-y divide-line px-5 text-xs">
              {Object.entries(status?.environment ?? {}).map(([key, value]) => (
                <div key={key} className="flex justify-between gap-4 py-3">
                  <dt className="font-mono text-[11px] text-muted">{key}</dt>
                  <dd className="font-mono text-[11px] text-ink">{value}</dd>
                </div>
              ))}
              <div className="flex justify-between gap-4 py-3">
                <dt className="font-mono text-[11px] text-muted">API base</dt>
                <dd className="font-mono text-[11px] text-ink">{process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}</dd>
              </div>
            </dl>
          </Card>

          <Card>
            <CardHeader title="Synthetic workspace" subtitle="Reset demo records and audit events" />
            <div className="flex items-center justify-between gap-4 px-5 py-4">
              <div>
                <p className="text-xs font-medium text-ink">Demo reset</p>
                <p className="mt-1 text-[11px] text-muted">Restores seeded documents, projects and reports.</p>
              </div>
              <button
                type="button"
                onClick={() => void reset()}
                disabled={resetting}
                className="inline-flex items-center gap-2 rounded-md border border-line bg-elevated px-3 py-2 text-[11px] text-ink hover:border-primary/40 disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" /> Reset
              </button>
            </div>
          </Card>
        </div>
      </div>

      <p className="mt-6 flex items-center gap-2 font-mono text-[10px] text-muted">
        <ServerCog className="h-3.5 w-3.5" aria-hidden="true" />
        <Badge tone={status?.llm.configured ? "success" : "warning"}>
          {status?.llm.configured ? "model provider configured" : "deterministic planner active"}
        </Badge>
      </p>
    </div>
  );
}
