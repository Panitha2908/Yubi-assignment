import type {
  AnalyticsSummary,
  BenchmarkResult,
  CallDetail,
  CallSummary,
  LedgerEntry,
  LedgerVerifyResult,
  PolicyRule,
  TamperSimulationResult,
  ViolationsAnalytics,
} from '../types/api'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init)
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (body?.detail) detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
      // ignore json parse error
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  getAnalyticsSummary: () => request<AnalyticsSummary>('/api/v1/analytics/summary'),
  getViolationsAnalytics: () => request<ViolationsAnalytics>('/api/v1/analytics/violations'),

  listCalls: (params: {
    search?: string
    rule_id?: string
    severity?: string
    date?: string
    violating_only?: boolean
    limit?: number
    offset?: number
  }) => {
    const qs = new URLSearchParams()
    if (params.search) qs.set('search', params.search)
    if (params.rule_id) qs.set('rule_id', params.rule_id)
    if (params.severity) qs.set('severity', params.severity)
    if (params.date) qs.set('date', params.date)
    if (params.violating_only) qs.set('violating_only', 'true')
    if (params.limit) qs.set('limit', String(params.limit))
    if (params.offset) qs.set('offset', String(params.offset))
    return request<{ total: number; items: CallSummary[] }>(`/api/v1/calls?${qs.toString()}`)
  },

  getCallDetail: (callId: string) => request<CallDetail>(`/api/v1/calls/${encodeURIComponent(callId)}`),

  ingestCall: (payload: unknown) =>
    request<CallDetail>('/api/v1/calls/ingest', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  uploadDataset: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<{ ingested_count: number; skipped_duplicates: number; errors: Array<{ call_id: string; error: string }> }>(
      '/api/v1/calls/upload',
      { method: 'POST', body: form }
    )
  },

  listRules: () => request<PolicyRule[]>('/api/v1/rules'),
  createRule: (payload: unknown) =>
    request<PolicyRule>('/api/v1/rules', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateRule: (ruleId: string, payload: Partial<PolicyRule>) =>
    request<PolicyRule>(`/api/v1/rules/${encodeURIComponent(ruleId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getLedger: (limit = 100, offset = 0) =>
    request<{ total: number; items: LedgerEntry[] }>(`/api/v1/audit/ledger?limit=${limit}&offset=${offset}`),
  verifyLedger: () => request<LedgerVerifyResult>('/api/v1/audit/verify'),
  simulateTamper: (seq?: number, tamperedText?: string) =>
    request<TamperSimulationResult>('/api/v1/audit/tamper-simulation', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        seq: seq ?? null,
        tampered_text: tamperedText || '[TAMPERED_RECORD] Simulated post-write alteration',
      }),
    }),
  restoreLedger: () =>
    request<LedgerVerifyResult>('/api/v1/audit/restore', { method: 'POST' }),

  runBenchmark: (payload: {
    num_calls: number
    seed: number
    label: string
    include_long_calls: boolean
    include_adversarial: boolean
  }) =>
    request<BenchmarkResult>('/api/v1/benchmark/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  listBenchmarks: () => request<BenchmarkResult[]>('/api/v1/benchmark/results'),
}
