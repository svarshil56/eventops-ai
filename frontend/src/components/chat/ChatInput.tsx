"use client";

import { useState, type FormEvent } from "react";

interface ChatInputProps {
  disabled: boolean;
  onSubmit: (query: string) => void;
}

export function ChatInput({ disabled, onSubmit }: ChatInputProps) {
  const [value, setValue] = useState("");

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || disabled) {
      return;
    }
    onSubmit(trimmed);
    setValue("");
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2">
      <input
        type="text"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={disabled}
        placeholder="Ask about rulebooks, registration counts, or active capacity alerts…"
        className="flex-1 rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-white px-4 py-2.5 text-sm text-[#171614] placeholder:text-[#8e8a82] focus:border-[#c84b31] focus:outline-none disabled:opacity-60"
      />
      <button
        type="submit"
        disabled={disabled || !value.trim()}
        className="rounded-[var(--radius-control)] bg-[#171614] px-5 py-2.5 text-sm font-medium text-[#f6f4ef] transition hover:bg-[#c84b31] disabled:cursor-not-allowed disabled:opacity-50"
      >
        Ask
      </button>
    </form>
  );
}
