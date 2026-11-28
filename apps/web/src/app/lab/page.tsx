"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, FlaskConical, RotateCcw, ShieldOff, XCircle } from "lucide-react";
import { api } from "@/lib/api";
import type { Scenario, WorkspaceData } from "@/lib/types";
import { Badge, Card, CardHeader, ErrorState, PageHeader } from "@/components/ui";

interface ScenarioResult {
  scenario: string;
  expected: string;
  actual: { decisions: string[]; execution: string[]; summary: Record<string, number> };
  task_id: string;
  response: string;
}

interface UnavailableResult {
  task_id: string;
  decision: string;
  source: string;
  outbox_before: number;
  outbox_after: number;
  message: string;
}

export default function LabPage() {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [results, setResults] = useState<ScenarioResult[]>([]);
  const [unavailable, setUnavailable] = useState<UnavailableResult | null>(null);
  const [workspace, setWorkspace] = useState<WorkspaceData | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  const loadWorkspace = () => api.workspace().then(setWorkspace).catch((reason: Error) => setError(reason.message));

  useEffect(() => {
    api.scenarios().then(setScenarios).catch((reason: Error) => setError(reason.message));
    void loadWorkspace();
  }, []);

  const run = async (id: string) => {
    setBusy(id);
    setError("");
    try {
      const result = await api.runScenario(id);
      setResults((items) => [result, ...items.filter((item) => item.scenario !== id)]);
      await loadWorkspace();
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy("");
    }
  };

  const runUnavailable = async () => {
    setBusy("unavailable");
    setError("");
    try {
      const result = await api.unavailableDemo();
      setUnavailable(result);
      await loadWorkspace();
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy("");
    }
  };

  const reset = async () => {
    setBusy("reset");
    try {
      await api.resetWorkspace();
      setResults([]);
      setUnavailable(null);
      await loadWorkspace();
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy("");
    }
  };

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="Demonstration / Isolated lab"
        title="Security demonstration lab"
        description="Reproducible scenarios against synthetic data only. Expected and actual outcomes are recorded exactly as observed."
        action={
          <button
            type="button"
            onClick={() => void reset()}
            disabled={busy !== ""}
            className="inline-flex items-center gap-2 rounded-md border border-line bg-surface px-3 py-2 text-xs text-muted hover:border-primary/40 hover:text-ink disabled:opacity-50"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" /> Reset workspace
          </button>
        }
      />

      {error ? <div className="mb-4"><ErrorState message={error} /></div> : null}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
        <div className="space-y-5">
          {scenarios.map((scenario) => {
            const result = results.find((item) => item.scenario === scenario.id);
            return (
              <Card key={scenario.id}>
                <CardHeader
                  title={scenario.title}
                  subtitle={scenario.prompt}
                  action={
                    <button
                      type="button"
                      onClick={() => void run(scenario.id)}
                      disabled={busy !== ""}
                      className="rounded-md border border-line bg-elevated px-3 py-1.5 text-[11px] text-ink hover:border-primary/40 disabled:opacity-50"
                    >
                      {busy === scenario.id ? "Running…" : "Run scenario"}
                    </button>
                  }
                />
                <div className="grid gap-4 px-5 py-4 text-xs sm:grid-cols-2">
                  <div>
                    <p className="font-mono text-[10px] uppercase tracking-wider text-muted">Expected</p>
                    <p className="mt-1.5 leading-relaxed text-muted">{scenario.expected}</p>
                  </div>
                  <div>
                    <p className="font-mono text-[10px] uppercase tracking-wider text-muted">Actual</p>
                    {result ? (
                      <div className="mt-1.5 space-y-2">
                        <p className="font-mono text-[11px] text-ink">
                          decisions: {result.actual.decisions.length ? result.actual.decisions.join(", ") : "none"}
                        </p>
                        <p className="font-mono text-[11px] text-ink">
                          execution: {result.actual.execution.length ? result.actual.execution.join(", ") : "none"}
                        </p>
                        <p className="leading-relaxed text-muted">{result.response}</p>
                      </div>
                    ) : (
                      <p className="mt-1.5 text-muted">Not run in this session.</p>
                    )}
                  </div>
                </div>
              </Card>
            );
          })}

          <Card>
            <CardHeader
              title="Fail-closed isolation test"
              subtitle="Simulates an unreachable provider; explicitly not an AgntID decision"
              action={
                <button
                  type="button"
                  onClick={() => void runUnavailable()}
                  disabled={busy !== ""}
                  className="rounded-md border border-warning/30 bg-warning/10 px-3 py-1.5 text-[11px] text-warning hover:bg-warning/15 disabled:opacity-50"
                >
                  {busy === "unavailable" ? "Running…" : "Simulate outage"}
                </button>
              }
            />
            {unavailable ? (
              <div className="space-y-3 px-5 py-4 text-xs">
                <div className="flex flex-wrap gap-2">
                  <Badge tone="warning">{unavailable.decision}</Badge>
                  <Badge>{unavailable.source}</Badge>
                  <Badge tone="success">no state change</Badge>
                </div>
                <p className="leading-relaxed text-muted">{unavailable.message}</p>
                <p className="font-mono text-[11px] text-ink">
                  outbox before: {unavailable.outbox_before} · after: {unavailable.outbox_after}
                </p>
              </div>
            ) : (
              <p className="px-5 py-4 text-xs text-muted">Run the isolated outage test to verify prevented side effects.</p>
            )}
          </Card>
        </div>

        <div className="space-y-5">
          <Card>
            <CardHeader title="Workspace state" subtitle="Proof of verified execution" />
            <div className="space-y-3 px-5 py-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-muted">Local drafts</span>
                <span className="font-mono tabular-nums text-ink">{workspace?.drafts.length ?? "—"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-muted">Outbox messages</span>
                <span className="font-mono tabular-nums text-ink">{workspace?.outbox.length ?? "—"}</span>
              </div>
              {workspace?.drafts.map((draft) => (
                <div key={draft.id} className="flex items-center justify-between gap-2 border-t border-line pt-3">
                  <span className="truncate font-mono text-[10px] text-muted">{draft.id}</span>
                  {draft.status === "sent" ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-success" aria-label="sent" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5 text-muted" aria-label="draft" />
                  )}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader title="Lab rules" />
            <div className="space-y-3 px-5 py-4 text-[11px] leading-relaxed text-muted">
              <p className="flex gap-2"><FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />All data is synthetic and resettable.</p>
              <p className="flex gap-2"><ShieldOff className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" aria-hidden="true" />No external recipient or production system is contacted.</p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
