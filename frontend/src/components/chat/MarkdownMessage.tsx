import type { ReactNode } from "react";

interface MarkdownMessageProps {
  content: string;
  className?: string;
}

/**
 * Lightweight, XSS-safe Markdown renderer (zero external deps, no dangerouslySetInnerHTML).
 * Renders headings (# / ## / ###), **bold**, *italic*, `code`, bullet lists, and numbered lists.
 */
function renderInline(text: string): ReactNode[] {
  const parts: ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      parts.push(
        <strong key={`b-${key++}`} className="font-semibold text-[#E3DAC9]">
          {token.slice(2, -2)}
        </strong>,
      );
    } else if (token.startsWith("`") && token.endsWith("`")) {
      parts.push(
        <code
          key={`c-${key++}`}
          className="rounded bg-[#292929] px-1.5 py-0.5 font-mono text-[12.5px] text-[#FB3640]"
        >
          {token.slice(1, -1)}
        </code>,
      );
    } else if (token.startsWith("*") && token.endsWith("*")) {
      parts.push(
        <em key={`i-${key++}`} className="italic text-[#D2D2D2]">
          {token.slice(1, -1)}
        </em>,
      );
    }
    lastIndex = match.index + token.length;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts;
}

export function MarkdownMessage({ content, className = "" }: MarkdownMessageProps) {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: ReactNode[] = [];
  let i = 0;
  let blockKey = 0;

  while (i < lines.length) {
    const raw = lines[i];
    const trimmed = raw.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Headings (#, ##, ###)
    const headingMatch = /^(#{1,4})\s+(.*)$/.exec(trimmed);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const text = headingMatch[2].trim();
      const cls =
        level <= 2
          ? "mt-4 text-[15.5px] font-semibold tracking-tight text-[#E3DAC9]"
          : "mt-2.5 text-[13px] font-semibold uppercase tracking-[0.06em] text-[#FB3640]";
      blocks.push(
        <h3 key={`h-${blockKey++}`} className={cls}>
          {renderInline(text)}
        </h3>,
      );
      i += 1;
      continue;
    }

    // Unordered bullet list (- or * or •)
    if (/^[-*•]\s+/.test(trimmed)) {
      const items: ReactNode[] = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        const itemText = lines[i].trim().replace(/^[-*•]\s+/, "");
        items.push(
          <li key={`li-${blockKey++}`} className="pl-1 leading-[1.8] text-[#D2D2D2]">
            {renderInline(itemText)}
          </li>,
        );
        i += 1;
      }
      blocks.push(
        <ul
          key={`ul-${blockKey++}`}
          className="ml-4 list-disc space-y-1.5 marker:text-[#FB3640]"
        >
          {items}
        </ul>,
      );
      continue;
    }

    // Ordered numbered list (1. / 1))
    if (/^\d+[.)]\s+/.test(trimmed)) {
      const items: ReactNode[] = [];
      while (i < lines.length && /^\d+[.)]\s+/.test(lines[i].trim())) {
        const itemText = lines[i].trim().replace(/^\d+[.)]\s+/, "");
        items.push(
          <li key={`oli-${blockKey++}`} className="pl-1 leading-[1.8] text-[#D2D2D2]">
            {renderInline(itemText)}
          </li>,
        );
        i += 1;
      }
      blocks.push(
        <ol
          key={`ol-${blockKey++}`}
          className="ml-5 list-decimal space-y-1.5 marker:font-medium marker:text-[#FB3640]"
        >
          {items}
        </ol>,
      );
      continue;
    }

    // Regular paragraph (group contiguous non-blank, non-list, non-heading lines)
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !/^(#{1,4})\s+/.test(lines[i].trim()) &&
      !/^[-*•]\s+/.test(lines[i].trim()) &&
      !/^\d+[.)]\s+/.test(lines[i].trim())
    ) {
      paraLines.push(lines[i].trim());
      i += 1;
    }
    blocks.push(
      <p key={`p-${blockKey++}`} className="leading-[1.8] text-[#D2D2D2]">
        {renderInline(paraLines.join(" "))}
      </p>,
    );
  }

  return <div className={`space-y-2.5 text-[14.5px] ${className}`}>{blocks}</div>;
}
