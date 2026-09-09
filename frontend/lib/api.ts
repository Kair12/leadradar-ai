let accessToken: string | null = null;
let refreshing: Promise<boolean> | null = null;
export function setToken(token: string | null) {
  accessToken = token;
}
export async function restore() {
  const perform = () =>
    fetch('/api/v1/auth/refresh', { method: 'POST', credentials: 'include' })
      .then(async (r) => {
        if (!r.ok) return false;
        accessToken = (await r.json()).access_token;
        return true;
      })
      .catch(() => false);
  if (!refreshing) {
    // Refresh cookies are shared by tabs; serialize rotation across tabs to avoid consuming one token twice.
    refreshing = (async () =>
      typeof navigator !== 'undefined' && navigator.locks
        ? navigator.locks.request('leadradar-refresh', perform)
        : perform())().finally(() => {
      refreshing = null;
    });
  }
  return refreshing;
}
export async function api<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const response = await fetch('/api/v1' + path, {
    ...options,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      ...options.headers,
    },
  });
  if (response.status === 401 && retry && !path.startsWith('/auth/') && (await restore()))
    return api<T>(path, options, false);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error?.message || 'Не удалось выполнить запрос');
  return data as T;
}
export const send = (method: string, data?: unknown): RequestInit => ({
  method,
  ...(data !== undefined ? { body: JSON.stringify(data) } : {}),
});
