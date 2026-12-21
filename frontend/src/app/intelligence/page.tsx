"use client";

import { useState, type FormEvent } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { queryIntelligence } from "@/services/rag";
import type { IntelligenceQueryResponse } from "@/types/rag";

const QUICK_QUERIES = [
  "Compare registrations across all events.",
  "Which event has the highest number of registrations?",
  "How many people have registered for Treasure Hunt?",
  "List events overview and venues.",
] as const;

export default function IntelligencePage() {
  const [question, setQuestion] = useState("");
  const [data, setData] = useState<IntelligenceQueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortAsc, setSortAsc] = useState(false);

  function toggleSort(col: string) {
    if (sortCol === col) {
      setSortAsc((prev) => !prev);
    } else {
      setSortCol(col);
      setSortAsc(false);
    }
  }

  const sortedMetrics = (() => {
    if (!data?.metrics.length) return [];
    if (!sortCol) return data.metrics;
    return [...data.metrics].sort((a, b) => {
      const va = a[sortCol];
      const vb = b[sortCol];
      const na = Number(va);
      const nb = Number(vb);
      const cmp =
        !Number.isNaN(na) && !Number.isNaN(nb)
          ? na - nb
          : String(va ?? "").localeCompare(String(vb ?? ""));
      return sortAsc ? cmp : -cmp;
    });
  })();

  async function runQuery(q: string) {
    const trimmed = q.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setError(null);
    setQuestion(trimmed);
    try {
      const resp = await queryIntelligence({ question: trimmed });
      setData(resp);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to query live intelligence API.");
      setData(null);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void runQuery(question);
  }

  return (
    <AppShell
      title="Live Intelligence"
      subtitle="Verified read-only SQL metrics from Neon PostgreSQL"
    >
      <div className="space-y-5">
        <div className="flex flex-wrap gap-2">
          {QUICK_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              disabled={loading}
              onClick={() => void runQuery(q)}
              className="rounded-full border border-[var(--border-strong)] bg-[#1B1B1B] px-3.5 py-1.5 text-xs text-[#D2D2D2] transition-colors hover:border-[#555555] hover:text-[#E3DAC9] disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask an operational question (counts, capacity, schedules, venues)…"
            className="flex-1 rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1B1B1B] px-4 py-2.5 text-sm text-[#E3DAC9] placeholder:text-[#969696] focus:border-[#FB3640] focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="rounded-[var(--radius-control)] bg-[#FB3640] px-4 py-2.5 text-sm font-semibold text-[#000F08] transition hover:bg-[#E52C36] disabled:opacity-50"
          >
            {loading ? "Running…" : "Run Query"}
          </button>
        </form>

        {error ? (
          <div className="rounded-[var(--radius-card)] border border-[#FB3640]/25 bg-[#FB3640]/5 p-4 text-sm text-[#FB3640]">
            {error}
          </div>
        ) : data ? (
          <div className="space-y-4 rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-semibold uppercase tracking-wider text-[#969696]">
                Source: {data.source_type} · Status: {data.status}
              </span>
              {data.data_retrieved_at ? (
                <span className="tabular-nums font-mono text-[#A6A6A6]">
                  Retrieved: {data.data_retrieved_at}
                </span>
              ) : null}
            </div>
            <p className="text-sm text-[#E3DAC9]">{data.answer}</p>
            {data.warnings.length > 0 ? (
              <ul className="space-y-1 text-xs text-[#D2D2D2]">
                {data.warnings.map((w) => (
                  <li key={w}>Note: {w}</li>
                ))}
              </ul>
            ) : null}
            {data.metrics.length > 0 ? (
              <div className="space-y-4">
                {typeof data.metrics[0].registration_count === "number" ? (
                  <div className="space-y-2.5 rounded-lg border border-[var(--border-subtle)] bg-[#000F08] p-4">
                    <div className="text-[11px] font-medium uppercase tracking-wider text-[#969696]">
                      Registration Comparison
                    </div>
                    {(() => {
                      const maxVal = Math.max(
                        1,
                        ...data.metrics.map((m) => Number(m.registration_count ?? 0)),
                      );
                      return data.metrics.map((row, idx) => {
                        const val = Number(row.registration_count ?? 0);
                        const pct = Math.min(100, (val / maxVal) * 100);
                        return (
                          <div key={idx} className="space-y-1 text-xs">
                            <div className="flex justify-between text-[#E3DAC9]">
                              <span>{String(row.event_name ?? row.event_id ?? "Event")}</span>
                              <span className="tabular-nums font-mono">{val}</span>
                            </div>
                            <div className="h-1.5 w-full overflow-hidden rounded-full bg-black/[0.08]">
                              <div
                                className="h-full rounded-full bg-[#FB3640] transition-all duration-300"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      });
                    })()}
                  </div>
                ) : null}
                <div className="overflow-x-auto rounded-lg border border-[var(--border-subtle)]">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-[var(--border-subtle)] bg-[#000F08] text-[#D2D2D2]">
                      <tr>
                        {Object.keys(data.metrics[0]).map((col) => (
                          <th key={col} className="px-3 py-2 font-medium">
                            <button
                              type="button"
                              onClick={() => toggleSort(col)}
                              className="inline-flex items-center gap-1 hover:text-[#E3DAC9]"
                            >
                              {col}
                              {sortCol === col ? (
                                <span className="text-[#FB3640]">{sortAsc ? "↑" : "↓"}</span>
                              ) : null}
                            </button>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="tabular-nums divide-y divide-[var(--border-subtle)] text-[#E3DAC9]">
                      {sortedMetrics.map((row, i) => (
                        <tr key={i} className="transition hover:bg-[#000F08]/70">
                          {Object.keys(data.metrics[0]).map((col) => (
                            <td key={col} className="px-3 py-2 font-mono">
                              {String(row[col] ?? "—")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : null}
          </div>
        ) : (
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B] p-6 text-sm text-[#D2D2D2]">
            Select a quick query above or type a structured operational question. Results reflect
            actual backend responses — never fabricated client-side calculations.
          </div>
        )}
      </div>
    </AppShell>
  );
}
