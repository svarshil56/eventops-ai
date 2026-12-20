"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { ClerkUserControl } from "@/components/auth/ClerkUserControl";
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
    <div className="flex min-h-screen text-[var(--text-primary)]">
      {/* Desktop Collapsible Midnight Plum Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-[var(--border-subtle)] bg-[var(--bg-sidebar)]/95 backdrop-blur-xl transition-[width] duration-200 md:flex md:flex-col ${
          collapsed ? "w-16" : "w-64"
        }`}
      >
        <div
          className={`flex h-16 items-center border-b border-[var(--border-subtle)] ${
            collapsed ? "justify-center px-2" : "justify-between px-5"
          }`}
        >
          <Link href="/" className="flex items-center gap-3" title="EventOps AI">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#d48374]/35 bg-gradient-to-br from-[#d48374]/25 to-[#281f35] text-[#f4eff8] shadow-[0_0_20px_rgba(212,131,116,0.18)]">
              <IconSpark className="h-4 w-4 text-[#e09688]" />
            </div>
            {!collapsed ? (
              <div className="leading-tight">
                <div className="text-[15px] font-semibold tracking-tight text-[#f4eff8]">
                  EventOps<span className="text-[#d48374]">.</span>
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] text-[#827592]">
                  i.Fest Studio
                </div>
              </div>
            ) : null}
          </Link>
        </div>

        <nav aria-label="Main navigation" className="flex-1 space-y-1 p-3">
          {!collapsed ? (
            <div className="px-3 pb-1.5 pt-1 text-[10px] font-medium uppercase tracking-[0.18em] text-[#827592]">
              Workspace
            </div>
          ) : null}
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? item.label : undefined}
                className={`group flex items-center rounded-lg py-2 text-[13px] transition duration-150 ${
                  collapsed ? "justify-center px-2" : "gap-3 px-3"
                } ${
                  active
                    ? "bg-[#221a2d] font-medium text-[#f4eff8] ring-1 ring-inset ring-[#d48374]/30 shadow-[0_1px_0_rgba(255,255,255,0.04)_inset]"
                    : "text-[#b8adc5] hover:bg-[#1a1423] hover:text-[#f4eff8]"
                }`}
              >
                <Icon
                  className={`h-4 w-4 transition ${
                    active ? "text-[#d48374]" : "text-[#827592] group-hover:text-[#e09688]"
                  }`}
                />
                {!collapsed ? <span className="truncate">{item.label}</span> : null}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-[var(--border-subtle)] p-3">
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            className="flex w-full items-center justify-center rounded-lg px-2 py-1.5 text-[11px] text-[#827592] transition hover:bg-[#1a1423] hover:text-[#f4eff8]"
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
              <span className="text-sm font-semibold text-[#f4eff8]">
                EventOps<span className="text-[#d48374]">.</span>
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded px-2 py-1 text-xs text-[#b8adc5] hover:bg-[#221a2d]"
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
                        ? "bg-[#221a2d] font-medium text-[#f4eff8] ring-1 ring-inset ring-[#d48374]/30"
                        : "text-[#b8adc5] hover:bg-[#1a1423]"
                    }`}
                  >
                    <Icon className={`h-4 w-4 ${active ? "text-[#d48374]" : "text-[#827592]"}`} />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
          <button
            type="button"
            aria-label="Dismiss navigation overlay"
            className="flex-1 bg-black/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      ) : null}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-[#0f0b14]/80 px-6 backdrop-blur-xl">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-[var(--border-strong)] bg-[#1a1423] px-2.5 py-1.5 text-xs text-[#f4eff8] md:hidden"
              aria-label="Open navigation menu"
            >
              Menu
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-[16px] font-semibold tracking-tight text-[#f4eff8]">
                {title}
              </h1>
              {subtitle ? (
                <p className="truncate text-[11px] text-[#b8adc5]">{subtitle}</p>
              ) : null}
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <ActivityIndicator />
            <CommandPalette />
            {actions}
            <ClerkUserControl />
          </div>
        </header>
        <main className="animate-fade-in-up mx-auto w-full max-w-6xl flex-1 px-6 py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
