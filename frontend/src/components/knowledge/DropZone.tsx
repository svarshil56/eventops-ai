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
          ? "border-[#c84b31] bg-[#c84b31]/[0.06] ring-2 ring-[#c84b31]/15"
          : "border-[var(--border-strong)] bg-white hover:border-[#171614]/40 hover:bg-[#fdfcf9]"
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
      <p className="text-sm font-medium text-[#171614]">
        {dragging ? "Release to upload documents" : "Drop event documents here, or click to browse"}
      </p>
      <p className="mt-1 text-xs text-[#8e8a82]">
        Supports PDF, TXT, and Markdown (up to 25 MB each). Uploads continue in the background as
        you navigate.
      </p>
    </div>
  );
}
