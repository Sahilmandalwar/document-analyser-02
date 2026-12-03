import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  Bot,
  Check,
  FileText,
  Filter,
  Loader2,
  Send,
  Sparkles,
  User as UserIcon,
} from 'lucide-react';
import {
  useAskQuestion,
  useConversationDetail,
  useDocuments,
} from '../hooks/useKnowbase';
import { extractApiErrorMessage } from '../services/api';
import type { ChatMessage } from '../types';
import { SourceCitationCard } from '../components/SourceCitationCard';

export function ChatPage() {
  const { conversationId } = useParams<{ conversationId?: string }>();
  const navigate = useNavigate();

  const { data: documents = [] } = useDocuments();
  const readyDocuments = documents.filter((d) => d.status === 'READY');

  const {
    data: convDetail,
    isLoading: convLoading,
    error: convError,
  } = useConversationDetail(conversationId ?? null);

  const askMutation = useAskQuestion();

  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [question, setQuestion] = useState('');
  const [optimisticUserMsg, setOptimisticUserMsg] = useState<ChatMessage | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (convDetail?.conversation?.document_ids) {
      setSelectedDocIds(convDetail.conversation.document_ids);
    } else if (!conversationId) {
      setSelectedDocIds([]);
    }
  }, [conversationId, convDetail]);

  const messages: ChatMessage[] = [
    ...(convDetail?.messages ?? []),
    ...(optimisticUserMsg ? [optimisticUserMsg] : []),
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, askMutation.isPending]);

  const toggleDocSelection = (docId: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId],
    );
  };

  const handleSend = (e?: React.FormEvent) => {
    e?.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || askMutation.isPending) return;

    if (readyDocuments.length === 0) {
      setChatError('Please upload at least one READY document before asking questions.');
      return;
    }

    setChatError(null);
    const tempUserMsg: ChatMessage = {
      id: `temp_${Date.now()}`,
      conversation_id: conversationId ?? 'new',
      user_id: 'me',
      role: 'user',
      content: trimmed,
      created_at: new Date().toISOString(),
    };
    setOptimisticUserMsg(tempUserMsg);
    setQuestion('');

    askMutation.mutate(
      {
        question: trimmed,
        document_ids: selectedDocIds,
        conversation_id: conversationId ?? null,
      },
      {
        onSuccess: (data) => {
          setOptimisticUserMsg(null);
          if (!conversationId && data.conversation_id) {
            navigate(`/chat/${data.conversation_id}`, { replace: true });
          }
        },
        onError: (err) => {
          setOptimisticUserMsg(null);
          setQuestion(trimmed);
          setChatError(extractApiErrorMessage(err, 'Failed to get an answer. Please try again.'));
        },
      },
    );
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-full flex-col bg-slate-50">
      {/* Top document filter bar */}
      <div className="border-b border-slate-200 bg-white px-4 py-3 sm:px-6">
        <div className="mx-auto flex max-w-4xl flex-col gap-2">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-600">
              <Filter className="h-3.5 w-3.5 text-indigo-600" />
              <span>
                Knowledge Scope:{' '}
                <strong className="text-slate-900">
                  {selectedDocIds.length === 0
                    ? `All Ready Documents (${readyDocuments.length})`
                    : `${selectedDocIds.length} Selected`}
                </strong>
              </span>
            </div>
            {selectedDocIds.length > 0 && (
              <button
                type="button"
                onClick={() => setSelectedDocIds([])}
                className="text-xs font-medium text-indigo-600 hover:text-indigo-700"
              >
                Clear filter
              </button>
            )}
          </div>

          {documents.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {documents.map((doc) => {
                const isReady = doc.status === 'READY';
                const isSelected = selectedDocIds.includes(doc.id);
                return (
                  <button
                    key={doc.id}
                    type="button"
                    disabled={!isReady}
                    onClick={() => toggleDocSelection(doc.id)}
                    title={isReady ? `Filter by ${doc.filename}` : `${doc.filename} (${doc.status})`}
                    className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-colors ${
                      !isReady
                        ? 'cursor-not-allowed border-slate-200 bg-slate-100 text-slate-400'
                        : isSelected
                          ? 'border-indigo-600 bg-indigo-600 text-white'
                          : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/50'
                    }`}
                  >
                    {isSelected ? <Check className="h-3 w-3" /> : <FileText className="h-3 w-3" />}
                    <span className="max-w-[180px] truncate">{doc.filename}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
        <div className="mx-auto max-w-4xl space-y-6">
          {convLoading ? (
            <div className="flex items-center justify-center py-16 text-sm text-slate-500">
              <Loader2 className="mr-2 h-5 w-5 animate-spin text-indigo-600" />
              Loading conversation...
            </div>
          ) : convError ? (
            <div className="flex items-start gap-2 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{extractApiErrorMessage(convError, 'Failed to load conversation.')}</span>
            </div>
          ) : messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-16 text-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
                <Sparkles className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-lg font-semibold text-slate-900">
                Ask KnowBase AI anything about your documents
              </h2>
              <p className="mt-1.5 max-w-md text-sm text-slate-500">
                Answers are strictly grounded in your uploaded PDF and TXT files, with page-level citations.
              </p>
              {readyDocuments.length === 0 && (
                <Link
                  to="/documents"
                  className="mt-5 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  Upload a Document First
                </Link>
              )}
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.role === 'assistant' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] space-y-3 rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-indigo-600 text-white'
                      : 'border border-slate-200 bg-white text-slate-800 shadow-xs'
                  }`}
                >
                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {msg.role === 'assistant' && msg.sources && msg.sources.length > 0 && (
                    <div className="border-t border-slate-100 pt-3 space-y-2">
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Sources ({msg.sources.length})
                      </p>
                      <div className="space-y-1.5">
                        {msg.sources.map((src) => (
                          <SourceCitationCard key={src.source_id} source={src} />
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {msg.role === 'user' && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-700">
                    <UserIcon className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))
          )}

          {askMutation.isPending && (
            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-xs">
                <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                Searching documents and generating grounded answer...
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input area */}
      <div className="border-t border-slate-200 bg-white px-4 py-4 sm:px-6">
        <div className="mx-auto max-w-4xl space-y-2.5">
          {chatError && (
            <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{chatError}</span>
            </div>
          )}

          <form onSubmit={handleSend} className="flex items-end gap-2.5">
            <textarea
              rows={1}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                readyDocuments.length === 0
                  ? 'Upload a PDF or TXT document first...'
                  : 'Ask a question about your uploaded documents...'
              }
              disabled={askMutation.isPending}
              className="max-h-36 min-h-[44px] flex-1 resize-none rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
            <button
              type="submit"
              disabled={!question.trim() || askMutation.isPending}
              aria-label="Send question"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs transition-colors hover:bg-indigo-700 disabled:opacity-50"
            >
              {askMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
