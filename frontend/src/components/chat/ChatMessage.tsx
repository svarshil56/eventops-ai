"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { IconSpark } from "@/components/ui/Icons";
import type { ChatTurn } from "@/types/rag";
import { AnswerCitation } from "./AnswerCitation";
import { MarkdownMessage } from "./MarkdownMessage";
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
      // Clipboard unavailable.
    }
  }

  if (isUser) {
    return (
      <div className="animate-fade-in-up flex justify-end">
        <div className="max-w-[82%] rounded-2xl rounded-br-md border border-[#303030] bg-[#1B1B1B] px-4 py-2.5 text-[14px] leading-relaxed text-[#E3DAC9] shadow-[0_2px_12px_rgba(0,15,8,0.2)]">
          <p className="whitespace-pre-wrap">{turn.content}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="animate-fade-in-up flex items-start gap-3.5">
      <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-[var(--border-strong)] bg-[#1B1B1B] text-[#969696]">
        <IconSpark className="h-3.5 w-3.5" />
      </div>

      <div className="min-w-0 flex-1 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <Badge tone={badgeMeta.tone}>{badgeMeta.label}</Badge>
            {turn.dataRetrievedAt ? (
              <span className="tabular-nums font-mono text-[10px] text-[#A6A6A6]/90">
                {turn.dataRetrievedAt}
              </span>
            ) : null}
          </div>
          <div className="flex items-center gap-3">
            {turn.error && onRetry ? (
              <button
                type="button"
                onClick={onRetry}
                className="text-[11px] font-medium text-[#FB3640] hover:underline"
              >
                Retry
              </button>
            ) : null}
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="text-[11px] text-[#969696] transition hover:text-[#E3DAC9]"
            >
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>

        {turn.error ? (
          <p className="whitespace-pre-wrap text-[14.5px] leading-[1.7] text-[#FB3640]">
            {turn.error}
          </p>
        ) : (
          <MarkdownMessage
            content={
              turn.sourceType === "document"
                ? turn.content.replace(/^Policy information:\s*/i, "")
                : turn.content
            }
          />
        )}

        {turn.metrics && turn.metrics.length > 0 ? (
          <div className="overflow-x-auto rounded-xl border border-[var(--border-subtle)] bg-[#1B1B1B]/90">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[var(--border-subtle)] bg-[#1B1B1B] text-[#D2D2D2]">
                <tr>
                  {Object.keys(turn.metrics[0]).map((col) => (
                    <th key={col} className="px-3.5 py-2 font-medium">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="tabular-nums divide-y divide-[var(--border-subtle)] text-[#E3DAC9]">
                {turn.metrics.map((row, i) => (
                  <tr key={i}>
                    {Object.keys(turn.metrics![0]).map((col) => (
                      <td key={col} className="px-3.5 py-2 font-mono">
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
          <ul className="space-y-1 text-xs text-[#D2D2D2]">
            {turn.warnings.map((warning) => (
              <li key={warning}>Note: {warning}</li>
            ))}
          </ul>
        ) : null}

        {turn.answerCitations && turn.answerCitations.length > 0 ? (
          <div className="space-y-2 pt-1">
            {turn.answerCitations.map((citation) => (
              <AnswerCitation key={citation.chunk_id} citation={citation} />
            ))}
          </div>
        ) : null}

        {turn.citations && turn.citations.length > 0 ? (
          <div className="space-y-2 pt-1">
            {turn.citations.map((citation) => (
              <SourceCitation key={citation.chunk_id} citation={citation} />
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}
