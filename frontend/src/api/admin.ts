import { api } from './client';

export interface HealthResponse {
  status: string;
  app_env: string;
  mineru_mock: boolean;
  llm_mock: boolean;
}

export interface ReadyResponse {
  status: string;
  db: boolean;
  faiss_size: number;
  storage_root: string;
}

export interface AdminStats {
  documents: number;
  extractions: number;
  pending_or_running_tasks: number;
  faiss_size: number;
}

export interface MineruQuota {
  daily_limit: number;
  used_today: number;
  remaining: number;
  mock_mode: boolean;
}

export interface AdminModels {
  llm: {
    provider: string;
    model_id: string;
    base_url: string;
    configured: boolean;
  };
  mineru: {
    model_version: string;
    language: string;
    configured: boolean;
  };
  embedding: {
    provider: string;
    dim: number;
    note: string;
  };
}

export function getHealth(): Promise<HealthResponse> {
  return api.get<HealthResponse>('/health');
}

export function getReady(): Promise<ReadyResponse> {
  return api.get<ReadyResponse>('/ready');
}

export function getAdminStats(): Promise<AdminStats> {
  return api.get<AdminStats>('/admin/stats');
}

export function getMineruQuota(): Promise<MineruQuota> {
  return api.get<MineruQuota>('/admin/quota/mineru');
}

export function getAdminModels(): Promise<AdminModels> {
  return api.get<AdminModels>('/admin/models');
}
