const base = import.meta.env.VITE_API_BASE ?? ''
const sessionKey = 'pathforward-conversation'

export type FactValue = string | boolean | number | null
export type Facts = Record<string, FactValue>
export interface Snapshot { revision: number; expires_at: string; facts: Facts; skipped: string[] }
export interface Question { fact: string; prompt: string; why: string }
export interface Decision {
  program: string
  title: string
  version: string
  data_kind: 'synthetic' | 'provider'
  disposition: 'true' | 'false' | 'unknown' | 'referral'
  explanations: string[]
  sources: string[]
}
export interface Owner { session_id: string; owner_token: string }

export class ApiError extends Error {
  constructor(readonly status: number, message: string) { super(message) }
}

async function request<T>(path: string, method = 'GET', body?: object, owner?: Owner): Promise<T> {
  const headers: Record<string, string> = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (owner) headers.Authorization = `Bearer ${owner.owner_token}`
  if (body && owner) headers['Idempotency-Key'] = crypto.randomUUID()
  const response = await fetch(`${base}${path}`, {
    method, headers, body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new ApiError(response.status, typeof data?.detail === 'string' ? data.detail : 'Request failed. Try again.')
  }
  return response.status === 204 ? undefined as T : response.json()
}

const root = '/api/v1/sessions'
const path = (owner: Owner) => `${root}/${encodeURIComponent(owner.session_id)}`

export const capabilities = () => request<{
  conversation_enabled?: boolean; extraction_enabled?: boolean; public_demo?: boolean
}>('/health')

export interface ExtractionExample {
  id: string
  title: string
  message: string
  proposals: Facts
}

export const extractionExamples = () =>
  request<{ mode: 'mocked'; examples: ExtractionExample[] }>('/api/v1/demo/extraction-examples')
export function remembered(): Owner | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(sessionKey) ?? 'null')
    return typeof value?.session_id === 'string' && typeof value?.owner_token === 'string' ? value : null
  } catch { return null }
}
export function forget() { sessionStorage.removeItem(sessionKey) }
export async function start(persona?: string) {
  const owner = await request<Owner>(root, 'POST', { synthetic: true, demo: true, persona })
  sessionStorage.setItem(sessionKey, JSON.stringify({ session_id: owner.session_id, owner_token: owner.owner_token }))
  return owner
}
export const snapshot = (owner: Owner) => request<Snapshot>(path(owner), 'GET', undefined, owner)
export const nextQuestion = (owner: Owner) =>
  request<{ revision: number; question: Question | null }>(`${path(owner)}/next-question`, 'GET', undefined, owner)
export const confirm = (owner: Owner, revision: number, facts: Facts, answeredQuestion?: string) =>
  request<{ revision: number }>(`${path(owner)}/facts`, 'PATCH', { expected_revision: revision, facts, answered_question: answeredQuestion }, owner)
export const questionEvent = (owner: Owner, revision: number, fact: string, event: 'skipped' | 'answered' | 'shown') =>
  request(`${path(owner)}/questions`, 'POST', { expected_revision: revision, fact, event }, owner)
export const screen = (owner: Owner, revision: number) =>
  request<{ decisions: Decision[] }>(`${path(owner)}/screen`, 'POST', { expected_revision: revision }, owner)
export const extract = (owner: Owner, revision: number, text: string) =>
  request<{ status: string; proposals: Facts }>(`${path(owner)}/extract`, 'POST', { expected_revision: revision, text }, owner)
export const remove = (owner: Owner) => request<void>(path(owner), 'DELETE', undefined, owner)
