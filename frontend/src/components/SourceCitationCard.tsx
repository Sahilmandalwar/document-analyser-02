import { useState } from 'react';
import { ChevronDown, ChevronUp, FileText } from 'lucide-react';
import type { SourceCitation } from '../types';

export function SourceCitationCard({ source }: { source: SourceCitation }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 text-xs transition-colors">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left hover:bg-slate-100/80"
      >
        <div className="flex min-w-0 items-center gap-2">
          <FileText className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
          <span className="truncate font-medium text-slate-800">{source.filename}</span>
          <span className="shrink-0 rounded bg-indigo-100 px-1.5 py-0.5 font-medium text-indigo-700">
            Page {source.page_number}
          </span>
          <span className="shrink-0 text-slate-500">
            Distance: {source.distance.toFixed(4)}
          </span>
        </div>
        {expanded ? (
          <ChevronUp className="h-3.5 w-3.5 shrink-0 text-slate-500" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 shrink-0 text-slate-500" />
        )}
      </button>

      {expanded && (
        <div className="border-t border-slate-200 bg-white px-3 py-2.5 text-xs leading-relaxed text-slate-700 rounded-b-xl whitespace-pre-wrap">
          {source.chunk_text}
        </div>
      )}
    </div>
  );
}
