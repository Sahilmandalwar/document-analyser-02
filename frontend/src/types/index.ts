export interface User {
  id: string;
  name: string;
  email: string;
}

export interface DocumentItem {
  id: string;
  user_id: string;
  filename: string;
  stored_filename: string;
  file_type: 'pdf' | 'txt' | string;
  status: 'PROCESSING' | 'READY' | 'FAILED' | string;
  total_pages: number;
  total_chunks: number;
  created_at: string;
}

export interface SourceCitation {
  source_id: string;
  document_id: string;
  filename: string;
  page_number: number;
  chunk_text: string;
  distance: number;
}

export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  document_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  user_id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  sources?: SourceCitation[];
  context_found?: boolean;
}

export interface AskPayload {
  question: string;
  document_ids: string[];
  conversation_id: string | null;
}

export interface AskResponseData {
  conversation_id: string;
  message_id: string;
  answer: string;
  context_found: boolean;
  sources: SourceCitation[];
}

export interface ApiErrorResponse {
  success: false;
  message: string;
  error_code?: string;
}
