const BASE_URL = '/api/v1';

class ApiError extends Error {
  code: string;
  status: number;
  details?: Record<string, unknown>;

  constructor(message: string, code: string, status: number, details?: Record<string, unknown>) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  // 204 No Content
  if (res.status === 204) {
    return undefined as T;
  }

  const contentType = res.headers.get('content-type') || '';

  if (!res.ok) {
    let errorBody: Record<string, unknown> = {};
    try {
      errorBody = await res.json();
    } catch {
      // ignore json parse error
    }
    throw new ApiError(
      (errorBody as any)?.error?.message || res.statusText,
      (errorBody as any)?.error?.code || 'UNKNOWN_ERROR',
      res.status,
      (errorBody as any)?.error?.details,
    );
  }

  if (contentType.includes('text/markdown')) {
    return res.text() as T;
  }

  return res.json() as Promise<T>;
}

/** GET */
function get<T>(path: string, params?: Record<string, string | number | undefined | null>): Promise<T> {
  let query = '';
  if (params) {
    const sp = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== null && v !== '') {
        sp.set(k, String(v));
      }
    }
    const qs = sp.toString();
    if (qs) query = `?${qs}`;
  }
  return request<T>(`${path}${query}`);
}

/** POST (JSON body) */
function post<T>(path: string, body?: unknown): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
}

/** POST multipart */
function postForm<T>(path: string, formData: FormData): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: {}, // let browser set Content-Type with boundary
    body: formData,
  });
}

/** DELETE */
function del<T = void>(path: string): Promise<T> {
  return request<T>(path, { method: 'DELETE' });
}

export const api = { get, post, postForm, del };
export { ApiError };
