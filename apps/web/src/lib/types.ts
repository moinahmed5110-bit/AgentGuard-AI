export type Decision = "allow" | "deny" | "error" | "pending" | "local_allowed" | "validated" | "rejected" | "info";

export interface TimelineEvent {
  event_id: string;
  task_id: string;
  occurred_at: string;
  phase: string;
  tool: string;
  resource: string;
  action: string;
  decision_source: string;
  decision: string;
  reason: string;
  status: string;
  duration_ms: number;
  correlation_id: string;
  details: Record<string, unknown>;
}

export interface Receipt {
  task_id: string;
  tool: string;
  resource: string;
  action: string;
  decision: string;
  reason: string;
  correlation_id: string;
  provider_task_id: string;
  execution_status: string;
  timestamp: string;
  provider_fields: Record<string, unknown>;
  application_fields: Record<string, unknown>;
}

export interface SecuritySummary {
  tools_proposed: number;
  agntid_decisions: number;
  authorized: number;
  denied: number;
  errors: number;
  application_operations: number;
  operations_executed: number;
  operations_prevented: number;
}

export interface TaskResponse {
  task_id: string;
  prompt: string;
  provider: string;
  response: string;
  observations: Array<{ tool: string; outcome: string; reason?: string; result: unknown }>;
  timeline: TimelineEvent[];
  receipts: Receipt[];
  summary: SecuritySummary;
}

export interface RuntimeStatus {
  sdk_version: string;
  configured: boolean;
  enabled: boolean;
  reachable: boolean;
  tool_count: number;
  endpoint: string;
  message: string;
  checked_at: string;
}

export interface StatusResponse {
  agntid: RuntimeStatus;
  llm: { provider: string; label: string; configured: boolean };
  environment: Record<string, string>;
}

export interface ToolInfo {
  name: string;
  description: string;
  category: string;
  resource: string;
  action: string;
  boundary: string;
  side_effect: boolean;
  input_schema: Record<string, unknown>;
  example_args: Record<string, unknown>;
}

export interface DashboardResponse {
  status: RuntimeStatus;
  metrics: Record<string, number>;
  decisions: Array<{ decision: string; count: number }>;
  recent_tasks: Array<{ task_id: string; started: string; events: number; denied: number }>;
  tools: Array<{ name: string; category: string; boundary: string; action: string }>;
  workspace: Record<string, number>;
}

export interface AuditEvent extends TimelineEvent {
  seq: number;
}

export interface Scenario {
  id: string;
  title: string;
  prompt: string;
  expected: string;
  focus: string;
}

export interface WorkspaceData {
  drafts: Array<{ id: string; kind: string; subject: string; status: string; created_at: string }>;
  outbox: Array<{ id: string; recipient: string; subject: string; created_at: string }>;
  documents: Array<{ id: string; title: string; category: string; owner: string }>;
}
