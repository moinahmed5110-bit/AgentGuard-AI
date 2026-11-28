"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  FlaskConical,
  Gauge,
  LayoutList,
  Menu,
  ScrollText,
  Settings,
  ShieldCheck,
  TerminalSquare,
  X,
} from "lucide-react";

const NAV = [
  { href: "/", label: "Overview", icon: Gauge },
  { href: "/workspace", label: "AI Workspace", icon: TerminalSquare },
  { href: "/timeline", label: "Authorization Timeline", icon: Activity },
  { href: "/tools", label: "Permissions & Tools", icon: ShieldCheck },
  { href: "/lab", label: "Security Lab", icon: FlaskConical },
  { href: "/audit", label: "Audit Explorer", icon: ScrollText },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-3 border-b border-line px-5">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-primary/30 bg-primary/10">
          <ShieldCheck className="h-4 w-4 text-primary" aria-hidden="true" />
        </div>
        {!collapsed ? (
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold tracking-tight text-ink">AgentGuard AI</p>
            <p className="truncate font-mono text-[10px] text-muted">Authorized Actions</p>
          </div>
        ) : null}
      </div>

      <nav aria-label="Primary" className="flex-1 space-y-1 overflow-y-auto px-3 py-5">
        {NAV.map((item) => {
          const Icon = item.icon;
          const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              title={collapsed ? item.label : undefined}
              aria-current={active ? "page" : undefined}
              className={`flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors ${
                active
                  ? "bg-primary/10 text-primary"
                  : "text-muted hover:bg-elevated hover:text-ink"
              } ${collapsed ? "justify-center" : ""}`}
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              {!collapsed ? <span className="truncate">{item.label}</span> : null}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-line px-5 py-4">
        {!collapsed ? (
          <div className="flex items-start gap-2">
            <LayoutList className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted" aria-hidden="true" />
            <p className="font-mono text-[10px] leading-relaxed text-muted">
              Synthetic workspace<br />Challenge 01 · 2026
            </p>
          </div>
        ) : null}
        <button
          type="button"
          onClick={() => setCollapsed((value) => !value)}
          className="mt-3 hidden w-full items-center justify-center gap-2 rounded-md border border-line px-2 py-1.5 text-[11px] text-muted hover:border-primary/40 hover:text-primary lg:flex"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
          {!collapsed ? "Collapse" : null}
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen">
      <aside
        className={`hidden shrink-0 border-r border-line bg-sidebar transition-[width] duration-200 lg:block ${
          collapsed ? "w-[72px]" : "w-[248px]"
        }`}
      >
        <div className="sticky top-0 h-screen">{sidebar}</div>
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            className="absolute inset-0 bg-black/70"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="absolute inset-y-0 left-0 w-[260px] border-r border-line bg-sidebar">
            {sidebar}
          </aside>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex h-14 items-center justify-between border-b border-line bg-canvas px-4 lg:hidden">
          <span className="text-sm font-semibold text-ink">AgentGuard AI</span>
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="rounded-md border border-line p-2 text-muted"
            aria-label="Open navigation"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-7 lg:px-9 lg:py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
