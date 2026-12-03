import { apiClient } from './api';
import type {
  AskPayload,
  AskResponseData,
  ChatMessage,
  Conversation,
  DocumentItem,
  User,
} from '../types';

export const authService = {
  async register(payload: { name: string; email: string; password: string }): Promise<User> {
    const res = await apiClient.post<{ success: boolean; data: { user: User } }>('/auth/register', payload);
    return res.data.data.user;
  },

  async login(payload: { email: string; password: string }): Promise<User> {
    const res = await apiClient.post<{ success: boolean; data: { user: User } }>('/auth/login', payload);
    return res.data.data.user;
  },

  async logout(): Promise<void> {
    await apiClient.post('/auth/logout');
  },

  async me(): Promise<User> {
    const res = await apiClient.get<{ success: boolean; data: { user: User } }>('/auth/me');
    return res.data.data.user;
  },
};

export const documentService = {
  async list(): Promise<DocumentItem[]> {
    const res = await apiClient.get<{ success: boolean; data: { documents: DocumentItem[] } }>('/documents');
    return res.data.data.documents;
  },

  async getById(documentId: string): Promise<DocumentItem> {
    const res = await apiClient.get<{ success: boolean; data: { document: DocumentItem } }>(
      `/documents/${documentId}`,
    );
    return res.data.data.document;
  },

  async upload(file: File, onProgress?: (percent: number) => void): Promise<DocumentItem> {
    const formData = new FormData();
    formData.append('file', file);
    const res = await apiClient.post<{ success: boolean; data: { document: DocumentItem } }>(
      '/documents/upload',
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      },
    );
    return res.data.data.document;
  },

  async remove(documentId: string): Promise<void> {
    await apiClient.delete(`/documents/${documentId}`);
  },
};

export const chatService = {
  async ask(payload: AskPayload): Promise<AskResponseData> {
    const res = await apiClient.post<{ success: boolean; data: AskResponseData }>('/chat/ask', payload);
    return res.data.data;
  },

  async listConversations(): Promise<Conversation[]> {
    const res = await apiClient.get<{ success: boolean; data: { conversations: Conversation[] } }>(
      '/chat/conversations',
    );
    return res.data.data.conversations;
  },

  async getConversation(
    conversationId: string,
  ): Promise<{ conversation: Conversation; messages: ChatMessage[] }> {
    const res = await apiClient.get<{
      success: boolean;
      data: { conversation: Conversation; messages: ChatMessage[] };
    }>(`/chat/conversations/${conversationId}`);
    return res.data.data;
  },

  async deleteConversation(conversationId: string): Promise<void> {
    await apiClient.delete(`/chat/conversations/${conversationId}`);
  },
};
