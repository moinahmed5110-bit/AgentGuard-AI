"use client";

import { useEffect, useState } from "react";
import { ArrowDown, Clock3, Search } from "lucide-react";
import { api } from "@/lib/api";
import type { AuditEvent } from "@/lib/types";
import { Badge, Card, CardHeader, DecisionBadge, EmptyState, ErrorState, Mono, PageHeader } from "@/components/ui";

const PHASES = [
  "user_request",
  "tool_proposed",
  "authorization_requested",
  "authorization_response",
  "tool_executed",
  "tool_prevented",
  "task_completed",
];

function phaseLabel(phase: string): string {
  return phase.replace(/_/g, " ");
}

export default function TimelinePage() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [taskId, setTaskId] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    api
      .dashboard()
      .then((data) => {
        if (!active) return;
        const latest = data.recent_tasks[0]?.task_id;
        if (latest) {
          setTaskId(latest);
          return api.events({ task_id: latest }).then((rows) => {
            if (active) {
              setEvents(rows.reverse());
              setError("");
            }
          });
        }
        if (active) setEvents([]);
      })
      .catch((reason: Error) => {
        if (active) setError(reason.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const loadTask = () => {
    if (!query.trim()) return;
    setLoading(true);
    api
      .events({ task_id: query.trim() })
      .then((rows) => {
        setEvents(rows.reverse());
        setTaskId(query.trim());
        setError("");
      })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  };

  const totalDuration = events.reduce((sum, event) => sum + event.duration_ms, 0);

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="Security evidence / Timeline"
        title="Authorization timeline"
        description="Sequence of recorded task events with measured durations and provider correlation identifiers."
      />

      {error ? <div className="mb-4"><ErrorState message={error} /></div> : null}

      <Card className="mb-5">
        <div className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
          <label htmlFor="task-id" className="sr-only">Task identifier</label>
          <input
            id="task-id"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") loadTask();
            }}
            placeholder="Enter task identifier"
            className="min-w-0 flex-1 rounded-md border border-line bg-canvas px-3 py-2 font-mono text-xs text-ink placeholder:text-muted/70 focus:border-primary/50"
          />
          <button
            type="button"
            onClick={loadTask}
            className="inline-flex items-center gap-2 rounded-md border border-line bg-elevated px-3 py-2 text-xs text-ink hover:border-primary/40"
          >
            <Search className="h-3.5 w-3.5" aria-hidden="true" /> Load task
          </button>
          {taskId ? <Mono>current: {taskId}</Mono> : null}
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_260px]">
        <Card>
          <CardHeader
            title="Event sequence"
            subtitle={events.length ? `${events.length} recorded events` : "No task selected"}
          />
          {loading ? (
            <p className="px-5 py-10 text-center text-xs text-muted">Loading events…</p>
          ) : events.length === 0 ? (
            <EmptyState title="No events for this task" description="Run a task in the AI workspace, then select its identifier here." />
          ) : (
            <ol className="relative space-y-0 px-5 py-5">
              {events.map((event, index) => {
                const isAuth = PHASES.indexOf(event.phase) >= 2 && PHASES.indexOf(event.phase) <= 4;
                return (
                  <li key={event.event_id} className="relative flex gap-4 pb-6 last:pb-0">
                    {index < events.length - 1 ? (
                      <span className="absolute left-[7px] top-4 h-full w-px bg-line" aria-hidden="true" />
                    ) : null}
                    <span
                      className={`relative mt-1 h-[15px] w-[15px] shrink-0 rounded-full border-2 ${
                        event.decision === "deny"
                          ? "border-denied bg-denied/20"
                          : event.decision === "error"
                            ? "border-warning bg-warning/20"
                            : event.decision === "allow"
                              ? "border-success bg-success/20"
                              : "border-line bg-surface"
                      }`}
                      aria-hidden="true"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-medium capitalize text-ink">{phaseLabel(event.phase)}</span>
                        {event.decision !== "info" && event.decision !== "validated" ? (
                          <DecisionBadge decision={event.decision} />
                        ) : null}
                        {isAuth ? <Badge tone="primary">boundary</Badge> : null}
                      </div>
                      <p className="mt-1 font-mono text-[10px] text-muted">{event.occurred_at}</p>
                      {event.tool ? (
                        <p className="mt-1 font-mono text-[11px] text-ink">{event.tool} · {event.resource} · {event.action}</p>
                      ) : null}
                      {event.reason ? <p className="mt-1 text-xs leading-relaxed text-muted">{event.reason}</p> : null}
                      <div className="mt-2 flex flex-wrap gap-3 font-mono text-[10px] text-muted">
                        {event.duration_ms > 0 ? <span className="inline-flex items-center gap-1"><Clock3 className="h-3 w-3" />{event.duration_ms} ms</span> : null}
                        {event.correlation_id ? <span>correlation: {event.correlation_id}</span> : null}
                        <span>source: {event.decision_source}</span>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ol>
          )}
        </Card>

        <div className="space-y-5">
          <Card>
            <CardHeader title="Measurement" />
            <div className="space-y-3 px-5 py-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-muted">Recorded events</span>
                <span className="font-mono tabular-nums text-ink">{events.length}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted">Sum of durations</span>
                <span className="font-mono tabular-nums text-ink">{totalDuration} ms</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted">AgntID responses</span>
                <span className="font-mono tabular-nums text-ink">
                  {events.filter((event) => event.decision_source === "agntid-runtime").length}
                </span>
              </div>
            </div>
          </Card>
          <Card>
            <CardHeader title="Interpretation" />
            <div className="space-y-3 px-5 py-4 text-[11px] leading-relaxed text-muted">
              <p className="flex gap-2"><ArrowDown className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />Authorization responses with source <span className="font-mono text-ink">agntid-runtime</span> come from the connected provider.</p>
              <p><span className="font-mono text-ink">application-validation</span> events are local checks and are not authorization decisions.</p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
