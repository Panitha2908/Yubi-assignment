import React, { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, LockKeyhole, RotateCcw, ShieldAlert } from 'lucide-react'
import { GateActionBadge, SeverityBadge } from '../components/Badges'
import { MetricCard } from '../components/MetricCard'
import { api } from '../services/api'
import type { LedgerEntry, LedgerVerifyResult } from '../types/api'

export function AuditLedgerPage() {
  const [verify, setVerify] = useState<LedgerVerifyResult | null>(null)
  const [entries, setEntries] = useState<LedgerEntry[]>([])
  const [total, setTotal] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    setError(null)
    try {
      const [v, l] = await Promise.all([api.verifyLedger(), api.getLedger(100, 0)])
      setVerify(v)
      setEntries(l.items)
      setTotal(l.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load audit ledger')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const handleTamper = async () => {
    setBusy(true)
    setError(null)
    try {
      await api.simulateTamper()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Tamper simulation failed')
    } finally {
      setBusy(false)
    }
  }

  const handleRestore = async () => {
    setBusy(true)
    setError(null)
    try {
      await api.restoreLedger()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Restore failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-slate-900">SHA-256 Audit Ledger &amp; Integrity Verification</h2>
          <p className="text-xs text-slate-500">
            Cryptographically hash-chained turn audit history detecting any post-write modification.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            disabled={busy}
            onClick={() => void load()}
            className="px-3.5 py-2 rounded-xl bg-white hover:bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 shadow-sm"
          >
            Verify Integrity
          </button>
          <button
            disabled={busy}
            onClick={() => void handleTamper()}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 border border-rose-200 text-xs font-semibold text-rose-700 shadow-sm"
          >
            <AlertTriangle className="w-3.5 h-3.5" /> Simulate Tampering
          </button>
          {verify && !verify.verified && (
            <button
              disabled={busy}
              onClick={() => void handleRestore()}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-xs font-semibold text-white shadow-sm"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Restore Original Record
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-4 py-2.5 text-xs">
          {error}
        </div>
      )}

      {verify && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <MetricCard
              label="Ledger Verification Status"
              value={verify.verified ? 'Verified' : 'Compromised'}
              subtext={verify.verified ? 'All SHA-256 links & digests valid' : verify.reason || 'Mismatch detected'}
              accent={verify.verified ? 'green' : 'rose'}
              icon={<CheckCircle2 className="w-4 h-4" />}
            />
            <MetricCard
              label="Records Verified"
              value={verify.records_verified.toLocaleString()}
              subtext={
                verify.first_corrupted_seq !== null
                  ? `First corrupted seq: #${verify.first_corrupted_seq} (${verify.first_corrupted_call_id})`
                  : 'Zero corrupted records'
              }
              accent={verify.first_corrupted_seq !== null ? 'rose' : 'blue'}
              icon={<LockKeyhole className="w-4 h-4" />}
            />
            <MetricCard
              label="Chain Head Digest"
              value={`${verify.head_hash.slice(0, 14)}...`}
              subtext={verify.head_hash}
              accent="violet"
              icon={<ShieldAlert className="w-4 h-4" />}
            />
          </div>

          <div
            className={`rounded-xl border p-4 text-xs flex items-start gap-3 ${
              verify.verified
                ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                : 'bg-rose-50 border-rose-200 text-rose-900'
            }`}
          >
            {verify.verified ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
            ) : (
              <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
            )}
            <div className="space-y-1">
              <div className="font-bold">
                {verify.verified
                  ? 'Hash-chain validation succeeded.'
                  : `Tampering detected at sequence #${verify.first_corrupted_seq} (Call: ${verify.first_corrupted_call_id}).`}
              </div>
              <p className="text-slate-600">{verify.storage_note}</p>
            </div>
          </div>
        </>
      )}

      <div className="vigil-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-100 text-xs font-medium text-slate-500">
          Showing latest {entries.length} of {total.toLocaleString()} hash-chained audit records
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/80 text-slate-500 font-semibold">
              <tr>
                <th className="px-4 py-3">Seq</th>
                <th className="px-4 py-3">Call ID / Turn</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Rules</th>
                <th className="px-4 py-3">Original Response</th>
                <th className="px-4 py-3">Prev Hash</th>
                <th className="px-4 py-3">Current SHA-256</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((e) => {
                const isCorrupted = verify?.first_corrupted_seq === e.seq
                return (
                  <tr
                    key={e.seq}
                    className={isCorrupted ? 'bg-rose-50' : 'hover:bg-slate-50'}
                  >
                    <td className="px-4 py-3 font-mono font-semibold text-slate-900">#{e.seq}</td>
                    <td className="px-4 py-3 font-mono text-violet-700 whitespace-nowrap">
                      {e.call_id} <span className="text-slate-400">T{e.turn_number}</span>
                    </td>
                    <td className="px-4 py-3">
                      <GateActionBadge action={e.gate_action} />
                    </td>
                    <td className="px-4 py-3">
                      <SeverityBadge severity={e.severity} />
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-700">
                      {e.rule_ids.length ? e.rule_ids.join(', ') : '—'}
                    </td>
                    <td className="px-4 py-3 max-w-xs truncate text-slate-700" title={e.original_response}>
                      {e.original_response}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">{e.prev_hash.slice(0, 12)}...</td>
                    <td className="px-4 py-3 font-mono text-emerald-700">{e.current_hash.slice(0, 12)}...</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
