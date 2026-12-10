import type { ApiErrorDetail } from '../types'

export class ApiError extends Error {
  code: string
  field: string | null
  constructor(d: ApiErrorDetail) {
    super(d.message)
    this.code = d.code
    this.field = d.field
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  const text = await res.text()
  const body = text ? JSON.parse(text) : null
  if (!res.ok) {
    const detail = body?.detail
    throw new ApiError(
      typeof detail === 'object' && detail?.code
        ? detail
        : { code: 'http_error', message: `Ошибка ${res.status}`, field: null },
    )
  }
  return body as T
}

export const api = {
  bootstrap: () => request<import('../types').Bootstrap>('/bootstrap'),
  patchProfile: (payload: Record<string, unknown>) =>
    request<{ profile: import('../types').Profile }>('/profile', { method: 'PATCH', body: JSON.stringify(payload) }),
  putInterests: (tags: string[]) =>
    request<{ interests: import('../types').Interest[] }>('/interests', { method: 'PUT', body: JSON.stringify({ tags }) }),
  reset: (scope: 'deltas' | 'learning' | 'all') =>
    request<import('../types').Bootstrap>('/session/reset', { method: 'POST', body: JSON.stringify({ scope }) }),
}