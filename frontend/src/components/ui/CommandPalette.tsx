"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { IconSearch } from "./Icons";

const COMMANDS = [
  { label: "Go to Overview", hint: "Command centre", href: "/" },
  { label: "Open AI Assistant", hint: "Ask SQL + RAG questions", href: "/chat" },
  { label: "Browse Knowledge Base", hint: "Search & upload docs", href: "/knowledge" },
  { label: "Open Live Intelligence", hint: "Operational SQL metrics", href: "/intelligence" },
  { label: "View Alerts", hint: "Capacity warnings", href: "/alerts" },
  { label: "Check System Status", hint: "Service readiness", href: "/status" },
] as const;

export function CommandPalette() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const filtered = COMMANDS.filter((c) =>
    `${c.label} ${c.hint}`.toLowerCase().includes(query.trim().toLowerCase()),
  );

  function go(href: string) {
    setOpen(false);
    setQuery("");
    router.push(href);
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="hidden items-center gap-2 rounded-[var(--radius-control)] border border-[var(--border-subtle)] bg-white/80 px-3 py-1.5 text-xs text-[#5e5b55] transition hover:border-[var(--border-strong)] hover:text-[#171614] sm:inline-flex"
        aria-label="Open command palette"
      >
        <IconSearch className="h-3.5 w-3.5" />
        <span>Jump to…</span>
        <kbd className="rounded border border-black/10 bg-[#f6f4ef] px-1.5 py-0.5 font-mono text-[10px] text-[#5e5b55]">
          ⌘K
        </kbd>
      </button>

      {open ? (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-[#171614]/35 px-4 pt-[16vh] backdrop-blur-[2px]"
          role="dialog"
          aria-modal="true"
          aria-label="Command Palette"
          onClick={() => setOpen(false)}
        >
          <div
            className="animate-fade-in-up w-full max-w-lg overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-strong)] bg-white shadow-[var(--shadow-soft)]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2.5 border-b border-[var(--border-subtle)] px-4 py-3">
              <IconSearch className="h-4 w-4 text-[#8e8a82]" />
              <input
                autoFocus
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Type a command or page…"
                className="w-full bg-transparent text-sm text-[#171614] placeholder:text-[#8e8a82] focus:outline-none"
              />
            </div>
            <ul className="max-h-72 overflow-y-auto p-1.5">
              {filtered.length === 0 ? (
                <li className="px-3 py-6 text-center text-xs text-[#8e8a82]">
                  No matching commands.
                </li>
              ) : (
                filtered.map((cmd) => (
                  <li key={cmd.href}>
                    <button
                      type="button"
                      onClick={() => go(cmd.href)}
                      className="flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm text-[#171614] transition hover:bg-[#f6f4ef]"
                    >
                      <span>{cmd.label}</span>
                      <span className="text-xs text-[#8e8a82]">{cmd.hint}</span>
                    </button>
                  </li>
                ))
              )}
            </ul>
          </div>
        </div>
      ) : null}
    </>
  );
}
