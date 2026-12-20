"use client";

interface EventFilterProps {
  eventId: string;
  documentType: string;
  onEventIdChange: (value: string) => void;
  onDocumentTypeChange: (value: string) => void;
}

const DOC_TYPES = [
  { value: "", label: "All document types" },
  { value: "rulebook", label: "Rulebooks" },
  { value: "guideline", label: "Guidelines" },
  { value: "faq", label: "FAQs" },
  { value: "schedule", label: "Schedules" },
] as const;

export function EventFilter({
  eventId,
  documentType,
  onEventIdChange,
  onDocumentTypeChange,
}: EventFilterProps) {
  return (
    <div className="space-y-3">
      <div className="space-y-1.5">
        <label htmlFor="event-id-filter" className="block text-xs font-medium text-[#5e5b55]">
          Event ID filter (optional)
        </label>
        <input
          id="event-id-filter"
          type="text"
          value={eventId}
          onChange={(e) => onEventIdChange(e.target.value)}
          placeholder="e.g. demo-synapse"
          className="w-full rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#f6f4ef]/60 px-3 py-2 text-sm text-[#171614] placeholder:text-[#8e8a82] focus:border-[#c84b31] focus:outline-none"
        />
      </div>

      <div className="space-y-1.5">
        <label htmlFor="doc-type-filter" className="block text-xs font-medium text-[#5e5b55]">
          Document type
        </label>
        <select
          id="doc-type-filter"
          value={documentType}
          onChange={(e) => onDocumentTypeChange(e.target.value)}
          className="w-full rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#f6f4ef]/60 px-3 py-2 text-sm text-[#171614] focus:border-[#c84b31] focus:outline-none"
        >
          {DOC_TYPES.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
