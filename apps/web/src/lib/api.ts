import type {
  AuditEvent,
  DashboardResponse,
  Scenario,
  StatusResponse,
  TaskResponse,
  ToolInfo,
  WorkspaceData,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => ({}));
    const detail =
      typeof body === "object" && body !== null && "detail" in body
        ? String((body as { detail: unknown }).detail)
        : `Request failed (${response.status})`;
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const api = {
  status: () => request<StatusResponse>("/api/status"),
  dashboard: () => request<DashboardResponse>("/api/dashboard"),
  tools: () => request<ToolInfo[]>("/api/tools"),
  scenarios: () => request<Scenario[]>("/api/scenarios"),
  workspace: () => request<WorkspaceData>("/api/workspace"),
  events: (filters: { decision?: string; tool?: string; date?: string; task_id?: string } = {}) => {
    const params = new URLSearchParams();
    if (filters.decision) params.set("decision", filters.decision);
    if (filters.tool) params.set("tool", filters.tool);
    if (filters.date) params.set("date", filters.date);
    if (filters.task_id) params.set("task_id", filters.task_id);
    const query = params.toString();
    return request<AuditEvent[]>(`/api/events${query ? `?${query}` : ""}`);
  },
  task: (prompt: string) =>
    request<TaskResponse>("/api/tasks", {
      method: "POST",
      body: JSON.stringify({ prompt }),
    }),
  runScenario: (scenario: string) =>
    request<{
      scenario: string;
      expected: string;
      actual: { decisions: string[]; execution: string[]; summary: Record<string, number> };
      task_id: string;
      response: string;
    }>("/api/demo/run", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    }),
  unavailableDemo: () =>
    request<{
      task_id: string;
      decision: string;
      source: string;
      outbox_before: number;
      outbox_after: number;
      message: string;
    }>("/api/demo/unavailable", { method: "POST", body: JSON.stringify({}) }),
  resetWorkspace: () =>
    request<{ status: string; timestamp: string }>("/api/workspace/reset", {
      method: "POST",
      body: JSON.stringify({}),
    }),
  exportUrl: (format: "json" | "csv") => `${BASE}/api/export?format=${format}`,
};
