"use client";

import { useEffect, useState } from "react";
import { ChevronDown, KeyRound, Wrench } from "lucide-react";
import { api } from "@/lib/api";
import type { StatusResponse, ToolInfo } from "@/lib/types";
import { Badge, Card, CardHeader, EmptyState, ErrorState, PageHeader } from "@/components/ui";

export default function ToolsPage() {
  const [tools, setTools] = useState<ToolInfo[]>([]);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.tools(), api.status()])
      .then(([toolList, statusValue]) => {
        setTools(toolList);
        setStatus(statusValue);
      })
      .catch((reason: Error) => setError(reason.message));
  }, []);

  const categories = Array.from(new Set(tools.map((tool) => tool.category)));

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="Capabilities / Registry"
        title="Permissions & tools"
        description="Typed tool registry with explicit execution boundaries. Classification shown here is application metadata, not a claimed provider permission state."
      />

      {error ? <div className="mb-4"><ErrorState message={error} /></div> : null}

      <Card className="mb-5">
        <div className="flex flex-col gap-4 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <KeyRound className="h-4 w-4 text-primary" aria-hidden="true" />
            <div>
              <p className="text-sm font-semibold text-ink">Runtime connection</p>
              <p className="mt-0.5 font-mono text-[11px] text-muted">
                {status?.agntid.endpoint ?? "checking…"} · {status?.agntid.message ?? "checking…"}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Badge tone={status?.agntid.reachable ? "success" : "warning"}>
              {status?.agntid.reachable ? "runtime reachable" : "runtime unreachable"}
            </Badge>
            <Badge tone="primary">SDK {status?.agntid.sdk_version ?? "—"}</Badge>
            <Badge>{status?.agntid.tool_count ?? 0} runtime tools</Badge>
          </div>
        </div>
      </Card>

      {categories.length === 0 ? (
        <Card><EmptyState title="Loading tools" description="Fetching the registered tool definitions." /></Card>
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          {categories.map((category) => (
            <Card key={category}>
              <CardHeader title={category} subtitle={`${tools.filter((tool) => tool.category === category).length} registered tools`} />
              <div className="divide-y divide-line">
                {tools.filter((tool) => tool.category === category).map((tool) => (
                  <details key={tool.name} className="group px-5 py-4">
                    <summary className="flex cursor-pointer list-none items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <Wrench className="h-3.5 w-3.5 text-muted" aria-hidden="true" />
                          <span className="font-mono text-xs text-ink">{tool.name}</span>
                          <Badge tone={tool.boundary === "agntid" ? "primary" : "neutral"}>{tool.boundary}</Badge>
                          <Badge>{tool.action}</Badge>
                        </div>
                        <p className="mt-2 text-xs leading-relaxed text-muted">{tool.description}</p>
                      </div>
                      <ChevronDown className="mt-1 h-3.5 w-3.5 shrink-0 text-muted transition-transform group-open:rotate-180" aria-hidden="true" />
                    </summary>
                    <div className="mt-3 grid gap-3 rounded-md border border-line bg-canvas p-3 sm:grid-cols-2">
                      <div>
                        <p className="font-mono text-[10px] uppercase text-muted">Resource</p>
                        <p className="mt-1 font-mono text-[11px] text-ink">{tool.resource}</p>
                        <p className="mt-2 font-mono text-[10px] uppercase text-muted">Side effect</p>
                        <p className="mt-1 text-[11px] text-ink">{tool.side_effect ? "Yes" : "No"}</p>
                      </div>
                      <div>
                        <p className="font-mono text-[10px] uppercase text-muted">Input schema</p>
                        <pre className="mt-1 overflow-x-auto whitespace-pre-wrap font-mono text-[10px] leading-relaxed text-ink">
                          {JSON.stringify(tool.input_schema, null, 2)}
                        </pre>
                      </div>
                    </div>
                  </details>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
