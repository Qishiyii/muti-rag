import { api } from './client';

export interface ExtractionItem {
  extraction_id: string;
  extraction_class: string;
  extraction_text: string;
  document_id: string;
  page_idx: number;
  block_type?: string;
  pixel_bbox?: number[];
  normalized_bbox?: number[];
  char_interval?: Record<string, unknown>;
  alignment_status?: string;
  attributes?: Record<string, unknown>;
}

export interface ExtractionList {
  items: ExtractionItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface HighlightItem {
  extraction_id: string;
  extraction_class: string;
  pixel_bbox: number[];
}

export interface PageHighlights {
  page_idx: number;
  page_size?: number[];
  highlights: HighlightItem[];
}

export function listExtractions(
  documentId: string,
  params?: {
    extraction_class?: string;
    page_idx?: number;
    block_type?: string;
    q?: string;
    page?: number;
    page_size?: number;
  },
): Promise<ExtractionList> {
  return api.get<ExtractionList>(
    `/documents/${documentId}/extractions`,
    params as Record<string, string | number | undefined>,
  );
}

export function getExtraction(extractionId: string): Promise<ExtractionItem> {
  return api.get<ExtractionItem>(`/extractions/${extractionId}`);
}

export function getPageHighlights(documentId: string, pageIdx: number): Promise<PageHighlights> {
  return api.get<PageHighlights>(`/documents/${documentId}/pages/${pageIdx}/highlights`);
}

export function exportExtractions(documentId: string, format: string = 'jsonl'): Promise<Response> {
  return fetch(`/api/v1/documents/${documentId}/extractions/export?format=${format}`);
}
