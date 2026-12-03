import { useState } from 'react';
import { AlertCircle, FileText, Loader2 } from 'lucide-react';
import { useDeleteDocument, useDocuments } from '../hooks/useKnowbase';
import { extractApiErrorMessage } from '../services/api';
import { DocumentUploadZone } from '../components/DocumentUploadZone';
import { DocumentCard } from '../components/DocumentCard';

export function DocumentsPage() {
  const { data: documents = [], isLoading, error } = useDocuments();
  const deleteDocument = useDeleteDocument();
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleDelete = (id: string) => {
    setDeleteError(null);
    setDeletingId(id);
    deleteDocument.mutate(id, {
      onError: (err) => setDeleteError(extractApiErrorMessage(err, 'Failed to delete document.')),
      onSettled: () => setDeletingId(null),
    });
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Knowledge Base Documents</h1>
        <p className="mt-1 text-sm text-slate-600">
          Manage your uploaded PDF and TXT files. Deleting a document removes its file and vector index.
        </p>
      </div>

      <DocumentUploadZone />

      {deleteError && (
        <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{deleteError}</span>
        </div>
      )}

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{extractApiErrorMessage(error, 'Failed to load documents.')}</span>
        </div>
      )}

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-700">
            Uploaded Files ({documents.length})
          </h2>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white py-12 text-slate-500">
            <Loader2 className="mr-2 h-5 w-5 animate-spin text-indigo-600" />
            Loading documents...
          </div>
        ) : documents.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white py-14 text-center">
            <FileText className="h-10 w-10 text-slate-300" />
            <p className="mt-3 text-sm font-medium text-slate-700">Your knowledge base is empty</p>
            <p className="mt-1 text-xs text-slate-500">
              Upload your first PDF or TXT document above to get started.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {documents.map((doc) => (
              <DocumentCard
                key={doc.id}
                document={doc}
                onDelete={handleDelete}
                isDeleting={deletingId === doc.id}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
