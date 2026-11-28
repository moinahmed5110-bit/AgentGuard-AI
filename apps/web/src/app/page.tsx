"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, CircleAlert, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { DashboardResponse } from "@/lib/types";
import { Badge, Card, CardHeader, EmptyState, ErrorState, Metric, PageHeader, StatusDot } from "@/components/ui";

export default function OverviewPage() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .dashboard()
      .then((value) => {
        setData(value);
        setError("");
      })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    void api
      .dashboard()
      .then((value) => setData(value))
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  }, []);

  const runtime = data?.status;
  const reachable = runtime?.reachable ?? false;
  const maxDecision = Math.max(1, ...(data?.decisions.map((item) => item.count) ?? [1]));

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="Overview / Control plane"
        title="Security overview"
        description="Live metrics from recorded application events. Authorization outcomes come only from the connected AgntID runtime."
        action={
          <button
            type="button"
            onClick={load}
            className="inline-flex items-center gap-2 rounded-md border border-line bg-surface px-3 py-2 text-xs text-muted hover:border-primary/40 hover:text-ink"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
            Refresh
          </button>
        }
      />

      {error ? <ErrorState message={error} /> : null}

      <Card className="mb-5">
        <div className="flex flex-col gap-4 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <div className={`mt-1 rounded-md border p-2 ${reachable ? "border-success/25 bg-success/10" : "border-warning/25 bg-warning/10"}`}>
              <ShieldCheck className={`h-4 w-4 ${reachable ? "text-success" : "text-warning"}`} aria-hidden="true" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-semibold text-ink">AgntID runtime</h2>
                <Badge tone={reachable ? "success" : "warning"}>{reachable ? "connected" : "not connected"}</Badge>
              </div>
              <p className="mt-1 font-mono text-[11px] text-muted">
                {runtime?.endpoint ?? "checking…"} · SDK {runtime?.sdk_version ?? "—"}
              </p>
              <p className="mt-1 text-xs text-muted">{runtime?.message ?? "Checking runtime status."}</p>
            </div>
          </div>
          <Link
            href="/settings"
            className="inline-flex items-center gap-1.5 self-start text-xs text-primary hover:underline"
          >
            Diagnostics <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </Card>

      <div className="mb-5 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Card><Metric label="Evaluations" value={data?.metrics.evaluations ?? "—"} /></Card>
        <Card><Metric label="Authorized" value={data?.metrics.authorized ?? "—"} tone="success" /></Card>
        <Card><Metric label="Denied" value={data?.metrics.denied ?? "—"} tone="denied" /></Card>
        <Card><Metric label="Auth errors" value={data?.metrics.errors ?? "—"} tone="warning" /></Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Recent task activity" subtitle="Newest recorded workflows and their decision counts" />
          {!data || data.recent_tasks.length === 0 ? (
            <EmptyState title="No tasks yet" description="Run a suggested task in the AI workspace to populate activity." />
          ) : (
            <ul className="divide-y divide-line">
              {data.recent_tasks.map((task) => (
                <li key={task.task_id} className="flex items-center justify-between gap-3 px-5 py-3">
                  <div className="min-w-0">
                    <p className="truncate font-mono text-xs text-ink">{task.task_id}</p>
                    <p className="mt-0.5 text-[11px] text-muted">{task.started}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-3">
                    <span className="font-mono text-[11px] text-muted">{task.events} events</span>
                    {task.denied > 0 ? <Badge tone="denied">{task.denied} denied</Badge> : <Badge tone="neutral">no denials</Badge>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <CardHeader title="Decision distribution" subtitle="Recorded authorization responses" />
          {!data || data.decisions.length === 0 ? (
            <EmptyState title="No decisions recorded" description="Protected operations will appear here after evaluation." />
          ) : (
            <div className="space-y-4 px-5 py-5">
              {data.decisions.map((item) => (
                <div key={item.decision}>
                  <div className="mb-1.5 flex items-center justify-between font-mono text-[11px]">
                    <span className="text-muted">{item.decision}</span>
                    <span className="text-ink">{item.count}</span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-elevated">
                    <div
                      className={`h-full rounded-full ${
                        item.decision === "allow" ? "bg-success" : item.decision === "deny" ? "bg-denied" : "bg-warning"
                      }`}
                      style={{ width: `${(item.count / maxDecision) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader
            title="Registered tools"
            subtitle="Application-scoped and AgntID-protected capabilities"
            action={<Link href="/tools" className="text-xs text-primary hover:underline">View all</Link>}
          />
          <ul className="divide-y divide-line">
            {(data?.tools ?? []).map((tool) => (
              <li key={tool.name} className="flex items-center justify-between gap-3 px-5 py-3">
                <div className="min-w-0">
                  <p className="truncate font-mono text-xs text-ink">{tool.name}</p>
                  <p className="text-[11px] text-muted">{tool.category} · {tool.action}</p>
                </div>
                <Badge tone={tool.boundary === "agntid" ? "primary" : "neutral"}>{tool.boundary}</Badge>
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <CardHeader title="Workspace overview" subtitle="Synthetic records in the local business workspace" />
          <div className="grid grid-cols-2 gap-px overflow-hidden bg-line sm:grid-cols-3">
            {Object.entries(data?.workspace ?? {}).map(([key, value]) => (
              <div key={key} className="bg-surface px-5 py-4">
                <p className="font-mono text-[10px] uppercase tracking-wider text-muted">{key.replace(/_/g, " ")}</p>
                <p className="mt-1.5 text-lg font-semibold tabular-nums text-ink">{value}</p>
              </div>
            ))}
          </div>
          <div className="flex items-start gap-2 border-t border-line px-5 py-4">
            <CircleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" aria-hidden="true" />
            <p className="text-[11px] leading-relaxed text-muted">
              All records are synthetic. Deliberate authorization failures are not presented as successful decisions.
            </p>
          </div>
        </Card>
      </div>

      <p className="mt-6 flex items-center gap-2 font-mono text-[10px] text-muted">
        <StatusDot active={reachable} tone={reachable ? "success" : "denied"} />
        Source: application event database · refreshed {data?.status.checked_at ?? "—"}
      </p>
    </div>
  );
}
