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
        <label htmlFor="event-id-filter" className="block text-xs font-medium text-slate-400">
          Event ID filter (optional)
        </label>
        <input
          id="event-id-filter"
          type="text"
          value={eventId}
          onChange={(e) => onEventIdChange(e.target.value)}
          placeholder="e.g. evt-hackathon"
          className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
        />
      </div>

      <div className="space-y-1.5">
        <label htmlFor="doc-type-filter" className="block text-xs font-medium text-slate-400">
          Document type
        </label>
        <select
          id="doc-type-filter"
          value={documentType}
          onChange={(e) => onDocumentTypeChange(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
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
