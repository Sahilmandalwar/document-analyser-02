import React, { useRef, useState } from 'react';
import { AlertCircle, CheckCircle2, FileUp, Loader2, UploadCloud } from 'lucide-react';
import { useUploadDocument } from '../hooks/useKnowbase';
import { extractApiErrorMessage } from '../services/api';

const MAX_BYTES = 10 * 1024 * 1024;

export function DocumentUploadZone() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [progress, setProgress] = useState<number>(0);
  const [localError, setLocalError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const uploadMutation = useUploadDocument((pct) => setProgress(pct));

  const validateAndUpload = (file: File) => {
    setLocalError(null);
    setSuccessMsg(null);
    setProgress(0);

    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!ext || !['pdf', 'txt'].includes(ext)) {
      setLocalError('Unsupported file type. Please upload a PDF or TXT document.');
      return;
    }
    if (file.size === 0) {
      setLocalError('The selected file is empty.');
      return;
    }
    if (file.size > MAX_BYTES) {
      setLocalError('File exceeds the 10 MB size limit.');
      return;
    }

    uploadMutation.mutate(file, {
      onSuccess: (doc) => {
        setSuccessMsg(`"${doc.filename}" processed (${doc.total_pages} pages, ${doc.total_chunks} chunks).`);
        setProgress(0);
      },
      onError: (err) => {
        setLocalError(extractApiErrorMessage(err, 'Failed to upload document.'));
        setProgress(0);
      },
    });
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      validateAndUpload(file);
    }
    e.target.value = '';
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      validateAndUpload(file);
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => !uploadMutation.isPending && fileInputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
          isDragging
            ? 'border-indigo-500 bg-indigo-50/70'
            : 'border-slate-200 bg-slate-50/50 hover:border-indigo-300 hover:bg-indigo-50/30'
        } ${uploadMutation.isPending ? 'pointer-events-none opacity-80' : ''}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.txt,application/pdf,text/plain"
          onChange={handleFileChange}
          className="hidden"
        />

        {uploadMutation.isPending ? (
          <>
            <Loader2 className="mb-3 h-9 w-9 animate-spin text-indigo-600" />
            <p className="text-sm font-medium text-slate-900">
              {progress < 100 ? `Uploading document (${progress}%)...` : 'Extracting text & generating embeddings...'}
            </p>
            <div className="mt-3 h-1.5 w-56 overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-indigo-600 transition-all duration-200"
                style={{ width: `${Math.max(progress, 15)}%` }}
              />
            </div>
          </>
        ) : (
          <>
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
              <UploadCloud className="h-6 w-6" />
            </div>
            <p className="text-sm font-medium text-slate-900">
              Click to upload or drag and drop a document
            </p>
            <p className="mt-1 flex items-center gap-1.5 text-xs text-slate-500">
              <FileUp className="h-3.5 w-3.5" />
              PDF or TXT up to 10 MB
            </p>
          </>
        )}
      </div>

      {localError && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{localError}</span>
        </div>
      )}

      {successMsg && (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-700">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}
    </div>
  );
}
