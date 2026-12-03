import type { IntakeProfile, IntakeResponse, RoutingResult } from './types'

const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })

  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }))
    const err = new Error((detail as { detail?: string }).detail ?? 'Request failed')
    ;(err as Error & { status: number }).status = res.status
    throw err
  }

  return res.json() as Promise<T>
}

export async function submitIntake(profile: IntakeProfile): Promise<IntakeResponse> {
  return request<IntakeResponse>('/api/intake', {
    method: 'POST',
    body: JSON.stringify(profile),
  })
}

export function fetchResults(sessionId: string): Promise<RoutingResult> {
  return request<RoutingResult>(resultPath(sessionId), { headers: ownerHeaders(sessionId) })
}

export async function deleteResults(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE}${resultPath(sessionId)}`, {
    method: 'DELETE',
    headers: ownerHeaders(sessionId),
  })
  if (!res.ok && res.status !== 404) throw new Error('Could not delete this result.')
  sessionStorage.removeItem(`pathforward:${sessionId}`)
}

function resultPath(sessionId: string): string {
  return `/api/results/${encodeURIComponent(sessionId)}`
}

function ownerHeaders(sessionId: string): HeadersInit {
  const token = sessionStorage.getItem(`pathforward:${sessionId}`)
  return token ? { Authorization: `Bearer ${token}` } : {}
}
