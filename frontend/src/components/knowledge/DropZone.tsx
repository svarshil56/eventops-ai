"use client";

import { useRef, useState, type DragEvent } from "react";
import { useUploadManager } from "@/contexts/UploadManagerContext";

export function DropZone() {
  const { enqueueFiles } = useUploadManager();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function handleDragOver(e: DragEvent) {
    e.preventDefault();
    if (!dragging) setDragging(true);
  }

  function handleDragLeave(e: DragEvent) {
    if (e.currentTarget.contains(e.relatedTarget as Node)) return;
    setDragging(false);
  }

  function handleDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      enqueueFiles(e.dataTransfer.files);
    }
  }

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          inputRef.current?.click();
        }
      }}
      className={`cursor-pointer rounded-[var(--radius-card)] border border-dashed px-6 py-8 text-center transition duration-150 ${
        dragging
          ? "border-[#FB3640] bg-[#FB3640]/[0.06] ring-2 ring-[#FB3640]/15"
          : "border-[var(--border-strong)] bg-[#1B1B1B] hover:border-[#A6A6A6]/55 hover:bg-[#222222]"
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept=".pdf,.txt,.md"
        className="hidden"
        onChange={(e) => {
          if (e.target.files) {
            enqueueFiles(e.target.files);
            e.target.value = "";
          }
        }}
      />
      <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl border border-[#303030] bg-[#252525] text-xl font-light text-[#A6A6A6]">
        ↑
      </div>
      <p className="text-sm font-semibold text-[#E3DAC9]">
        {dragging ? "Release to upload documents" : "Add event documents"}
      </p>
      <p className="mt-1 text-xs text-[#D2D2D2]">
        Drop files here or <span className="font-semibold text-[#A6A6A6]">browse your device</span>
      </p>
      <p className="mt-2 text-[10px] tracking-wide text-[#969696]">
        Supports PDF, TXT, and Markdown (up to 25 MB each). Uploads continue in the background as
        you navigate.
      </p>
    </div>
  );
}
