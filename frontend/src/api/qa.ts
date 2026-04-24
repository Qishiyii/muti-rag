import { api } from './client';

export interface SessionCreateRequest {
  document_ids?: string[];
  title?: string;
}

export interface SessionCreateResponse {
  session_id: string;
  title?: string;
  created_at: string;
}

export interface QueryRequest {
  question: string;
  options?: {
    top_k?: number;
    similarity_threshold?: number;
    max_retrieve_attempts?: number;
    return_retrieval_context?: boolean;
  };
}

export interface QASource {
  extraction_id: string;
  extraction_class: string;
  extraction_text: string;
  document_id: string;
  page_idx: number;
  pixel_bbox?: number[];
  score: number;
}

export interface QAResponse {
  session_id: string;
  message_id: string;
  answer: string;
  sources: QASource[];
  retrieved: boolean;
  last_node: string;
  retrieval_context?: string[];
  usage?: { prompt_tokens?: number; completion_tokens?: number };
  latency_ms: number;
}

export interface QAMessage {
  id: string;
  role: string;
  content: string;
  sources?: QASource[];
  trace?: Record<string, unknown>;
  usage?: Record<string, unknown>;
  latency_ms?: number;
  created_at: string;
}

export interface QAMessagesList {
  session_id: string;
  messages: QAMessage[];
}

export interface QAFeedbackRequest {
  message_id: string;
  rating: 'up' | 'down';
  comment?: string;
}

export function createSession(body: SessionCreateRequest): Promise<SessionCreateResponse> {
  return api.post<SessionCreateResponse>('/qa/sessions', body);
}

export function query(
  sessionId: string,
  body: QueryRequest,
): Promise<QAResponse> {
  return api.post<QAResponse>(`/qa/sessions/${sessionId}/query`, body);
}

export function listMessages(sessionId: string): Promise<QAMessagesList> {
  return api.get<QAMessagesList>(`/qa/sessions/${sessionId}/messages`);
}

export function deleteSession(sessionId: string): Promise<void> {
  return api.del(`/qa/sessions/${sessionId}`);
}

export function sendFeedback(body: QAFeedbackRequest): Promise<{ ok: boolean }> {
  return api.post('/qa/feedback', body);
}
