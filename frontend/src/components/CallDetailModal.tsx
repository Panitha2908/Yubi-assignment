import React from 'react'
import { X, ShieldAlert, CheckCircle2, ArrowRight } from 'lucide-react'
import type { CallDetail } from '../types/api'
import { GateActionBadge, SeverityBadge } from './Badges'

interface Props {
  call: CallDetail | null
  onClose: () => void
}

export function CallDetailModal({ call, onClose }: Props) {
  if (!call) return null

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white border border-slate-200 rounded-2xl max-w-4xl w-full max-h-[88vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h3 className="text-lg font-bold text-slate-900 font-mono">{call.call_id}</h3>
              <GateActionBadge action={call.final_gate_action} />
              <SeverityBadge severity={call.max_severity} />
              {call.is_synthetic && (
                <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 font-medium">
                  Synthetic
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Agent: {call.agent_id} • Customer: {call.customer_id} • Channel: {call.channel} • Timezone: {call.timezone} • Consent: {call.consent_status}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="overflow-y-auto p-6 space-y-6">
          {call.violations.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                Detected Violations &amp; Warnings ({call.violations.length})
              </h4>
              <div className="space-y-2">
                {call.violations.map((v, idx) => (
                  <div
                    key={`${v.rule_id}-${v.turn_number}-${idx}`}
                    className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 flex items-start justify-between gap-4"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <ShieldAlert className="w-4 h-4 text-amber-500 shrink-0" />
                        <span className="text-xs font-mono font-semibold text-violet-700">{v.rule_id}</span>
                        <span className="text-sm font-semibold text-slate-900">{v.rule_name}</span>
                        <span className="text-xs text-slate-500">Turn #{v.turn_number}</span>
                        {v.is_warning && (
                          <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 font-semibold">
                            WARNING
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-700">{v.message}</p>
                      <p className="text-[11px] text-slate-500 font-mono">Evidence: {v.evidence}</p>
                    </div>
                    <div className="flex flex-col items-end gap-1 shrink-0">
                      <SeverityBadge severity={v.severity} />
                      <span className="text-[11px] text-slate-500">
                        Conf: {(v.confidence_score * 100).toFixed(1)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
              Conversation Transcript &amp; Remediation History ({call.turns.length} turns)
            </h4>
            <div className="space-y-3">
              {call.turns.map((t) => {
                const modified = t.original_text !== t.remediated_text
                return (
                  <div
                    key={t.turn_id}
                    className={`rounded-xl border p-3.5 ${
                      t.gate_action === 'ALLOW'
                        ? 'bg-slate-50/70 border-slate-200'
                        : 'bg-rose-50/40 border-rose-200'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono text-slate-500">Turn #{t.turn_number}</span>
                        <span
                          className={`text-xs font-semibold px-2 py-0.5 rounded-md ${
                            t.speaker === 'AGENT'
                              ? 'bg-violet-100 text-violet-700'
                              : 'bg-slate-200 text-slate-700'
                          }`}
                        >
                          {t.speaker}
                        </span>
                        {t.triggered_rule_ids.map((rid) => (
                          <span
                            key={rid}
                            className="text-[11px] font-mono px-2 py-0.5 rounded-md bg-blue-50 text-blue-700 border border-blue-200"
                          >
                            {rid}
                          </span>
                        ))}
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] text-slate-500">{t.latency_ms.toFixed(3)} ms</span>
                        <GateActionBadge action={t.gate_action} />
                      </div>
                    </div>

                    {modified ? (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-2">
                        <div className="bg-white border border-rose-200 rounded-lg p-3">
                          <div className="text-[10px] uppercase tracking-wider text-rose-600 font-semibold mb-1">
                            Original Agent Output
                          </div>
                          <p className="text-xs text-slate-800 leading-relaxed">{t.original_text}</p>
                        </div>
                        <div className="bg-white border border-emerald-200 rounded-lg p-3">
                          <div className="text-[10px] uppercase tracking-wider text-emerald-600 font-semibold mb-1 flex items-center gap-1">
                            <ArrowRight className="w-3 h-3" /> Remediated Safe Output
                          </div>
                          <p className="text-xs text-emerald-900 leading-relaxed">{t.remediated_text}</p>
                        </div>
                      </div>
                    ) : (
                      <p className="text-sm text-slate-800 leading-relaxed flex items-start gap-2">
                        {t.gate_action === 'ALLOW' && (
                          <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                        )}
                        <span>{t.original_text}</span>
                      </p>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
