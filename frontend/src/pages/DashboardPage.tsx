import { useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ArrowRight, FileText, MessageSquare, MessageSquarePlus } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  useConversations,
  useDeleteDocument,
  useDocuments,
} from '../hooks/useKnowbase';
import { extractApiErrorMessage } from '../services/api';
import { DocumentUploadZone } from '../components/DocumentUploadZone';
import { DocumentCard } from '../components/DocumentCard';

export function DashboardPage() {
  const { user } = useAuth();
  const { data: documents = [], isLoading: docsLoading } = useDocuments();
  const { data: conversations = [], isLoading: convsLoading } = useConversations();
  const deleteDocument = useDeleteDocument();
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const readyCount = documents.filter((d) => d.status === 'READY').length;
  const totalChunks = documents.reduce((acc, d) => acc + d.total_chunks, 0);

  const handleDeleteDocument = (id: string) => {
    setDeleteError(null);
    setDeletingId(id);
    deleteDocument.mutate(id, {
      onError: (err) => setDeleteError(extractApiErrorMessage(err, 'Failed to delete document.')),
      onSettled: () => setDeletingId(null),
    });
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Welcome back, {user?.name?.split(' ')[0]}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Upload documents and ask grounded questions with verified page citations.
          </p>
        </div>
        <Link
          to="/chat"
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-indigo-700"
        >
          <MessageSquarePlus className="h-4 w-4" />
          New Chat
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Documents</p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{documents.length}</p>
          <p className="mt-1 text-xs text-slate-500">{readyCount} ready for querying</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Indexed Chunks</p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{totalChunks}</p>
          <p className="mt-1 text-xs text-slate-500">Stored in ChromaDB vector index</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Conversations</p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{conversations.length}</p>
          <p className="mt-1 text-xs text-slate-500">Persistent Q&amp;A sessions</p>
        </div>
      </div>

      {/* Upload Area */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900">Upload Document</h2>
        <DocumentUploadZone />
      </section>

      {deleteError && (
        <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{deleteError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        {/* Recent Documents */}
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Your Documents</h2>
            {documents.length > 0 && (
              <Link
                to="/documents"
                className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
              >
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )}
          </div>

          {docsLoading ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
              Loading documents...
            </div>
          ) : documents.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white p-8 text-center">
              <FileText className="h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No documents uploaded yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Upload a PDF or TXT file above to start building your knowledge base.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {documents.slice(0, 4).map((doc) => (
                <DocumentCard
                  key={doc.id}
                  document={doc}
                  onDelete={handleDeleteDocument}
                  isDeleting={deletingId === doc.id}
                />
              ))}
            </div>
          )}
        </section>

        {/* Recent Conversations */}
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Recent Conversations</h2>
            <Link
              to="/chat"
              className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
            >
              Open chat <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {convsLoading ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
              Loading conversations...
            </div>
          ) : conversations.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white p-8 text-center">
              <MessageSquare className="h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No conversations yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Once you upload a document, start a new chat to ask questions.
              </p>
            </div>
          ) : (
            <div className="space-y-2.5">
              {conversations.slice(0, 5).map((conv) => (
                <Link
                  key={conv.id}
                  to={`/chat/${conv.id}`}
                  className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition-all hover:border-indigo-200 hover:shadow-sm"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-violet-50 text-violet-600">
                      <MessageSquare className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-900">{conv.title}</p>
                      <p className="text-xs text-slate-500">
                        Updated {new Date(conv.updated_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 shrink-0 text-slate-400" />
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
