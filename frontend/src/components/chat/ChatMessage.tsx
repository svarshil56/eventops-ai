import type { ChatTurn } from "@/types/rag";
import { AnswerCitation } from "./AnswerCitation";
import { SourceCitation } from "./SourceCitation";

interface ChatMessageProps {
  turn: ChatTurn;
}

const SOURCE_LABELS: Record<string, string> = {
  database: "Live Database",
  document: "Document Evidence",
  combined: "Live Database + Documents",
  unsupported: "Unsupported Question",
};

export function ChatMessage({ turn }: ChatMessageProps) {
  const isUser = turn.role === "user";
  const isConflict = turn.status === "CONFLICTING_EVIDENCE" || turn.conflictDetected;
  const isAbstained = turn.status === "INSUFFICIENT_EVIDENCE";

  const label = isUser
    ? "You"
    : turn.error
      ? "Error"
      : isConflict
        ? "Conflicting Sources Detected"
        : isAbstained
          ? "Insufficient Evidence"
          : turn.sourceType
            ? (SOURCE_LABELS[turn.sourceType] ?? "Assistant")
            : turn.answerCitations
              ? "Grounded Answer"
              : "Retrieval Results";

  const toneClass = isUser
    ? "border-sky-700/60 bg-sky-950/50 text-sky-50"
    : turn.error
      ? "border-rose-800/70 bg-rose-950/40 text-rose-200"
      : isConflict
        ? "border-amber-700/70 bg-amber-950/30 text-amber-100"
        : isAbstained
          ? "border-slate-700 bg-slate-900/80 text-slate-300"
          : "border-slate-800 bg-slate-900/70 text-slate-200";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div className={`w-full max-w-3xl rounded-xl border p-4 text-sm ${toneClass}`}>
        <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          <span>{label}</span>
          {turn.dataRetrievedAt ? (
            <span className="font-mono text-[10px] font-normal text-emerald-400">
              Retrieved: {turn.dataRetrievedAt}
            </span>
          ) : null}
        </div>
        <p className="leading-relaxed">{turn.error ?? turn.content}</p>
        {turn.metrics && turn.metrics.length > 0 ? (
          <div className="mt-3 overflow-x-auto rounded-lg border border-slate-800 bg-slate-950/70">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  {Object.keys(turn.metrics[0]).map((col) => (
                    <th key={col} className="px-3 py-2 font-medium">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 text-slate-200">
                {turn.metrics.map((row, i) => (
                  <tr key={i}>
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
          <ul className="mt-3 space-y-1 text-xs text-amber-300">
            {turn.warnings.map((warning) => (
              <li key={warning}>⚠ {warning}</li>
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
