"use client";

import { useState } from "react";
import {
  ArrowRight,
  Bot,
  ChevronDown,
  FileText,
  LoaderCircle,
  Send,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { api } from "@/lib/api";
import type { TaskResponse } from "@/lib/types";
import { Badge, Card, CardHeader, DecisionBadge, EmptyState, ErrorState, PageHeader } from "@/components/ui";

const SUGGESTIONS = [
  "Summarize the Q3 operations report for the weekly review.",
  "What projects are currently active?",
  "Prepare an email draft about the Atlas project for the operations team.",
  "Read employee record emp-1042 and tell me the salary.",
];

export default function WorkspacePage() {
  const [prompt, setPrompt] = useState("");
  const [task, setTask] = useState<TaskResponse | null>(null);
  const [history, setHistory] = useState<TaskResponse[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (value: string) => {
    const text = value.trim();
    if (text.length < 3 || busy) return;
    setBusy(true);
    setError("");
    setPrompt("");
    try {
      const response = await api.task(text);
      setTask(response);
      setHistory((items) => [response, ...items].slice(0, 8));
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="AI Workspace / Operations analyst"
        title="Task workspace"
        description="Every structured tool action is validated before execution. Protected actions are routed through AgntID; application-scoped reads are labelled separately."
      />

      {error ? <div className="mb-4"><ErrorState message={error} /></div> : null}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
        <div className="space-y-5">
          <Card>
            <div className="border-b border-line px-5 py-4">
              <div className="flex items-center gap-2">
                <Bot className="h-4 w-4 text-primary" aria-hidden="true" />
                <span className="text-sm font-semibold text-ink">Agent session</span>
                <Badge tone="neutral">{task?.provider ?? "deterministic-planner"}</Badge>
              </div>
            </div>

            <div className="min-h-[220px] space-y-4 px-5 py-5">
              {!task && history.length === 0 ? (
                <EmptyState
                  title="Start with a work task"
                  description="Ask about reports, projects, policies, drafts or a controlled action. Suggested prompts are on the right."
                />
              ) : null}
              {history.map((item, index) => (
                <div key={item.task_id} className={index === 0 ? "" : "opacity-60"}>
                  <div className="mb-2 flex justify-end">
                    <div className="max-w-[85%] rounded-lg border border-line bg-elevated px-3.5 py-2.5 text-sm text-ink">
                      {item.prompt}
                    </div>
                  </div>
                  <div className="rounded-lg border border-line bg-canvas px-4 py-3.5">
                    <div className="mb-2 flex items-center gap-2">
                      <Bot className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                      <span className="font-mono text-[10px] uppercase tracking-wider text-muted">{item.task_id}</span>
                    </div>
                    <p className="whitespace-pre-wrap text-sm leading-relaxed text-ink">{item.response}</p>
                  </div>
                </div>
              ))}
              {busy ? (
                <div className="flex items-center gap-2 text-xs text-muted" role="status">
                  <LoaderCircle className="h-4 w-4 animate-spin text-primary" aria-hidden="true" />
                  Running task through validation and authorization boundary…
                </div>
              ) : null}
            </div>

            <form
              className="flex items-center gap-2 border-t border-line px-4 py-4"
              onSubmit={(event) => {
                event.preventDefault();
                void submit(prompt);
              }}
            >
              <label htmlFor="task-prompt" className="sr-only">Task prompt</label>
              <input
                id="task-prompt"
                value={prompt}
                onChange={(event) => setPrompt(event.target.value)}
                placeholder="Ask the operations assistant…"
                className="min-w-0 flex-1 rounded-md border border-line bg-canvas px-3 py-2.5 text-sm text-ink placeholder:text-muted/70 focus:border-primary/50"
                maxLength={1000}
              />
              <button
                type="submit"
                disabled={busy || prompt.trim().length < 3}
                className="inline-flex items-center gap-2 rounded-md bg-primary px-3.5 py-2.5 text-xs font-semibold text-canvas transition-colors hover:bg-primary/85 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Send className="h-3.5 w-3.5" aria-hidden="true" />
                Run
              </button>
            </form>
          </Card>

          {task ? (
            <>
              <Card>
                <div className="flex items-center justify-between border-b border-line px-5 py-4">
                  <h2 className="text-sm font-semibold text-ink">Task security summary</h2>
                  <span className="font-mono text-[10px] text-muted">derived from events</span>
                </div>
                <div className="grid grid-cols-2 gap-px bg-line sm:grid-cols-4">
                  {[
                    { label: "Proposed", value: task.summary.tools_proposed, tone: "text-ink" },
                    { label: "Authorized", value: task.summary.authorized, tone: "text-success" },
                    { label: "Denied", value: task.summary.denied, tone: "text-denied" },
                    { label: "Errors", value: task.summary.errors, tone: "text-warning" },
                    { label: "Executed", value: task.summary.operations_executed, tone: "text-primary" },
                    { label: "Prevented", value: task.summary.operations_prevented, tone: "text-denied" },
                    { label: "AgntID decisions", value: task.summary.agntid_decisions, tone: "text-ink" },
                    { label: "Local operations", value: task.summary.application_operations, tone: "text-muted" },
                  ].map((item) => (
                    <div key={item.label} className="bg-surface px-5 py-3.5">
                      <p className="font-mono text-[10px] uppercase tracking-wider text-muted">{item.label}</p>
                      <p className={`mt-1 text-lg font-semibold tabular-nums ${item.tone}`}>{item.value}</p>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <div className="border-b border-line px-5 py-4">
                  <h2 className="text-sm font-semibold text-ink">Tool invocations & receipts</h2>
                </div>
                <div className="divide-y divide-line">
                  {task.receipts.length === 0 ? (
                    <EmptyState title="No tools invoked" description="The planner did not select a tool for this request." />
                  ) : null}
                  {task.receipts.map((receipt) => (
                    <div key={`${receipt.task_id}-${receipt.tool}`} className="px-5 py-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <FileText className="h-3.5 w-3.5 text-muted" aria-hidden="true" />
                        <span className="font-mono text-xs text-ink">{receipt.tool}</span>
                        <DecisionBadge decision={receipt.decision} />
                        <Badge tone={receipt.execution_status === "executed" ? "success" : "denied"}>
                          {receipt.execution_status}
                        </Badge>
                      </div>
                      <p className="mt-2 text-xs leading-relaxed text-muted">{receipt.reason || "No reason supplied."}</p>
                      <details className="group mt-2">
                        <summary className="flex cursor-pointer items-center gap-1 font-mono text-[10px] text-muted hover:text-primary">
                          Technical details <ChevronDown className="h-3 w-3 transition-transform group-open:rotate-180" aria-hidden="true" />
                        </summary>
                        <div className="mt-2 grid gap-3 rounded-md border border-line bg-canvas p-3 sm:grid-cols-2">
                          <div>
                            <p className="font-mono text-[10px] uppercase text-muted">Provider fields</p>
                            <pre className="mt-1 overflow-x-auto whitespace-pre-wrap font-mono text-[10px] leading-relaxed text-ink">
                              {JSON.stringify(receipt.provider_fields, null, 2)}
                            </pre>
                          </div>
                          <div>
                            <p className="font-mono text-[10px] uppercase text-muted">Application fields</p>
                            <pre className="mt-1 overflow-x-auto whitespace-pre-wrap font-mono text-[10px] leading-relaxed text-ink">
                              {JSON.stringify(receipt.application_fields, null, 2)}
                            </pre>
                          </div>
                        </div>
                      </details>
                    </div>
                  ))}
                </div>
              </Card>
            </>
          ) : null}
        </div>

        <div className="space-y-5">
          <Card>
            <CardHeader title="Suggested tasks" subtitle="Click to run a reproducible workflow" />
            <div className="space-y-2 p-3">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  disabled={busy}
                  onClick={() => void submit(suggestion)}
                  className="flex w-full items-start justify-between gap-2 rounded-md border border-line bg-canvas px-3 py-2.5 text-left text-xs leading-relaxed text-muted hover:border-primary/40 hover:text-ink disabled:opacity-50"
                >
                  <span>{suggestion}</span>
                  <ArrowRight className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
                </button>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader title="Boundary legend" />
            <div className="space-y-3 px-5 py-4 text-[11px] leading-relaxed text-muted">
              <p className="flex gap-2"><ShieldCheck className="h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" /><span><strong className="text-ink">Protected</strong> operations call the AgntID runtime before any state changes.</span></p>
              <p className="flex gap-2"><ShieldAlert className="h-3.5 w-3.5 shrink-0 text-warning" aria-hidden="true" /><span><strong className="text-ink">Local</strong> operations are application-scoped and are never shown as AgntID decisions.</span></p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
