"use client";

import { useState } from "react";
import { useUploadManager } from "@/contexts/UploadManagerContext";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function ActivityIndicator() {
  const { items, activeCount, cancelUpload, retryUpload, removeItem } = useUploadManager();
  const [open, setOpen] = useState(false);

  if (items.length === 0 && !open) {
    return null;
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-2 rounded-[var(--radius-control)] border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs text-zinc-200 transition hover:bg-white/[0.08]"
        aria-label="Toggle upload activity panel"
      >
        {activeCount > 0 ? (
          <span className="h-2 w-2 animate-pulse rounded-full bg-sky-400" />
        ) : (
          <span className="h-2 w-2 rounded-full bg-emerald-400" />
        )}
        <span>{activeCount > 0 ? `${activeCount} active` : `${items.length} recent`}</span>
      </button>

      {open ? (
        <div className="animate-fade-in-up absolute right-0 z-40 mt-2 w-80 overflow-hidden rounded-[var(--radius-card)] border border-white/[0.12] bg-[var(--bg-elevated)] shadow-[var(--shadow-soft)]">
          <div className="flex items-center justify-between border-b border-white/[0.08] px-4 py-2.5 text-xs font-medium text-zinc-200">
            <span>Upload Activity</span>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="text-zinc-500 hover:text-zinc-200"
            >
              Close
            </button>
          </div>
          <ul className="max-h-72 divide-y divide-white/[0.06] overflow-y-auto">
            {items.map((item) => (
              <li key={item.id} className="space-y-1.5 px-4 py-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-medium text-zinc-100">{item.filename}</span>
                  <span className="shrink-0 text-[10px] uppercase tracking-wide text-zinc-400">
                    {item.status}
                  </span>
                </div>
                <div className="flex items-center justify-between text-[11px] text-zinc-500">
                  <span>{formatBytes(item.fileSize)}</span>
                  {item.chunksCreated ? <span>{item.chunksCreated} chunk(s)</span> : null}
                </div>
                {item.status === "uploading" ? (
                  <div className="h-1 w-full overflow-hidden rounded-full bg-white/[0.08]">
                    <div
                      className="h-full rounded-full bg-sky-400 transition-[width] duration-150"
                      style={{ width: `${item.progress}%` }}
                    />
                  </div>
                ) : null}
                {item.error ? <p className="text-[11px] text-rose-300">{item.error}</p> : null}
                <div className="flex gap-3 pt-0.5 text-[11px]">
                  {item.status === "uploading" || item.status === "queued" ? (
                    <button
                      type="button"
                      onClick={() => cancelUpload(item.id)}
                      className="text-amber-300 hover:underline"
                    >
                      Cancel
                    </button>
                  ) : null}
                  {item.status === "failed" || item.status === "cancelled" ? (
                    <button
                      type="button"
                      onClick={() => retryUpload(item.id)}
                      className="text-sky-400 hover:underline"
                    >
                      Retry
                    </button>
                  ) : null}
                  <button
                    type="button"
                    onClick={() => removeItem(item.id)}
                    className="text-zinc-500 hover:text-zinc-300"
                  >
                    Remove
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
