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
        className="inline-flex items-center gap-2 rounded-[var(--radius-control)] border border-[var(--border-subtle)] bg-[#1B1B1B] px-3 py-1.5 text-xs text-[#E3DAC9] transition hover:border-[var(--border-strong)]"
        aria-label="Toggle upload activity panel"
      >
        <span
          className={`h-2 w-2 rounded-full ${
            activeCount > 0 ? "animate-pulse bg-[#FB3640]" : "bg-[#A6A6A6]"
          }`}
        />
        <span>{activeCount > 0 ? `${activeCount} active` : `${items.length} recent`}</span>
      </button>

      {open ? (
        <div className="animate-fade-in-up absolute right-0 z-40 mt-2 w-80 overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-strong)] bg-[#1B1B1B] shadow-[var(--shadow-soft)]">
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] px-4 py-2.5 text-xs font-medium text-[#E3DAC9]">
            <span>Upload Activity</span>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="text-[#969696] hover:text-[#E3DAC9]"
            >
              Close
            </button>
          </div>
          <ul className="max-h-72 divide-y divide-[var(--border-subtle)] overflow-y-auto">
            {items.map((item) => (
              <li key={item.id} className="space-y-1.5 px-4 py-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-medium text-[#E3DAC9]">{item.filename}</span>
                  <span className="shrink-0 text-[10px] uppercase tracking-wide text-[#D2D2D2]">
                    {item.status}
                  </span>
                </div>
                <div className="flex items-center justify-between text-[11px] text-[#969696]">
                  <span>{formatBytes(item.fileSize)}</span>
                  {item.chunksCreated ? <span>{item.chunksCreated} chunk(s)</span> : null}
                </div>
                {item.status === "uploading" ? (
                  <div className="h-1 w-full overflow-hidden rounded-full bg-[#292929]">
                    <div
                      className="h-full rounded-full bg-[#FB3640] transition-[width] duration-150"
                      style={{ width: `${item.progress}%` }}
                    />
                  </div>
                ) : null}
                {item.error ? <p className="text-[11px] text-[#FB3640]">{item.error}</p> : null}
                <div className="flex gap-3 pt-0.5 text-[11px]">
                  {item.status === "uploading" || item.status === "queued" ? (
                    <button
                      type="button"
                      onClick={() => cancelUpload(item.id)}
                      className="text-[#D2D2D2] hover:underline"
                    >
                      Cancel
                    </button>
                  ) : null}
                  {item.status === "failed" || item.status === "cancelled" ? (
                    <button
                      type="button"
                      onClick={() => retryUpload(item.id)}
                      className="text-[#FB3640] hover:underline"
                    >
                      Retry
                    </button>
                  ) : null}
                  <button
                    type="button"
                    onClick={() => removeItem(item.id)}
                    className="text-[#969696] hover:text-[#E3DAC9]"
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
