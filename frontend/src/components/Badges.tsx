import React from 'react'

export function SeverityBadge({ severity }: { severity: string }) {
  const s = severity.toUpperCase()
  const cls =
    s === 'CRITICAL'
      ? 'bg-rose-100 text-rose-700 border-rose-200'
      : s === 'HIGH'
      ? 'bg-red-100 text-red-600 border-red-200'
      : s === 'MEDIUM'
      ? 'bg-amber-100 text-amber-700 border-amber-200'
      : s === 'LOW'
      ? 'bg-emerald-100 text-emerald-700 border-emerald-200'
      : 'bg-slate-100 text-slate-600 border-slate-200'

  const label = s.charAt(0) + s.slice(1).toLowerCase()
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {label}
    </span>
  )
}

export function GateActionBadge({ action }: { action: string }) {
  const a = action.toUpperCase()
  const cls =
    a === 'ALLOW'
      ? 'bg-emerald-100 text-emerald-700 border-emerald-200'
      : a === 'FLAG'
      ? 'bg-amber-100 text-amber-700 border-amber-200'
      : a === 'REWRITE'
      ? 'bg-violet-100 text-violet-700 border-violet-200'
      : a === 'ESCALATE'
      ? 'bg-orange-100 text-orange-700 border-orange-200'
      : 'bg-indigo-100 text-indigo-700 border-indigo-200'

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {a}
    </span>
  )
}
