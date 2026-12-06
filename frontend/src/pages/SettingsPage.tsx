import React, { useEffect, useState } from 'react'
import { Save } from 'lucide-react'
import { api } from '../services/api'
import type { PolicyRule } from '../types/api'

export function SettingsPage() {
  const [quietRule, setQuietRule] = useState<PolicyRule | null>(null)
  const [semRule, setSemRule] = useState<PolicyRule | null>(null)
  const [startHour, setStartHour] = useState(8)
  const [endHour, setEndHour] = useState(21)
  const [confThresh, setConfThresh] = useState(0.68)
  const [savedMsg, setSavedMsg] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void api
      .listRules()
      .then((rules) => {
        const q = rules.find((r) => r.rule_id === 'INV-TIME-001') || null
        const s = rules.find((r) => r.rule_id === 'INV-SEM-001') || null
        setQuietRule(q)
        setSemRule(s)
        if (q?.parameters?.start_hour !== undefined) setStartHour(Number(q.parameters.start_hour))
        if (q?.parameters?.end_hour !== undefined) setEndHour(Number(q.parameters.end_hour))
        if (s?.parameters?.confidence_threshold !== undefined)
          setConfThresh(Number(s.parameters.confidence_threshold))
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load settings'))
  }, [])

  const saveSettings = async (e: React.FormEvent) => {
    e.preventDefault()
    setSavedMsg(null)
    setError(null)
    try {
      if (quietRule) {
        await api.updateRule(quietRule.rule_id, {
          parameters: { ...quietRule.parameters, start_hour: startHour, end_hour: endHour },
        })
      }
      if (semRule) {
        await api.updateRule(semRule.rule_id, {
          parameters: { ...semRule.parameters, confidence_threshold: confThresh },
        })
      }
      setSavedMsg('Policy thresholds updated in SQLAlchemy database.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings')
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-base font-bold text-slate-900">Platform &amp; Policy Threshold Settings</h2>
        <p className="text-xs text-slate-500">
          Configure quiet-hours windows, semantic confidence thresholds, and inspect API links.
        </p>
      </div>

      {savedMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl px-4 py-2.5 text-xs font-medium">
          {savedMsg}
        </div>
      )}
      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-4 py-2.5 text-xs font-medium">
          {error}
        </div>
      )}

      <form onSubmit={saveSettings} className="vigil-card p-6 space-y-5 text-xs">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-slate-600 font-semibold mb-1">Quiet Hours Start (0–23)</label>
            <input
              type="number"
              min={0}
              max={23}
              value={startHour}
              onChange={(e) => setStartHour(Number(e.target.value))}
              className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
            />
          </div>
          <div>
            <label className="block text-slate-600 font-semibold mb-1">Quiet Hours End (1–24)</label>
            <input
              type="number"
              min={1}
              max={24}
              value={endHour}
              onChange={(e) => setEndHour(Number(e.target.value))}
              className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
            />
          </div>
          <div>
            <label className="block text-slate-600 font-semibold mb-1">Semantic Violation Threshold</label>
            <input
              type="number"
              step="0.01"
              min={0.3}
              max={0.99}
              value={confThresh}
              onChange={(e) => setConfThresh(Number(e.target.value))}
              className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 text-white font-semibold shadow-sm"
          >
            <Save className="w-3.5 h-3.5" /> Save Policy Thresholds
          </button>
        </div>
      </form>

      <div className="vigil-card p-6 space-y-2 text-xs">
        <h3 className="text-sm font-bold text-slate-900">Developer Endpoints</h3>
        <p className="text-slate-600">
          Interactive FastAPI OpenAPI Swagger documentation:{' '}
          <a href="/docs" target="_blank" rel="noreferrer" className="text-violet-700 font-semibold underline">
            /docs
          </a>
        </p>
        <p className="text-slate-600">
          Health Probe:{' '}
          <a href="/health" target="_blank" rel="noreferrer" className="text-violet-700 font-semibold underline">
            /health
          </a>
        </p>
      </div>
    </div>
  )
}
