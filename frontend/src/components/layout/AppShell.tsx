"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { ActivityIndicator } from "@/components/layout/ActivityIndicator";
import { CommandPalette } from "@/components/ui/CommandPalette";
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
      {/* Desktop Collapsible Linen Sidebar */}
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
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-[#171614] text-[#f6f4ef]">
              <IconSpark className="h-3.5 w-3.5" />
            </div>
            {!collapsed ? (
              <div className="leading-tight">
                <div className="text-sm font-semibold tracking-tight text-[#171614]">
                  EventOps<span className="text-[#c84b31]">.</span>
                </div>
                <div className="text-[10px] tracking-wide text-[#8e8a82]">Operations Studio</div>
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
                    ? "bg-white font-medium text-[#171614] shadow-[0_1px_2px_rgba(23,22,20,0.06)] ring-1 ring-inset ring-black/[0.06]"
                    : "text-[#5e5b55] hover:bg-black/[0.04] hover:text-[#171614]"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-[#c84b31]" : "text-[#8e8a82]"}`} />
                {!collapsed ? <span className="truncate">{item.label}</span> : null}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-[var(--border-subtle)] p-2.5">
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            className="flex w-full items-center justify-center rounded-lg px-2 py-1.5 text-[11px] text-[#8e8a82] transition hover:bg-black/[0.04] hover:text-[#171614]"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "»" : "Collapse rail"}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="w-64 border-r border-[var(--border-strong)] bg-[var(--bg-sidebar)] p-4">
            <div className="mb-4 flex items-center justify-between">
              <span className="text-sm font-semibold text-[#171614]">
                EventOps<span className="text-[#c84b31]">.</span>
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded px-2 py-1 text-xs text-[#5e5b55] hover:bg-black/[0.05]"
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
                        ? "bg-white font-medium text-[#171614]"
                        : "text-[#5e5b55] hover:bg-black/[0.04]"
                    }`}
                  >
                    <Icon className={`h-4 w-4 ${active ? "text-[#c84b31]" : "text-[#8e8a82]"}`} />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
          <button
            type="button"
            aria-label="Dismiss navigation overlay"
            className="flex-1 bg-[#171614]/30"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      ) : null}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-[#f6f4ef]/88 px-6 backdrop-blur-md">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-[var(--border-strong)] bg-white px-2.5 py-1.5 text-xs text-[#171614] md:hidden"
              aria-label="Open navigation menu"
            >
              Menu
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-[16px] font-semibold tracking-tight text-[#171614]">
                {title}
              </h1>
              {subtitle ? (
                <p className="truncate text-[11px] text-[#5e5b55]">{subtitle}</p>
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
