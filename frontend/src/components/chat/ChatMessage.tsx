import type { ChatTurn } from "@/types/rag";
import { SourceCitation } from "./SourceCitation";

interface ChatMessageProps {
  turn: ChatTurn;
}

export function ChatMessage({ turn }: ChatMessageProps) {
  const isUser = turn.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`w-full max-w-3xl rounded-xl border p-4 text-sm ${
          isUser
            ? "border-sky-700/60 bg-sky-950/50 text-sky-50"
            : turn.error
              ? "border-rose-800/70 bg-rose-950/40 text-rose-200"
              : "border-slate-800 bg-slate-900/70 text-slate-200"
        }`}
      >
        <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          {isUser ? "You" : turn.error ? "Retrieval Error" : "Dense Retrieval Results"}
        </div>
        <p className="leading-relaxed">{turn.error ?? turn.content}</p>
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
