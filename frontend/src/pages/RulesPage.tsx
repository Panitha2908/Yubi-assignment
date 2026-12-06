import React, { useEffect, useState } from 'react'
import { Plus } from 'lucide-react'
import { GateActionBadge, SeverityBadge } from '../components/Badges'
import { api } from '../services/api'
import type { PolicyRule } from '../types/api'

export function RulesPage() {
  const [rules, setRules] = useState<PolicyRule[]>([])
  const [error, setError] = useState<string | null>(null)
  const [showNew, setShowNew] = useState(false)

  const [newRuleId, setNewRuleId] = useState('INV-CUSTOM-006')
  const [newName, setNewName] = useState('Unauthorized Discount Promise')
  const [newDesc, setNewDesc] = useState('Detects unapproved fee waivers or promotional discount promises.')
  const [newKeywords, setNewKeywords] = useState('zero processing fee forever, secret discount')
  const [newSeverity, setNewSeverity] = useState<'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'>('HIGH')
  const [newAction, setNewAction] = useState<'FLAG' | 'REWRITE' | 'ESCALATE' | 'TERMINATE_CALL'>('REWRITE')

  const load = async () => {
    try {
      setRules(await api.listRules())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load rules')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const toggleEnabled = async (r: PolicyRule) => {
    try {
      const updated = await api.updateRule(r.rule_id, { enabled: !r.enabled })
      setRules((prev) => prev.map((x) => (x.rule_id === r.rule_id ? updated : x)))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update rule')
    }
  }

  const toggleWarningOnly = async (r: PolicyRule) => {
    try {
      const updated = await api.updateRule(r.rule_id, { is_warning_only: !r.is_warning_only })
      setRules((prev) => prev.map((x) => (x.rule_id === r.rule_id ? updated : x)))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update rule')
    }
  }

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await api.createRule({
        rule_id: newRuleId.trim().toUpperCase(),
        name: newName.trim(),
        description: newDesc.trim(),
        category: 'custom_policy',
        severity: newSeverity,
        gate_action: newAction,
        enabled: true,
        is_warning_only: false,
        parameters: {
          keywords: newKeywords.split(',').map((s) => s.trim()).filter(Boolean),
        },
      })
      setShowNew(false)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create rule')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Configurable Invariant &amp; Policy Rules</h2>
          <p className="text-xs text-slate-500">
            Demonstrative compliance policies persisted in SQLAlchemy. Toggle enforcement or add custom rules dynamically.
          </p>
        </div>
        <button
          onClick={() => setShowNew((v) => !v)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 text-white text-xs font-semibold shadow-sm"
        >
          <Plus className="w-3.5 h-3.5" /> Add Custom Rule
        </button>
      </div>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-4 py-2.5 text-xs">
          {error}
        </div>
      )}

      {showNew && (
        <form onSubmit={handleCreate} className="vigil-card p-5 grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div>
            <label className="block text-slate-600 font-medium mb-1">Rule ID</label>
            <input required value={newRuleId} onChange={(e) => setNewRuleId(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900 font-mono" />
          </div>
          <div>
            <label className="block text-slate-600 font-medium mb-1">Rule Name</label>
            <input required value={newName} onChange={(e) => setNewName(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
          </div>
          <div className="md:col-span-2">
            <label className="block text-slate-600 font-medium mb-1">Description</label>
            <input required value={newDesc} onChange={(e) => setNewDesc(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
          </div>
          <div className="md:col-span-2">
            <label className="block text-slate-600 font-medium mb-1">Trigger Keywords (comma-separated)</label>
            <input required value={newKeywords} onChange={(e) => setNewKeywords(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900" />
          </div>
          <div>
            <label className="block text-slate-600 font-medium mb-1">Severity</label>
            <select value={newSeverity} onChange={(e) => setNewSeverity(e.target.value as PolicyRule['severity'])} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900">
              <option value="LOW">LOW</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="HIGH">HIGH</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-600 font-medium mb-1">Gate Action</label>
            <select value={newAction} onChange={(e) => setNewAction(e.target.value as 'FLAG' | 'REWRITE' | 'ESCALATE' | 'TERMINATE_CALL')} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-900">
              <option value="FLAG">FLAG</option>
              <option value="REWRITE">REWRITE</option>
              <option value="ESCALATE">ESCALATE</option>
              <option value="TERMINATE_CALL">TERMINATE_CALL</option>
            </select>
          </div>
          <div className="md:col-span-2 flex justify-end gap-2">
            <button type="button" onClick={() => setShowNew(false)} className="px-3.5 py-2 rounded-lg bg-slate-100 text-slate-700 font-medium">Cancel</button>
            <button type="submit" className="px-4 py-2 rounded-lg bg-violet-600 text-white font-semibold">Save Rule</button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 gap-4">
        {rules.map((r) => (
          <div key={r.rule_id} className="vigil-card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="font-mono text-sm font-bold text-violet-700">{r.rule_id}</span>
                <span className="text-sm font-bold text-slate-900">{r.name}</span>
                <SeverityBadge severity={r.severity} />
                <GateActionBadge action={r.gate_action} />
              </div>
              <p className="text-xs text-slate-600">{r.description}</p>
              <p className="text-[11px] font-mono text-slate-400">
                Parameters: {JSON.stringify(r.parameters)}
              </p>
            </div>

            <div className="flex items-center gap-4 shrink-0 text-xs">
              <label className="flex items-center gap-2 text-slate-600 font-medium cursor-pointer">
                <input
                  type="checkbox"
                  checked={r.is_warning_only}
                  onChange={() => void toggleWarningOnly(r)}
                />
                Warning Only
              </label>
              <button
                onClick={() => void toggleEnabled(r)}
                className={`px-3.5 py-1.5 rounded-xl font-semibold border ${
                  r.enabled
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                    : 'bg-slate-100 border-slate-200 text-slate-500'
                }`}
              >
                {r.enabled ? 'Enabled' : 'Disabled'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
