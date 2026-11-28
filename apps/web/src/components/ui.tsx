import type { ReactNode } from "react";

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={`rounded-lg border border-line bg-surface ${className}`}>
      {children}
    </div>
  );
}

export function CardHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
      <div>
        <h2 className="text-sm font-semibold tracking-tight text-ink">{title}</h2>
        {subtitle ? <p className="mt-1 text-xs text-muted">{subtitle}</p> : null}
      </div>
      {action}
    </div>
  );
}

export function Badge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: "neutral" | "success" | "warning" | "denied" | "primary";
}) {
  const tones: Record<string, string> = {
    neutral: "border-line bg-elevated text-muted",
    success: "border-success/25 bg-success/10 text-success",
    warning: "border-warning/25 bg-warning/10 text-warning",
    denied: "border-denied/25 bg-denied/10 text-denied",
    primary: "border-primary/25 bg-primary/10 text-primary",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wide ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function DecisionBadge({ decision }: { decision: string }) {
  if (decision === "allow") return <Badge tone="success">allowed</Badge>;
  if (decision === "deny") return <Badge tone="denied">denied</Badge>;
  if (decision === "error") return <Badge tone="warning">error</Badge>;
  if (decision === "local_allowed") return <Badge>local</Badge>;
  if (decision === "pending") return <Badge tone="warning">pending</Badge>;
  return <Badge>{decision}</Badge>;
}

export function StatusDot({ active, tone = "primary" }: { active: boolean; tone?: "primary" | "success" | "denied" }) {
  const color = !active
    ? "bg-muted"
    : tone === "success"
      ? "bg-success"
      : tone === "denied"
        ? "bg-denied"
        : "bg-primary";
  return <span className={`inline-block h-2 w-2 rounded-full ${color}`} aria-hidden="true" />;
}

export function PageHeader({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div>
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-primary">{eyebrow}</p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">{title}</h1>
        <p className="mt-1 max-w-2xl text-sm leading-relaxed text-muted">{description}</p>
      </div>
      {action}
    </header>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      <p className="text-sm font-medium text-ink">{title}</p>
      <p className="max-w-sm text-xs leading-relaxed text-muted">{description}</p>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-denied/25 bg-denied/5 px-4 py-3 text-xs text-denied">
      {message}
    </div>
  );
}

export function Metric({
  label,
  value,
  tone = "ink",
}: {
  label: string;
  value: string | number;
  tone?: "ink" | "success" | "denied" | "warning" | "primary";
}) {
  const tones: Record<string, string> = {
    ink: "text-ink",
    success: "text-success",
    denied: "text-denied",
    warning: "text-warning",
    primary: "text-primary",
  };
  return (
    <div className="px-5 py-4">
      <p className="font-mono text-[10px] uppercase tracking-wider text-muted">{label}</p>
      <p className={`mt-2 text-2xl font-semibold tabular-nums ${tones[tone]}`}>{value}</p>
    </div>
  );
}

export function Mono({ children }: { children: ReactNode }) {
  return <span className="font-mono text-xs text-muted">{children}</span>;
}
