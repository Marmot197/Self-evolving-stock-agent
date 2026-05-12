const BASE = '/api/v1'

async function req<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
  return res.json()
}

// ── Agent control ─────────────────────────────────────────────────────────────

export interface TrainingRequest {
  tickers: string[]
  training_days?: number
  start_date?: string
  end_date?: string
  params?: Record<string, number>
}

export const startTraining = (body: TrainingRequest) =>
  req<{ session_id: string; status: string; message: string }>(
    '/agent/start-training', { method: 'POST', body: JSON.stringify(body) })

export const agentQuery = (query: string, session_id?: string) =>
  req<Record<string, unknown>>('/agent/query', {
    method: 'POST',
    body: JSON.stringify({ query, session_id }),
  })

export const agentStatus = () => req<{
  mode: string; session_id: string | null; stats: Record<string, number>
}>('/agent/status')

export const stopAgent = () => req<{ status: string }>('/agent/stop', { method: 'POST' })

// ── Params ────────────────────────────────────────────────────────────────────

export interface AgentParams {
  top_k_skills: number
  top_k_memories: number
  hardcase_threshold: number
  ppo_learning_rate: number
  designer_priority_decay_steps: number
  judge_failure_threshold: number
  training_days: number
}

export const getParams = () => req<AgentParams>('/params')
export const updateParams = (body: Partial<AgentParams>) =>
  req<AgentParams>('/params', { method: 'PATCH', body: JSON.stringify(body) })

// ── Skills ────────────────────────────────────────────────────────────────────

export interface Skill {
  id: string; name: string; purpose: string; accuracy: number
  usage_count: number; priority_boost: number; boost_remaining: number
  created_by: string; created_at: string
  when_to_use?: string; how_to_apply?: string; constraints?: string
}

export const getSkills = (active_only = false) =>
  req<{ skills: Skill[]; total: number }>(`/skills?active_only=${active_only}`)

export const getSkill = (id: string) => req<Skill>(`/skills/${id}`)

// ── Memories ──────────────────────────────────────────────────────────────────

export interface MemoryEntry {
  id: string; content: string; ticker: string | null
  context_date: string; usage_count: number
}

export const getMemories = (ticker?: string, limit = 20, offset = 0) =>
  req<{ memories: MemoryEntry[]; total: number }>(
    `/memories?limit=${limit}&offset=${offset}${ticker ? `&ticker=${ticker}` : ''}`)

// ── Hardcases ─────────────────────────────────────────────────────────────────

export interface Hardcase {
  id: string; query: string; judge_score: number; failure_type: string
  judge_explanation: string; is_processed: boolean; created_at: string
}

export const getHardcases = (processed?: boolean, limit = 20) =>
  req<{ hardcases: Hardcase[]; total: number }>(
    `/hardcases?limit=${limit}${processed != null ? `&processed=${processed}` : ''}`)

// ── Evolution Logs ────────────────────────────────────────────────────────────

export const getEvolutionLogs = () =>
  req<{ logs: Record<string, unknown>[] }>('/evolution-logs')

// ── Subscriptions ─────────────────────────────────────────────────────────────

export const createSubscription = (body: {
  chat_id: string; tickers: string[]; frequency: string
  send_time: string; timezone: string
}) => req<{ id: string; status: string }>('/subscriptions', {
  method: 'POST', body: JSON.stringify(body),
})

export const deleteSubscription = (id: string) =>
  req<void>(`/subscriptions/${id}`, { method: 'DELETE' })
