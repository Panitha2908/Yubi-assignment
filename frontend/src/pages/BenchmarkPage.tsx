import React, { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Activity, Clock, Gauge, Play, Zap } from 'lucide-react'
import { MetricCard } from '../components/MetricCard'
import { api } from '../services/api'
import type { BenchmarkResult } from '../types/api'

export function BenchmarkPage() {
  const [results, setResults] = useState<BenchmarkResult[]>([])
  const [numCalls, setNumCalls] = useState(2500)
  const [seed, setSeed] = useState(2026)
  const [includeLong, setIncludeLong] = useState(true)
  const [includeAdv, setIncludeAdv] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    try {
      setResults(await api.listBenchmarks())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load benchmark runs')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const execute = async (e: React.FormEvent) => {
    e.preventDefault()
    setRunning(true)
    setError(null)
    try {
      await api.runBenchmark({
        num_calls: numCalls,
        seed,
        label: `Synthetic Mixed Workload (${numCalls.toLocaleString()} calls)`,
        include_long_calls: includeLong,
        include_adversarial: includeAdv,
      })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Benchmark execution failed')
    } finally {
      setRunning(false)
    }
  }

  const latest = results[0] || null
  const workloadData = latest
    ? Object.entries(latest.workload_breakdown).map(([name, count]) => ({ name, count }))
    : []

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Performance &amp; Scale Benchmark Suite</h2>
        <p className="text-xs text-slate-500">
          Executes live verification over labelled synthetic workloads. Results distinguish measured throughput from extrapolated daily capacity.
        </p>
      </div>

      <form
        onSubmit={execute}
        className="vigil-card p-5 flex flex-wrap items-end gap-4 text-xs"
      >
        <div>
          <label className="block text-slate-600 font-medium mb-1">Synthetic Calls</label>
          <select
            value={numCalls}
            onChange={(e) => setNumCalls(Number(e.target.value))}
            className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
          >
            <option value={1000}>1,000 calls</option>
            <option value={2500}>2,500 calls</option>
            <option value={5000}>5,000 calls</option>
            <option value={10000}>10,000 calls</option>
          </select>
        </div>
        <div>
          <label className="block text-slate-600 font-medium mb-1">PRNG Seed</label>
          <input
            type="number"
            value={seed}
            onChange={(e) => setSeed(Number(e.target.value))}
            className="w-28 bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
          />
        </div>
        <label className="flex items-center gap-2 text-slate-700 font-medium pb-2">
          <input type="checkbox" checked={includeLong} onChange={(e) => setIncludeLong(e.target.checked)} />
          Long Multi-Turn Calls
        </label>
        <label className="flex items-center gap-2 text-slate-700 font-medium pb-2">
          <input type="checkbox" checked={includeAdv} onChange={(e) => setIncludeAdv(e.target.checked)} />
          Adversarial Obfuscation
        </label>
        <button
          disabled={running}
          type="submit"
          className="ml-auto inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-700 hover:to-indigo-700 disabled:opacity-50 text-white font-semibold shadow-sm"
        >
          <Play className="w-3.5 h-3.5" />
          {running ? 'Running Benchmark...' : 'Run Benchmark'}
        </button>
      </form>

      {error && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-4 py-2.5 text-xs">
          {error}
        </div>
      )}

      {latest && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
              label="Measured Calls / Turns"
              value={`${latest.num_calls.toLocaleString()} / ${latest.total_turns.toLocaleString()}`}
              subtext={`Wall time: ${latest.duration_sec.toFixed(3)} s`}
              accent="blue"
              badge="Measured"
              icon={<Activity className="w-4 h-4" />}
            />
            <MetricCard
              label="Throughput"
              value={`${latest.throughput_calls_per_sec.toFixed(1)} calls/s`}
              subtext={`${latest.throughput_turns_per_sec.toFixed(1)} turns/s • RSS ${latest.memory_mb?.toFixed(1) ?? '—'} MB`}
              accent="green"
              badge="Measured"
              icon={<Gauge className="w-4 h-4" />}
            />
            <MetricCard
              label="Latency P50 / P99"
              value={`${latest.p50_latency_ms.toFixed(3)} / ${latest.p99_latency_ms.toFixed(3)} ms`}
              subtext={`Avg: ${latest.avg_latency_ms.toFixed(3)} ms • P95: ${latest.p95_latency_ms.toFixed(3)} ms`}
              accent="amber"
              badge="Measured"
              icon={<Clock className="w-4 h-4" />}
            />
            <MetricCard
              label="Estimated Daily Capacity"
              value={`${Math.round(latest.estimated_daily_capacity).toLocaleString()}`}
              subtext={`P ${((latest.precision ?? 0) * 100).toFixed(1)}% • R ${((latest.recall ?? 0) * 100).toFixed(1)}% • F1 ${(latest.f1_score ?? 0).toFixed(3)}`}
              accent="violet"
              badge="Simulated"
              icon={<Zap className="w-4 h-4" />}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="vigil-card p-5">
              <h3 className="text-sm font-bold text-slate-900 mb-4">Synthetic Workload Breakdown ({latest.run_id})</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={workloadData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} angle={-15} textAnchor="end" height={60} />
                    <YAxis stroke="#64748b" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '10px', fontSize: 12 }} />
                    <Bar dataKey="count" fill="#7c3aed" radius={[6, 6, 0, 0]} isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="vigil-card p-5 space-y-3">
              <h3 className="text-sm font-bold text-slate-900">Benchmark Scope &amp; Production Assumptions</h3>
              <div className="text-xs text-slate-700 space-y-2">
                {Object.entries(latest.assumptions).map(([k, v]) => (
                  <div key={k} className="bg-slate-50 border border-slate-200 rounded-xl p-3">
                    <div className="text-[10px] uppercase tracking-wider text-violet-700 font-bold">{k}</div>
                    <div className="mt-1 text-slate-700">{String(v)}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}

      {results.length > 0 && (
        <div className="vigil-card overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-100 text-sm font-bold text-slate-900">
            Recorded Benchmark History
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50/80 text-slate-500 font-semibold">
                <tr>
                  <th className="px-4 py-3">Run ID</th>
                  <th className="px-4 py-3">Calls / Turns</th>
                  <th className="px-4 py-3">Duration</th>
                  <th className="px-4 py-3">Throughput</th>
                  <th className="px-4 py-3">P99 Latency</th>
                  <th className="px-4 py-3">Precision / Recall / F1</th>
                  <th className="px-4 py-3">Est. Daily Capacity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {results.map((r) => (
                  <tr key={r.run_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono font-semibold text-violet-700">{r.run_id}</td>
                    <td className="px-4 py-3 text-slate-700">
                      {r.num_calls.toLocaleString()} / {r.total_turns.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{r.duration_sec.toFixed(3)} s</td>
                    <td className="px-4 py-3 font-semibold text-emerald-600">{r.throughput_calls_per_sec.toFixed(1)} calls/s</td>
                    <td className="px-4 py-3 font-mono text-slate-700">{r.p99_latency_ms.toFixed(3)} ms</td>
                    <td className="px-4 py-3 text-slate-700">
                      {((r.precision ?? 0) * 100).toFixed(1)}% / {((r.recall ?? 0) * 100).toFixed(1)}% / {(r.f1_score ?? 0).toFixed(3)}
                    </td>
                    <td className="px-4 py-3 font-bold text-slate-900">
                      {Math.round(r.estimated_daily_capacity).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
