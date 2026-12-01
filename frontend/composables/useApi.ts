import type { ApiResponse } from '~/types';

const SESSION_COOKIE = 'session-id';
const SESSION_STORAGE_KEY = 'lastik-session-id';
/** Keep guest cart identity across browser restarts (30 days). */
const SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 30;

function readStoredSessionId(): string | null {
  if (!import.meta.client) return null;
  try {
    const value = localStorage.getItem(SESSION_STORAGE_KEY);
    return value && value.trim() ? value.trim() : null;
  } catch {
    return null;
  }
}

function writeStoredSessionId(value: string | null) {
  if (!import.meta.client) return;
  try {
    if (value) localStorage.setItem(SESSION_STORAGE_KEY, value);
    else localStorage.removeItem(SESSION_STORAGE_KEY);
  } catch {
    // private mode / blocked storage
  }
}

export function useApi() {
  const config = useRuntimeConfig();
  const authStore = useAuthStore();
  const apiBase = config.public.apiBase.trim().replace(/\/$/, '');

  function useSessionCookie() {
    return useCookie<string | null>(SESSION_COOKIE, {
      maxAge: SESSION_MAX_AGE_SECONDS,
      path: '/',
      sameSite: 'lax',
      watch: true,
    });
  }

  function resolveSessionId(): string | null {
    const sessionId = useSessionCookie();
    if (sessionId.value) {
      writeStoredSessionId(sessionId.value);
      return sessionId.value;
    }
    const stored = readStoredSessionId();
    if (stored) {
      sessionId.value = stored;
      return stored;
    }
    return null;
  }

  function persistSessionId(value: string) {
    const sessionId = useSessionCookie();
    sessionId.value = value;
    writeStoredSessionId(value);
  }

  async function request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    if (authStore.token) {
      headers['Authorization'] = `Bearer ${authStore.token}`;
    }

    const activeSessionId = resolveSessionId();
    if (activeSessionId) {
      headers['X-Session-Id'] = activeSessionId;
    }

    const url = `${apiBase}${endpoint}`;
    // Catalog/product GETs must not use browser cache — stale/empty cached
    // responses caused intermittent empty product lists until hard refresh.
    const cacheMode: RequestCache = 'no-store';

    let response: Response;
    try {
      response = await fetch(url, {
        ...options,
        cache: cacheMode,
        headers,
      });
    } catch {
      throw new Error('اتصال به سرور برقرار نشد. بک‌اند را روی پورت ۳۰۰۱ اجرا کنید.');
    }

    let data: ApiResponse<T> & { message?: string; errors?: { message?: string }[] };
    try {
      data = await response.json();
    } catch {
      throw new Error(`پاسخ نامعتبر از سرور (${response.status})`);
    }

    if (!response.ok) {
      const fieldError = Array.isArray(data.errors) ? data.errors[0]?.message : undefined;
      const err = new Error(fieldError || data.message || 'خطایی رخ داد') as Error & {
        code?: string;
        retryAfter?: number;
        status?: number;
      };
      err.code = (data as { code?: string }).code;
      err.status = response.status;
      const retryAfter = Number((data as { retryAfter?: number }).retryAfter);
      if (Number.isFinite(retryAfter) && retryAfter > 0) err.retryAfter = retryAfter;
      throw err;
    }

    // Persist guest cart session from any cart-like payload
    const payload = data.data as { sessionId?: string } | null | undefined;
    if (payload?.sessionId) {
      persistSessionId(payload.sessionId);
    }

    return data;
  }

  async function upload<T>(
    endpoint: string,
    file: File,
    fieldName = 'image'
  ): Promise<ApiResponse<T>> {
    const formData = new FormData();
    formData.append(fieldName, file);

    const headers: Record<string, string> = {};
    if (authStore.token) {
      headers['Authorization'] = `Bearer ${authStore.token}`;
    }

    const response = await fetch(`${apiBase}${endpoint}`, {
      method: 'POST',
      headers,
      body: formData,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.message || 'خطا در آپلود فایل');
    }

    return data;
  }

  return {
    get: <T>(endpoint: string) => request<T>(endpoint),
    post: <T>(endpoint: string, body?: unknown) =>
      request<T>(endpoint, { method: 'POST', body: JSON.stringify(body) }),
    put: <T>(endpoint: string, body?: unknown) =>
      request<T>(endpoint, { method: 'PUT', body: JSON.stringify(body) }),
    delete: <T>(endpoint: string) =>
      request<T>(endpoint, { method: 'DELETE' }),
    upload,
  };
}
