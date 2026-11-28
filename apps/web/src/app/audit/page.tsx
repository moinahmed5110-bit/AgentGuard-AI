"use client";

import { useEffect, useState } from "react";
import { Download, Search } from "lucide-react";
import { api } from "@/lib/api";
import type { AuditEvent } from "@/lib/types";
import { Badge, Card, CardHeader, DecisionBadge, EmptyState, ErrorState, PageHeader } from "@/components/ui";

export default function AuditPage() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [decision, setDecision] = useState("");
  const [tool, setTool] = useState("");
  const [date, setDate] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .events({ decision: decision || undefined, tool: tool || undefined, date: date || undefined })
      .then((rows) => {
        setEvents(rows);
        setError("");
      })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    void api
      .events()
      .then((rows) => setEvents(rows))
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="Security evidence / Audit"
        title="Audit explorer"
        description="Searchable, sanitized event evidence. Export contains recorded metadata and redacts sensitive reason text."
        action={
          <div className="flex gap-2">
            <a href={api.exportUrl("json")} download className="inline-flex items-center gap-2 rounded-md border border-line bg-surface px-3 py-2 text-xs text-muted hover:text-ink">
              <Download className="h-3.5 w-3.5" aria-hidden="true" /> JSON
            </a>
            <a href={api.exportUrl("csv")} download className="inline-flex items-center gap-2 rounded-md border border-line bg-surface px-3 py-2 text-xs text-muted hover:text-ink">
              <Download className="h-3.5 w-3.5" aria-hidden="true" /> CSV
            </a>
          </div>
        }
      />

      {error ? <div className="mb-4"><ErrorState message={error} /></div> : null}

      <Card className="mb-5">
        <div className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
          <label htmlFor="filter-decision" className="sr-only">Decision filter</label>
          <select id="filter-decision" value={decision} onChange={(event) => setDecision(event.target.value)} className="rounded-md border border-line bg-canvas px-3 py-2 text-xs text-ink">
            <option value="">All decisions</option>
            <option value="allow">allow</option>
            <option value="deny">deny</option>
            <option value="error">error</option>
            <option value="local_allowed">local_allowed</option>
          </select>
          <label htmlFor="filter-tool" className="sr-only">Tool filter</label>
          <input id="filter-tool" value={tool} onChange={(event) => setTool(event.target.value)} placeholder="Filter by tool" className="rounded-md border border-line bg-canvas px-3 py-2 font-mono text-xs text-ink placeholder:text-muted/70" />
          <label htmlFor="filter-date" className="sr-only">Date filter</label>
          <input id="filter-date" type="date" value={date} onChange={(event) => setDate(event.target.value)} className="rounded-md border border-line bg-canvas px-3 py-2 font-mono text-xs text-ink" />
          <button type="button" onClick={load} className="inline-flex items-center gap-2 rounded-md border border-line bg-elevated px-3 py-2 text-xs text-ink hover:border-primary/40">
            <Search className="h-3.5 w-3.5" aria-hidden="true" /> Apply
          </button>
          <span className="ml-auto font-mono text-[11px] text-muted">{events.length} events</span>
        </div>
      </Card>

      <Card>
        <CardHeader title="Recorded events" subtitle="Newest first · source distinguishes provider from application records" />
        {loading ? (
          <p className="px-5 py-10 text-center text-xs text-muted">Loading audit events…</p>
        ) : events.length === 0 ? (
          <EmptyState title="No matching events" description="Adjust filters or run a task in the AI workspace." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-line font-mono text-[10px] uppercase tracking-wider text-muted">
                  <th className="px-5 py-3 font-medium">Time</th>
                  <th className="px-3 py-3 font-medium">Task</th>
                  <th className="px-3 py-3 font-medium">Phase / Tool</th>
                  <th className="px-3 py-3 font-medium">Decision</th>
                  <th className="px-3 py-3 font-medium">Source</th>
                  <th className="px-5 py-3 font-medium">Correlation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {events.map((event) => (
                  <tr key={event.event_id} className="hover:bg-elevated/60">
                    <td className="whitespace-nowrap px-5 py-3 font-mono text-[11px] text-muted">{event.occurred_at}</td>
                    <td className="whitespace-nowrap px-3 py-3 font-mono text-[11px] text-ink">{event.task_id}</td>
                    <td className="px-3 py-3">
                      <p className="text-[11px] text-ink">{event.phase}</p>
                      {event.tool ? <p className="mt-0.5 font-mono text-[10px] text-muted">{event.tool} · {event.action}</p> : null}
                    </td>
                    <td className="px-3 py-3"><DecisionBadge decision={event.decision} /></td>
                    <td className="px-3 py-3">
                      <Badge tone={event.decision_source === "agntid-runtime" ? "primary" : "neutral"}>{event.decision_source}</Badge>
                    </td>
                    <td className="max-w-[200px] truncate px-5 py-3 font-mono text-[10px] text-muted" title={event.correlation_id}>
                      {event.correlation_id || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
