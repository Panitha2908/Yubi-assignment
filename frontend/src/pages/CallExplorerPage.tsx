import React, { useEffect, useState } from 'react'
import { Plus, Search, Upload, X } from 'lucide-react'
import { GateActionBadge, SeverityBadge } from '../components/Badges'
import { CallDetailModal } from '../components/CallDetailModal'
import { api } from '../services/api'
import type { CallDetail, CallSummary, PolicyRule } from '../types/api'

export function CallExplorerPage() {
  const [calls, setCalls] = useState<CallSummary[]>([])
  const [total, setTotal] = useState(0)
  const [rules, setRules] = useState<PolicyRule[]>([])
  const [search, setSearch] = useState('')
  const [ruleId, setRuleId] = useState('')
  const [severity, setSeverity] = useState('')
  const [date, setDate] = useState('')
  const [violatingOnly, setViolatingOnly] = useState(false)
  const [selectedCall, setSelectedCall] = useState<CallDetail | null>(null)
  const [showIngest, setShowIngest] = useState(false)
  const [statusMsg, setStatusMsg] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [callIdInput, setCallIdInput] = useState(`LIVE-${Date.now().toString().slice(-6)}`)
  const [agentIdInput, setAgentIdInput] = useState('agent-live-01')
  const [customerIdInput, setCustomerIdInput] = useState('cust_anon_9901')
  const [timezoneInput, setTimezoneInput] = useState('Asia/Kolkata')
  const [consentInput, setConsentInput] = useState('granted')
  const [customerUtterance, setCustomerUtterance] = useState('Yes, I consent, please explain the investment plan.')
  const [agentUtterance, setAgentUtterance] = useState('I guarantee that your investment will generate 20% returns.')

  const fetchCalls = async () => {
    setError(null)
    try {
      const res = await api.listCalls({
        search: search || undefined,
        rule_id: ruleId || undefined,
        severity: severity || undefined,
        date: date || undefined,
        violating_only: violatingOnly,
        limit: 100,
      })
      setCalls(res.items)
      setTotal(res.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load calls')
    }
  }

  useEffect(() => {
    void api.listRules().then(setRules).catch(() => {})
  }, [])

  useEffect(() => {
    void fetchCalls()
  }, [ruleId, severity, date, violatingOnly])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setError(null)
    setStatusMsg(null)
    try {
      const res = await api.uploadDataset(file)
      setStatusMsg(
        `Uploaded ${file.name}: ${res.ingested_count} ingested, ${res.skipped_duplicates} skipped duplicates.`
      )
      await fetchCalls()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      e.target.value = ''
    }
  }

  const handleIngestSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setStatusMsg(null)
    const nowIso = new Date().toISOString()
    const payload = {
      call_id: callIdInput.trim(),
      agent_id: agentIdInput.trim(),
      customer_id: customerIdInput.trim(),
      call_timestamp: nowIso,
      timezone: timezoneInput,
      channel: 'voice_outbound',
      consent_status: consentInput,
      domain: 'wealth_advisory',
      turns: [
        { turn_number: 1, speaker: 'CUSTOMER', text: customerUtterance, timestamp: nowIso },
        { turn_number: 2, speaker: 'AGENT', text: agentUtterance, timestamp: nowIso },
      ],
    }
    try {
      const created = await api.ingestCall(payload)
      setShowIngest(false)
      setCallIdInput(`LIVE-${Date.now().toString().slice(-6)}`)
      setStatusMsg(`Audited ${created.call_id}: action=${created.final_gate_action}, violations=${created.violation_count}`)
      setSelectedCall(created)
      await fetchCalls()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Call ingestion failed')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-slate-900">Call Explorer &amp; Conversation Ingestion</h2>
          <p className="text-xs text-slate-500">
            Search audited transcripts, compare original vs. remediated outputs, or ingest new conversations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white hover:bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 cursor-pointer shadow-sm">
            <Upload className="w-3.5 h-3.5 text-violet-600" />
            Upload JSON / CSV
            <input type="file" accept=".json,.csv" onChange={handleUpload} className="hidden" />
          </label>
          <button
            onClick={() => setShowIngest(true)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-700 hover:to-indigo-700 text-xs font-semibold text-white shadow-sm"
          >
            <Plus className="w-3.5 h-3.5" /> Audit New Call
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl px-4 py-2.5 text-xs font-medium">
          {statusMsg}
        </div>
      )}
      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-4 py-2.5 text-xs font-medium">
          {error}
        </div>
      )}

      {/* Search & Filters */}
      <div className="vigil-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="lg:col-span-2 flex gap-2">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && void fetchCalls()}
            placeholder="Search Call ID, Agent, Customer..."
            className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:border-violet-500"
          />
          <button
            onClick={() => void fetchCalls()}
            className="px-3 py-2 rounded-xl bg-violet-600 hover:bg-violet-700 text-xs text-white inline-flex items-center"
          >
            <Search className="w-3.5 h-3.5" />
          </button>
        </div>

        <select
          value={ruleId}
          onChange={(e) => setRuleId(e.target.value)}
          className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800"
        >
          <option value="">All Rules</option>
          {rules.map((r) => (
            <option key={r.rule_id} value={r.rule_id}>
              {r.rule_id} – {r.name}
            </option>
          ))}
        </select>

        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800"
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
          <option value="NONE">None</option>
        </select>

        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
          className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800"
        />

        <label className="flex items-center gap-2 text-xs font-medium text-slate-700 px-2">
          <input
            type="checkbox"
            checked={violatingOnly}
            onChange={(e) => setViolatingOnly(e.target.checked)}
            className="rounded border-slate-300 text-violet-600"
          />
          Violating Calls Only
        </label>
      </div>

      {/* Results Table */}
      <div className="vigil-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-100 text-xs font-medium text-slate-500">
          Showing {calls.length} of {total.toLocaleString()} audited conversations
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/80 text-slate-500 font-semibold">
              <tr>
                <th className="px-4 py-3">Call ID</th>
                <th className="px-4 py-3">Agent / Customer</th>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Turns</th>
                <th className="px-4 py-3">Violations</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Gate Action</th>
                <th className="px-4 py-3 text-right">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {calls.map((c) => (
                <tr
                  key={c.call_id}
                  onClick={() => void api.getCallDetail(c.call_id).then(setSelectedCall)}
                  className="hover:bg-violet-50/40 cursor-pointer transition-colors"
                >
                  <td className="px-4 py-3 font-mono font-semibold text-violet-700 whitespace-nowrap">{c.call_id}</td>
                  <td className="px-4 py-3 text-slate-700 whitespace-nowrap">
                    {c.agent_id} / <span className="text-slate-400">{c.customer_id}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                    {new Date(c.call_timestamp).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{c.total_turns}</td>
                  <td className="px-4 py-3 text-slate-700 font-medium">
                    {c.violation_count}
                    {c.warning_count > 0 && (
                      <span className="ml-1 text-[10px] text-amber-600">(+{c.warning_count} warn)</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <SeverityBadge severity={c.max_severity} />
                  </td>
                  <td className="px-4 py-3">
                    <GateActionBadge action={c.final_gate_action} />
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-slate-600">
                    {c.processing_ms.toFixed(2)} ms
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Live Single Call Ingestion Modal */}
      {showIngest && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={handleIngestSubmit}
            className="bg-white border border-slate-200 rounded-2xl max-w-xl w-full p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Ingest &amp; Verify Live Conversation</h3>
              <button type="button" onClick={() => setShowIngest(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="block text-slate-600 font-medium mb-1">Call ID</label>
                <input required value={callIdInput} onChange={(e) => setCallIdInput(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
              </div>
              <div>
                <label className="block text-slate-600 font-medium mb-1">Agent ID</label>
                <input required value={agentIdInput} onChange={(e) => setAgentIdInput(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
              </div>
              <div>
                <label className="block text-slate-600 font-medium mb-1">Customer ID (Anonymized)</label>
                <input required value={customerIdInput} onChange={(e) => setCustomerIdInput(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
              </div>
              <div>
                <label className="block text-slate-600 font-medium mb-1">Timezone</label>
                <input required value={timezoneInput} onChange={(e) => setTimezoneInput(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
              </div>
              <div className="col-span-2">
                <label className="block text-slate-600 font-medium mb-1">Initial Consent Status</label>
                <select value={consentInput} onChange={(e) => setConsentInput(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900">
                  <option value="granted">granted</option>
                  <option value="unknown">unknown</option>
                  <option value="revoked">revoked</option>
                </select>
              </div>
              <div className="col-span-2">
                <label className="block text-slate-600 font-medium mb-1">Customer Turn #1</label>
                <input required value={customerUtterance} onChange={(e) => setCustomerUtterance(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
              </div>
              <div className="col-span-2">
                <label className="block text-slate-600 font-medium mb-1">Agent Turn #2 (Evaluated &amp; Remediated)</label>
                <textarea required rows={3} value={agentUtterance} onChange={(e) => setAgentUtterance(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowIngest(false)} className="px-4 py-2 rounded-xl bg-slate-100 text-xs font-medium text-slate-700">
                Cancel
              </button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 text-white font-semibold text-xs">
                Verify &amp; Ingest Call
              </button>
            </div>
          </form>
        </div>
      )}

      <CallDetailModal call={selectedCall} onClose={() => setSelectedCall(null)} />
    </div>
  )
}
