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
        className="inline-flex items-center gap-2 rounded-[var(--radius-control)] border border-[var(--border-subtle)] bg-[#1a1423] px-3 py-1.5 text-xs text-[#f4eff8] transition hover:border-[var(--border-strong)]"
        aria-label="Toggle upload activity panel"
      >
        <span
          className={`h-2 w-2 rounded-full ${
            activeCount > 0 ? "animate-pulse bg-[#d48374]" : "bg-[#6ec4a7]"
          }`}
        />
        <span>{activeCount > 0 ? `${activeCount} active` : `${items.length} recent`}</span>
      </button>

      {open ? (
        <div className="animate-fade-in-up absolute right-0 z-40 mt-2 w-80 overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-strong)] bg-[#1a1423] shadow-[var(--shadow-soft)]">
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] px-4 py-2.5 text-xs font-medium text-[#f4eff8]">
            <span>Upload Activity</span>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="text-[#827592] hover:text-[#f4eff8]"
            >
              Close
            </button>
          </div>
          <ul className="max-h-72 divide-y divide-[var(--border-subtle)] overflow-y-auto">
            {items.map((item) => (
              <li key={item.id} className="space-y-1.5 px-4 py-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-medium text-[#f4eff8]">{item.filename}</span>
                  <span className="shrink-0 text-[10px] uppercase tracking-wide text-[#b8adc5]">
                    {item.status}
                  </span>
                </div>
                <div className="flex items-center justify-between text-[11px] text-[#827592]">
                  <span>{formatBytes(item.fileSize)}</span>
                  {item.chunksCreated ? <span>{item.chunksCreated} chunk(s)</span> : null}
                </div>
                {item.status === "uploading" ? (
                  <div className="h-1 w-full overflow-hidden rounded-full bg-[#281f35]">
                    <div
                      className="h-full rounded-full bg-[#d48374] transition-[width] duration-150"
                      style={{ width: `${item.progress}%` }}
                    />
                  </div>
                ) : null}
                {item.error ? <p className="text-[11px] text-[#e26d7a]">{item.error}</p> : null}
                <div className="flex gap-3 pt-0.5 text-[11px]">
                  {item.status === "uploading" || item.status === "queued" ? (
                    <button
                      type="button"
                      onClick={() => cancelUpload(item.id)}
                      className="text-[#e5b567] hover:underline"
                    >
                      Cancel
                    </button>
                  ) : null}
                  {item.status === "failed" || item.status === "cancelled" ? (
                    <button
                      type="button"
                      onClick={() => retryUpload(item.id)}
                      className="text-[#d48374] hover:underline"
                    >
                      Retry
                    </button>
                  ) : null}
                  <button
                    type="button"
                    onClick={() => removeItem(item.id)}
                    className="text-[#827592] hover:text-[#f4eff8]"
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
