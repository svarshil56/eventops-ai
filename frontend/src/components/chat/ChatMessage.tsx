"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import type { ChatTurn } from "@/types/rag";
import { AnswerCitation } from "./AnswerCitation";
import { SourceCitation } from "./SourceCitation";

interface ChatMessageProps {
  turn: ChatTurn;
  onRetry?: () => void;
}

const SOURCE_LABELS: Record<string, { label: string; tone: "info" | "success" | "neutral" }> = {
  database: { label: "Live Database", tone: "success" },
  document: { label: "Document Evidence", tone: "info" },
  combined: { label: "Combined Sources", tone: "info" },
  unsupported: { label: "Unsupported", tone: "neutral" },
};

export function ChatMessage({ turn, onRetry }: ChatMessageProps) {
  const [copied, setCopied] = useState(false);
  const isUser = turn.role === "user";
  const isConflict = turn.status === "CONFLICTING_EVIDENCE" || turn.conflictDetected;
  const isAbstained = turn.status === "INSUFFICIENT_EVIDENCE";

  const badgeMeta = turn.error
    ? { label: "Error", tone: "danger" as const }
    : isConflict
      ? { label: "Conflicting Sources", tone: "warning" as const }
      : isAbstained
        ? { label: "Insufficient Evidence", tone: "neutral" as const }
        : turn.sourceType
          ? (SOURCE_LABELS[turn.sourceType] ?? { label: "Assistant", tone: "neutral" as const })
          : { label: "Assistant", tone: "neutral" as const };

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(turn.error ?? turn.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API unavailable in restricted contexts.
    }
  }

  return (
    <div className={`animate-fade-in-up flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`w-full max-w-3xl rounded-[var(--radius-card)] border p-4 text-[13.5px] leading-relaxed ${
          isUser
            ? "border-sky-400/20 bg-sky-500/10 text-zinc-100"
            : turn.error
              ? "border-rose-400/25 bg-rose-500/10 text-rose-200"
              : "border-white/[0.08] bg-[var(--bg-surface)] text-zinc-200"
        }`}
      >
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          {isUser ? (
            <span className="text-[11px] font-medium text-sky-300">You</span>
          ) : (
            <Badge tone={badgeMeta.tone}>{badgeMeta.label}</Badge>
          )}
          <div className="flex items-center gap-3">
            {turn.dataRetrievedAt ? (
              <span className="tabular-nums font-mono text-[10px] text-emerald-400">
                {turn.dataRetrievedAt}
              </span>
            ) : null}
            {!isUser ? (
              <div className="flex items-center gap-2.5">
                {turn.error && onRetry ? (
                  <button
                    type="button"
                    onClick={onRetry}
                    className="text-[11px] font-medium text-sky-400 transition hover:text-sky-300"
                  >
                    Retry
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => void handleCopy()}
                  className="text-[11px] text-zinc-500 transition hover:text-zinc-200"
                >
                  {copied ? "Copied" : "Copy"}
                </button>
              </div>
            ) : null}
          </div>
        </div>

        <p className="whitespace-pre-wrap">{turn.error ?? turn.content}</p>

        {turn.metrics && turn.metrics.length > 0 ? (
          <div className="mt-3 overflow-x-auto rounded-lg border border-white/[0.08] bg-black/30">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-white/[0.08] text-zinc-400">
                <tr>
                  {Object.keys(turn.metrics[0]).map((col) => (
                    <th key={col} className="px-3 py-2 font-medium">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="tabular-nums divide-y divide-white/[0.05] text-zinc-200">
                {turn.metrics.map((row, i) => (
                  <tr key={i} className="hover:bg-white/[0.02]">
                    {Object.keys(turn.metrics![0]).map((col) => (
                      <td key={col} className="px-3 py-2 font-mono">
                        {String(row[col] ?? "—")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}

        {turn.warnings && turn.warnings.length > 0 ? (
          <ul className="mt-3 space-y-1 text-xs text-amber-300/90">
            {turn.warnings.map((warning) => (
              <li key={warning}>Note: {warning}</li>
            ))}
          </ul>
        ) : null}

        {turn.answerCitations && turn.answerCitations.length > 0 ? (
          <div className="mt-3 space-y-2">
            {turn.answerCitations.map((citation) => (
              <AnswerCitation key={citation.chunk_id} citation={citation} />
            ))}
          </div>
        ) : null}

        {turn.citations && turn.citations.length > 0 ? (
          <div className="mt-3 space-y-2">
            {turn.citations.map((citation) => (
              <SourceCitation key={citation.chunk_id} citation={citation} />
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}
