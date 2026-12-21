"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { ClerkUserControl } from "@/components/auth/ClerkUserControl";
import { CommandPalette } from "@/components/ui/CommandPalette";
import { SaarthiLogo } from "@/components/ui/SaarthiLogo";
import { SAARTHI_NAME, SAARTHI_TAGLINE } from "@/lib/branding";
import { IconOverview, IconSpark } from "@/components/ui/Icons";

const NAV_ITEMS = [
  { href: "/", label: "Festival Dashboard", icon: IconOverview },
  { href: "/chat", label: "SAARTHI", icon: IconSpark },
] as const;

interface AppShellProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
  viewport?: boolean;
}

export function AppShell({ title, subtitle, actions, children, viewport = false }: AppShellProps) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className={`flex text-[var(--text-primary)] ${viewport ? "chat-viewport min-h-0 overflow-hidden" : "min-h-screen"}`}>
      {/* Desktop workspace navigation */}
      <aside
        className={`sticky top-0 hidden shrink-0 flex-col border-r border-[var(--border-subtle)] bg-[var(--bg-sidebar)]/95 backdrop-blur-xl transition-[width] duration-200 md:flex ${viewport ? "h-full overflow-hidden" : "h-screen"} ${
          collapsed ? "w-16" : "w-64"
        }`}
      >
        <div
          className={`flex shrink-0 items-center border-b border-[var(--border-subtle)] ${viewport ? "h-14 sm:h-16" : "h-[76px]"} ${
            collapsed ? "justify-center px-2" : "justify-between px-5"
          }`}
        >
          <Link href="/" className="flex items-center gap-3" title={SAARTHI_NAME}>
            <SaarthiLogo size={40} />
            {!collapsed ? (
              <div className="leading-tight">
                <div className="text-[15px] font-bold tracking-tight text-[#E3DAC9]">
                  {SAARTHI_NAME}<span className="text-[#FB3640]">.</span>
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] text-[#969696]">
                  {SAARTHI_TAGLINE}
                </div>
              </div>
            ) : null}
          </Link>
        </div>

        <nav aria-label="Main navigation" className="flex-1 space-y-1.5 p-3 pt-6">
          {!collapsed ? (
            <div className="px-3 pb-1.5 pt-1 text-[10px] font-medium uppercase tracking-[0.18em] text-[#969696]">
              Explore
            </div>
          ) : null}
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? item.label : undefined}
                aria-current={active ? "page" : undefined}
                className={`group relative flex items-center rounded-lg py-2 text-[13px] transition-colors duration-150 ${
                  collapsed ? "justify-center px-2" : "gap-3 px-3"
                } ${
                  active
                    ? "bg-[#252525] font-semibold text-[#E3DAC9]"
                    : "text-[#D2D2D2] hover:bg-[#252525] hover:text-[#E3DAC9]"
                }`}
              >
                {active ? (
                  <span
                    aria-hidden="true"
                    className="absolute bottom-1.5 left-0 top-1.5 w-0.5 rounded-full bg-[#FB3640]"
                  />
                ) : null}
                {item.href === "/chat" ? (
                  <SaarthiLogo size={20} className="rounded-md" />
                ) : (
                  <Icon
                    className={`h-4 w-4 transition ${
                      active ? "text-[#FB3640]" : "text-[#969696] group-hover:text-[#E3DAC9]"
                    }`}
                  />
                )}
                {!collapsed ? <span className="truncate">{item.label}</span> : null}
              </Link>
            );
          })}
        </nav>

        {!collapsed ? (
          <div className="mx-3 mb-3 rounded-2xl border border-[#303030] bg-[#252525] p-3.5 [@media(max-height:480px)]:hidden">
            <div className="flex items-center gap-2 text-[11px] font-semibold text-[#E3DAC9]">
              <span className="h-2 w-2 rounded-full bg-[#A6A6A6]" />
              i.FEST 2026
            </div>
            <p className="mt-1.5 text-[10px] leading-relaxed text-[#D2D2D2]">
              Your i.FEST Companion
            </p>
          </div>
        ) : null}
        <div className="border-t border-[var(--border-subtle)] p-3">
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            className="flex w-full items-center justify-center rounded-lg px-2 py-2 text-[11px] font-medium text-[#969696] transition hover:bg-[#252525] hover:text-[#E3DAC9]"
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
              <span className="flex items-center gap-2 text-sm font-semibold text-[#E3DAC9]">
                <SaarthiLogo size={32} />
                {SAARTHI_NAME}<span className="text-[#FB3640]">.</span>
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded px-2 py-1 text-xs text-[#D2D2D2] hover:bg-[#252525]"
              >
                Close
              </button>
            </div>
            <nav aria-label="Mobile navigation" className="space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href || pathname.startsWith(item.href + "/");
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    aria-current={active ? "page" : undefined}
                    className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm ${
                      active
                        ? "bg-[#252525] font-medium text-[#E3DAC9]"
                        : "text-[#D2D2D2] hover:bg-[#1B1B1B]"
                    }`}
                  >
                    {item.href === "/chat" ? (
                      <SaarthiLogo size={20} className="rounded-md" />
                    ) : (
                      <Icon className={`h-4 w-4 ${active ? "text-[#FB3640]" : "text-[#969696]"}`} />
                    )}
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>
          <button
            type="button"
            aria-label="Dismiss navigation overlay"
            className="flex-1 bg-[#0A0A0A]/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      ) : null}

      {/* Main Content */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <header className={`sticky top-0 z-20 flex shrink-0 items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-[#141414]/90 px-4 backdrop-blur-xl sm:px-7 ${viewport ? "h-14 sm:h-16" : "h-[76px]"}`}>
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1B1B1B] px-3 py-2 text-xs font-medium text-[#E3DAC9] md:hidden"
              aria-label="Open navigation menu"
            >
              Menu
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-[15px] font-semibold tracking-tight text-[#E3DAC9] sm:text-base">
                {title}
              </h1>
              {subtitle ? (
                <p className="hidden truncate text-[11px] text-[#D2D2D2] sm:block">{subtitle}</p>
              ) : null}
            </div>
          </div>
          <div className="flex items-center gap-2 sm:gap-2.5">
            <CommandPalette />
            {actions}
            <ClerkUserControl />
          </div>
        </header>
        <main className={`mx-auto w-full max-w-7xl flex-1 px-4 sm:px-7 ${viewport ? "flex min-h-0 flex-col overflow-hidden py-2 sm:py-3" : "animate-fade-in-up py-6 sm:py-8"}`}>
          {children}
        </main>
        <footer className={`shrink-0 border-t border-[var(--border-subtle)] px-4 text-center text-xs text-[#969696] sm:px-7 ${viewport ? "py-2" : "py-4"}`}>
          Made by{" "}
          <a href="https://varshilshah.vercel.app/" target="_blank" rel="noopener noreferrer" className="font-medium text-[#E3DAC9] hover:text-[#FB3640]">
            Varshil Shah
          </a>
        </footer>
      </div>
    </div>
  );
}
