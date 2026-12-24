import type { Heatmap, Place, Plan, TripRequest } from '@/types'

export type FieldErrors = Partial<Record<keyof TripRequest, string>>

export class ApiError extends Error {
  fields: FieldErrors

  constructor(message: string, fields: FieldErrors = {}) {
    super(message)
    this.fields = fields
  }
}

// Empty when the same server has the page and the API.
const API_URL = import.meta.env.VITE_API_URL ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(API_URL + path, init)
  } catch (error) {
    if (init?.signal?.aborted) throw error
    throw new ApiError('Could not reach the server. Check your connection and try again.')
  }
  const body = await response.json().catch(() => {
    // Cancelled while the body was arriving: there is no answer to show.
    init?.signal?.throwIfAborted()
    return null
  })
  if (response.ok && body === null) {
    throw new ApiError('The answer of the server was incomplete. Please try again.')
  }
  if (!response.ok) {
    const fields = Object.fromEntries(
      Object.entries(body?.errors ?? {}).map(([field, value]) => [field, firstMessage(value)]),
    )
    throw new ApiError(body?.detail ?? 'Something went wrong. Please try again.', fields)
  }
  return body as T
}

/** DRF errors may be nested: {origin: {lat: ["..."]}} */
function firstMessage(value: unknown): string {
  if (typeof value === 'string') return value
  if (value && typeof value === 'object') return firstMessage(Object.values(value)[0])
  return 'Check this field.'
}

export const checkServer = async (signal: AbortSignal) => {
  await request('/api/health/', { signal })
}

export const searchPlaces = (query: string, signal: AbortSignal) =>
  request<Place[]>(`/api/geocode/?q=${encodeURIComponent(query)}`, { signal })

export const createPlan = (trip: TripRequest, signal: AbortSignal) =>
  request<Plan>('/api/routes/plan/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(trip),
    signal,
  })

export const getHeatmap = (planId: string, signal: AbortSignal) =>
  request<Heatmap>(`/api/routes/heatmap/?plan_id=${planId}`, { signal })
