"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { CommandPalette } from "@/components/ui/CommandPalette";
import { ActivityIndicator } from "@/components/layout/ActivityIndicator";
import {
  IconActivity,
  IconBell,
  IconBook,
  IconDatabase,
  IconOverview,
  IconSpark,
} from "@/components/ui/Icons";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: IconOverview },
  { href: "/chat", label: "AI Assistant", icon: IconSpark },
  { href: "/knowledge", label: "Knowledge Base", icon: IconBook },
  { href: "/intelligence", label: "Live Intelligence", icon: IconDatabase },
  { href: "/alerts", label: "Alerts", icon: IconBell },
  { href: "/status", label: "System Status", icon: IconActivity },
] as const;

interface AppShellProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
}

export function AppShell({ title, subtitle, actions, children }: AppShellProps) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="flex min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Desktop Collapsible Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-[var(--border-subtle)] bg-[var(--bg-sidebar)] transition-[width] duration-200 md:flex md:flex-col ${
          collapsed ? "w-16" : "w-60"
        }`}
      >
        <div
          className={`flex h-16 items-center border-b border-[var(--border-subtle)] ${
            collapsed ? "justify-center px-2" : "justify-between px-4"
          }`}
        >
          <Link href="/" className="flex items-center gap-2.5" title="EventOps AI">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-sky-500/15 text-sky-400 ring-1 ring-inset ring-sky-400/25">
              <IconSpark className="h-3.5 w-3.5" />
            </div>
            {!collapsed ? (
              <div className="leading-tight">
                <div className="text-sm font-semibold tracking-tight text-zinc-100">
                  EventOps AI
                </div>
                <div className="text-[10px] tracking-wide text-zinc-500">Intelligence Layer</div>
              </div>
            ) : null}
          </Link>
        </div>

        <nav aria-label="Main navigation" className="flex-1 space-y-0.5 p-2.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? item.label : undefined}
                className={`flex items-center rounded-lg py-2 text-[13px] transition duration-150 ${
                  collapsed ? "justify-center px-2" : "gap-2.5 px-3"
                } ${
                  active
                    ? "bg-white/[0.07] font-medium text-white ring-1 ring-inset ring-white/[0.08]"
                    : "text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-100"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-sky-400" : "text-zinc-500"}`} />
                {!collapsed ? <span className="truncate">{item.label}</span> : null}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-[var(--border-subtle)] p-2.5">
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            className="flex w-full items-center justify-center rounded-lg px-2 py-1.5 text-[11px] text-zinc-500 transition hover:bg-white/[0.04] hover:text-zinc-200"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "»" : "Collapse sidebar"}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="w-64 border-r border-[var(--border-strong)] bg-[var(--bg-sidebar)] p-4">
            <div className="mb-4 flex items-center justify-between">
              <span className="text-sm font-semibold text-white">EventOps AI</span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded px-2 py-1 text-xs text-zinc-400 hover:bg-white/[0.06] hover:text-white"
              >
                Close
              </button>
            </div>
            <nav aria-label="Mobile navigation" className="space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm ${
                      active
                        ? "bg-white/[0.08] font-medium text-white"
                        : "text-zinc-400 hover:bg-white/[0.04] hover:text-white"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
          <button
            type="button"
            aria-label="Dismiss navigation overlay"
            className="flex-1 bg-black/60"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      ) : null}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)]/85 px-6 backdrop-blur-md">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-white/10 px-2.5 py-1.5 text-xs text-zinc-300 hover:bg-white/[0.05] md:hidden"
              aria-label="Open navigation menu"
            >
              Menu
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-[16px] font-semibold tracking-tight text-white">
                {title}
              </h1>
              {subtitle ? (
                <p className="truncate text-[11px] text-zinc-400">{subtitle}</p>
              ) : null}
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <ActivityIndicator />
            <CommandPalette />
            {actions}
          </div>
        </header>
        <main className="animate-fade-in-up mx-auto w-full max-w-6xl flex-1 px-6 py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
