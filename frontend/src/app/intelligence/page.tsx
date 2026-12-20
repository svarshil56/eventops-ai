"use client";

import { useState, type FormEvent } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { queryIntelligence } from "@/services/rag";
import type { IntelligenceQueryResponse } from "@/types/rag";

const QUICK_QUERIES = [
  "Compare registrations across all events.",
  "Which event has the highest number of registrations?",
  "What is the registration capacity utilisation for SYNAPSE?",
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
      subtitle="Allowlisted read-only SQL metrics via POST /api/intelligence/query"
    >
      <div className="space-y-5">
        <div className="flex flex-wrap gap-2">
          {QUICK_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              disabled={loading}
              onClick={() => void runQuery(q)}
              className="rounded-full border border-[var(--border-strong)] bg-white px-3.5 py-1.5 text-xs text-[#5e5b55] transition hover:border-[#c84b31] hover:text-[#171614] disabled:opacity-50"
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
            className="flex-1 rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-white px-4 py-2.5 text-sm text-[#171614] placeholder:text-[#8e8a82] focus:border-[#c84b31] focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="rounded-[var(--radius-control)] bg-[#171614] px-4 py-2.5 text-sm font-medium text-[#f6f4ef] transition hover:bg-[#c84b31] disabled:opacity-50"
          >
            {loading ? "Running…" : "Run Query"}
          </button>
        </form>

        {error ? (
          <div className="rounded-[var(--radius-card)] border border-[#9b2226]/25 bg-[#9b2226]/5 p-4 text-sm text-[#9b2226]">
            {error}
          </div>
        ) : data ? (
          <div className="space-y-4 rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-semibold uppercase tracking-wider text-[#c84b31]">
                Source: {data.source_type} · Status: {data.status}
              </span>
              {data.data_retrieved_at ? (
                <span className="tabular-nums font-mono text-[#2d6a4f]">
                  Retrieved: {data.data_retrieved_at}
                </span>
              ) : null}
            </div>
            <p className="text-sm text-[#171614]">{data.answer}</p>
            {data.warnings.length > 0 ? (
              <ul className="space-y-1 text-xs text-[#b45309]">
                {data.warnings.map((w) => (
                  <li key={w}>Note: {w}</li>
                ))}
              </ul>
            ) : null}
            {data.metrics.length > 0 ? (
              <div className="space-y-4">
                {typeof data.metrics[0].registration_count === "number" ? (
                  <div className="space-y-2.5 rounded-lg border border-[var(--border-subtle)] bg-[#f6f4ef] p-4">
                    <div className="text-[11px] font-medium uppercase tracking-wider text-[#8e8a82]">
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
                            <div className="flex justify-between text-[#171614]">
                              <span>{String(row.event_name ?? row.event_id ?? "Event")}</span>
                              <span className="tabular-nums font-mono">{val}</span>
                            </div>
                            <div className="h-1.5 w-full overflow-hidden rounded-full bg-black/[0.08]">
                              <div
                                className="h-full rounded-full bg-[#c84b31] transition-all duration-300"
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
                    <thead className="border-b border-[var(--border-subtle)] bg-[#f6f4ef] text-[#5e5b55]">
                      <tr>
                        {Object.keys(data.metrics[0]).map((col) => (
                          <th key={col} className="px-3 py-2 font-medium">
                            <button
                              type="button"
                              onClick={() => toggleSort(col)}
                              className="inline-flex items-center gap-1 hover:text-[#171614]"
                            >
                              {col}
                              {sortCol === col ? (
                                <span className="text-[#c84b31]">{sortAsc ? "↑" : "↓"}</span>
                              ) : null}
                            </button>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="tabular-nums divide-y divide-[var(--border-subtle)] text-[#171614]">
                      {sortedMetrics.map((row, i) => (
                        <tr key={i} className="transition hover:bg-[#f6f4ef]/70">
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
          <div className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-white p-6 text-sm text-[#5e5b55]">
            Select a quick query above or type a structured operational question. Results reflect
            actual backend responses — never fabricated client-side calculations.
          </div>
        )}
      </div>
    </AppShell>
  );
}
