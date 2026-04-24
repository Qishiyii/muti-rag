import { api } from './client';

export interface DocumentItem {
  document_id: string;
  filename: string;
  status: string;
  page_count?: number;
  size_bytes: number;
  language?: string;
  tags?: string[];
  created_at: string;
  indexed_at?: string;
  error?: { code?: string; message?: string } | null;
}

export interface DocumentList {
  items: DocumentItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentCreated {
  document_id: string;
  status: string;
  filename: string;
  size_bytes: number;
  storage_uri: string;
  pipeline?: { task_id?: string; stage?: string; state?: string } | null;
  created_at: string;
}

export interface DocumentDetail {
  document_id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  page_count?: number;
  status: string;
  parser_options?: Record<string, unknown>;
  artifacts?: Record<string, string>;
  stats?: {
    extraction_count: number;
    by_class: Record<string, number>;
  };
  created_at: string;
  updated_at: string;
  error?: { code?: string; message?: string } | null;
}

export function listDocuments(params?: {
  status_filter?: string;
  page?: number;
  page_size?: number;
}): Promise<DocumentList> {
  return api.get<DocumentList>('/documents', params as Record<string, string | number | undefined>);
}

export function getDocument(id: string): Promise<DocumentDetail> {
  return api.get<DocumentDetail>(`/documents/${id}`);
}

export function uploadDocument(formData: FormData): Promise<DocumentCreated> {
  return api.postForm<DocumentCreated>('/documents', formData);
}

export function deleteDocument(id: string): Promise<void> {
  return api.del(`/documents/${id}`);
}

export function getMarkdown(id: string): Promise<string> {
  return api.get<string>(`/documents/${id}/markdown`);
}

export function getLayout(id: string): Promise<Record<string, unknown>> {
  return api.get<Record<string, unknown>>(`/documents/${id}/layout`);
}
