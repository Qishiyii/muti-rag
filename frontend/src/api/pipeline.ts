import { api } from './client';

export interface PipelineStageDetail {
  stage: string;
  state: string;
  external_id?: string | null;
  progress?: Record<string, unknown> | null;
  artifacts?: Record<string, unknown> | null;
  error_message?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface PipelineStatus {
  document_id: string;
  overall_state: string;
  current_stage?: string | null;
  stages: PipelineStageDetail[];
}

export interface PipelineTriggerRequest {
  stages?: string[];
  force?: boolean;
}

export interface PipelineStageInit {
  stage: string;
  task_id: string;
  state: string;
}

export interface PipelineTriggerResponse {
  pipeline_id: string;
  stages: PipelineStageInit[];
}

export function getPipeline(documentId: string): Promise<PipelineStatus> {
  return api.get<PipelineStatus>(`/documents/${documentId}/pipeline`);
}

export function triggerPipeline(documentId: string, body: PipelineTriggerRequest): Promise<PipelineTriggerResponse> {
  return api.post<PipelineTriggerResponse>(`/documents/${documentId}/pipeline`, body);
}

export function getTask(taskId: string): Promise<PipelineStageDetail> {
  return api.get<PipelineStageDetail>(`/pipeline/tasks/${taskId}`);
}

export function cancelTask(taskId: string): Promise<{ task_id: string; state: string }> {
  return api.post(`/pipeline/tasks/${taskId}/cancel`);
}

export function retryTask(taskId: string): Promise<{ task_id: string; state: string }> {
  return api.post(`/pipeline/tasks/${taskId}/retry`);
}
