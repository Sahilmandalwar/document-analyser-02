import { FileText, Loader2, Trash2 } from 'lucide-react';
import type { DocumentItem } from '../types';

interface DocumentCardProps {
  document: DocumentItem;
  onDelete: (documentId: string) => void;
  isDeleting?: boolean;
}

const statusStyles: Record<string, string> = {
  READY: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  PROCESSING: 'bg-amber-50 text-amber-700 border-amber-200',
  FAILED: 'bg-red-50 text-red-700 border-red-200',
};

export function DocumentCard({ document, onDelete, isDeleting }: DocumentCardProps) {
  const badgeClass = statusStyles[document.status] ?? 'bg-slate-100 text-slate-700 border-slate-200';
  const formattedDate = new Date(document.created_at).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });

  return (
    <div className="flex items-start justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition-shadow hover:shadow-sm">
      <div className="flex min-w-0 items-start gap-3.5">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
          <FileText className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <h3 className="truncate text-sm font-semibold text-slate-900" title={document.filename}>
            {document.filename}
          </h3>
          <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span className="rounded-md bg-slate-100 px-1.5 py-0.5 font-medium uppercase text-slate-700">
              {document.file_type}
            </span>
            <span className={`rounded-md border px-2 py-0.5 font-medium ${badgeClass}`}>
              {document.status}
            </span>
            <span>{document.total_pages} {document.total_pages === 1 ? 'page' : 'pages'}</span>
            <span>&bull;</span>
            <span>{document.total_chunks} chunks</span>
            <span>&bull;</span>
            <span>{formattedDate}</span>
          </div>
        </div>
      </div>

      <button
        type="button"
        onClick={() => onDelete(document.id)}
        disabled={isDeleting}
        aria-label={`Delete ${document.filename}`}
        className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
      >
        {isDeleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
      </button>
    </div>
  );
}
