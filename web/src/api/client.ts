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
  day: (date?: string) => request<import('../types').Day>('/day' + (date ? `?date=${date}` : '')),
  history: (from: string, to: string) =>
    request<import('../types').History>(`/history?date_from=${from}&date_to=${to}`),
  createHabit: (payload: import('../types').HabitCreatePayload) =>
    request<{ id: number }>('/habits', { method: 'POST', body: JSON.stringify(payload) }),
  deleteHabit: (id: number) => request<{ ok: boolean }>(`/habits/${id}`, { method: 'DELETE' }),
  setLog: (id: number, date: string, done: boolean) =>
    request<import('../types').Day>(`/habits/${id}/log`, {
      method: 'PUT',
      body: JSON.stringify({ date, done }),
    }),
  signal: (articleId: number, signalType: 'interesting' | 'not_interesting') =>
    fetch(`/api/news/${articleId}/signal`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ signal: signalType }),
      credentials: 'include',
    }).then(async (r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`)
      return r.json()
    }),
  news: () => request<import('../types').NewsResponse>('/news'),
  funDay: (date?: string) => request<import('../types').FunDay>('/fun/day' + (date ? `?date=${date}` : '')),
  funDraw: (kind: import('../types').FunKind, date?: string) =>
    request<import('../types').FunDay>('/fun/draw', {
      method: 'POST',
      body: JSON.stringify({ kind, date: date ?? null }),
    }),
}
