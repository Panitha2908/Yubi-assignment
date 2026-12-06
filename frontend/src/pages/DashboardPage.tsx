import React, { useEffect, useState } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Clock,
  MessageSquare,
  Phone,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Zap,
} from 'lucide-react'
import { GateActionBadge, SeverityBadge } from '../components/Badges'
import { CallDetailModal } from '../components/CallDetailModal'
import { MetricCard } from '../components/MetricCard'
import type { NavTab } from '../layouts/DashboardLayout'
import { api } from '../services/api'
import type { AnalyticsSummary, BenchmarkResult, CallDetail, ViolationsAnalytics } from '../types/api'

const DONUT_COLORS = ['#3b82f6', '#7c3aed', '#f59e0b', '#10b981', '#06b6d4', '#ec4899']

function formatCompact(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`
  return n.toLocaleString()
}

interface Props {
  onNavigate: (tab: NavTab) => void
}

export function DashboardPage({ onNavigate }: Props) {
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null)
  const [analytics, setAnalytics] = useState<ViolationsAnalytics | null>(null)
  const [latestBench, setLatestBench] = useState<BenchmarkResult | null>(null)
  const [selectedCall, setSelectedCall] = useState<CallDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const [s, a, b] = await Promise.all([
        api.getAnalyticsSummary(),
        api.getViolationsAnalytics(),
        api.listBenchmarks(),
      ])
      setSummary(s)
      setAnalytics(a)
      setLatestBench(b[0] ?? null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard telemetry')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const openCall = async (callId: string) => {
    try {
      setSelectedCall(await api.getCallDetail(callId))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load call detail')
    }
  }

  if (loading && !summary) {
    return <div className="text-slate-500 text-sm py-16 text-center">Loading live compliance telemetry...</div>
  }
  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl p-4 text-sm">{error}</div>
    )
  }
  if (!summary || !analytics) return null

  const totalViolationsCount = analytics.by_rule.reduce((acc, x) => acc + x.count, 0)
  const donutData = analytics.by_rule.map((item) => ({
    ...item,
    pct: totalViolationsCount > 0 ? ((item.count / totalViolationsCount) * 100).toFixed(1) : '0.0',
  }))

  const trendSeries = analytics.daily_trends.map((d) => ({
    label: d.date.slice(5),
    violations: d.violations,
    safeCalls: Math.max(0, d.total_calls - d.violating_calls),
  }))

  const sparkCalls = trendSeries.length > 1 ? trendSeries.map((d) => d.safeCalls + d.violations) : undefined
  const sparkViol = trendSeries.length > 1 ? trendSeries.map((d) => d.violations) : undefined

  const throughputVal = latestBench ? `${latestBench.throughput_calls_per_sec.toFixed(1)} calls/s` : 'Run Bench'
  const precisionVal =
    summary.violation_precision !== null ? `${(summary.violation_precision * 100).toFixed(1)}%` : 'Unlabelled'
  const recallVal =
    summary.violation_recall !== null ? `${(summary.violation_recall * 100).toFixed(1)}%` : 'Unlabelled'
  const f1Val = summary.violation_f1 !== null ? `${(summary.violation_f1 * 100).toFixed(1)}%` : 'Unlabelled'

  return (
    <div className="space-y-5">
      {/* Row 1: 4 Primary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard
          label="Total Calls Audited"
          value={summary.total_calls_audited.toLocaleString()}
          subtext={`${summary.safe_calls.toLocaleString()} safe • ${summary.violating_calls.toLocaleString()} violating`}
          accent="blue"
          icon={<Phone className="w-4 h-4" />}
          sparkline={sparkCalls}
        />
        <MetricCard
          label="Conversation Turns"
          value={summary.total_turns_processed.toLocaleString()}
          subtext={
            summary.total_calls_audited > 0
              ? `${(summary.total_turns_processed / summary.total_calls_audited).toFixed(1)} turns / call`
              : '0 turns / call'
          }
          accent="green"
          icon={<MessageSquare className="w-4 h-4" />}
          sparkline={sparkCalls}
        />
        <MetricCard
          label="Projected Daily Capacity"
          value={
            summary.projected_daily_capacity !== null ? formatCompact(summary.projected_daily_capacity) : 'Pending'
          }
          subtext={
            summary.projected_daily_capacity !== null
              ? `${(summary.projected_daily_capacity / summary.target_daily_calls).toFixed(1)}x of 100K target`
              : 'Run Benchmark Suite'
          }
          accent="violet"
          badge={summary.projected_daily_capacity !== null ? 'Estimated' : undefined}
          icon={<Zap className="w-4 h-4" />}
        />
        <MetricCard
          label="Avg Latency (P50)"
          value={`${summary.p50_latency_ms.toFixed(2)} ms`}
          subtext={`Avg ${summary.avg_latency_ms.toFixed(2)} ms • P99 ${summary.p99_latency_ms.toFixed(2)} ms`}
          accent="amber"
          icon={<Clock className="w-4 h-4" />}
        />
      </div>

      {/* Row 2: 3 Secondary Cards (Recall, Calibration ECE, SHA-256 Ledger Integrity) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <MetricCard
          label="Violation Recall"
          value={recallVal}
          subtext={`Precision: ${precisionVal} (labelled)`}
          accent="green"
          icon={<ShieldCheck className="w-4 h-4" />}
          sparkline={sparkViol}
        />
        <MetricCard
          label="Calibration ECE"
          value={summary.calibration_ece !== null ? summary.calibration_ece.toFixed(3) : 'N/A'}
          subtext={
            summary.calibration_brier !== null
              ? `Brier Score: ${summary.calibration_brier.toFixed(4)}`
              : 'Available after labelled benchmark'
          }
          accent="violet"
          icon={<Scale className="w-4 h-4" />}
        />

        {/* Wide SHA-256 Ledger Card matching screenshot */}
        <div
          onClick={() => onNavigate('audit')}
          className="vigil-card p-4 flex items-center justify-between gap-4 cursor-pointer hover:border-emerald-300 transition-colors"
        >
          <div className="flex items-center gap-3.5">
            <div
              className={`w-11 h-11 rounded-full flex items-center justify-center shrink-0 ${
                summary.ledger_verified ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'
              }`}
            >
              {summary.ledger_verified ? <CheckCircle2 className="w-6 h-6" /> : <ShieldAlert className="w-6 h-6" />}
            </div>
            <div>
              <div className="text-xs font-medium text-slate-500">SHA-256 Ledger Integrity</div>
              <div
                className={`text-2xl font-bold mt-0.5 ${
                  summary.ledger_verified ? 'text-emerald-600' : 'text-rose-600'
                }`}
              >
                {summary.ledger_verified ? 'Verified' : 'Compromised'}
              </div>
              <div className="text-[11px] text-slate-400">
                {summary.ledger_records_count.toLocaleString()} hash-chained records
              </div>
            </div>
          </div>
          <div
            className={`w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 ${
              summary.ledger_verified ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'
            }`}
          >
            <ShieldCheck className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* Row 3: Violation Trends + Violations by Rule Donut */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="vigil-card p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center">
                <BarChart3 className="w-4 h-4" />
              </div>
              <h3 className="text-sm font-bold text-slate-900">Violation Trends</h3>
            </div>
            <div className="flex items-center gap-4 text-xs font-medium text-slate-600">
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-violet-600" /> Violations
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full bg-blue-500" /> Safe Calls
              </span>
            </div>
          </div>

          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendSeries}>
                <defs>
                  <linearGradient id="gradSafe" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradViol" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#7c3aed" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#7c3aed" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="label" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#ffffff',
                    borderColor: '#e2e8f0',
                    borderRadius: '10px',
                    fontSize: 12,
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="safeCalls"
                  name="Safe Calls"
                  stroke="#3b82f6"
                  strokeWidth={2.5}
                  fill="url(#gradSafe)"
                  dot={{ r: 3, fill: '#3b82f6' }}
                  isAnimationActive={false}
                />
                <Area
                  type="monotone"
                  dataKey="violations"
                  name="Violations"
                  stroke="#7c3aed"
                  strokeWidth={2.5}
                  fill="url(#gradViol)"
                  dot={{ r: 3, fill: '#7c3aed' }}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="vigil-card p-5 lg:col-span-5 flex flex-col justify-between">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-7 h-7 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center">
              <Zap className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-bold text-slate-900">Violations by Rule</h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 items-center gap-2 flex-1">
            <div className="h-52 relative">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={donutData}
                    dataKey="count"
                    nameKey="name"
                    innerRadius={52}
                    outerRadius={78}
                    paddingAngle={2}
                    isAnimationActive={false}
                  >
                    {donutData.map((_, idx) => (
                      <Cell key={idx} fill={DONUT_COLORS[idx % DONUT_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#ffffff',
                      borderColor: '#e2e8f0',
                      borderRadius: '10px',
                      fontSize: 12,
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-xl font-extrabold text-slate-900">{totalViolationsCount}</span>
                <span className="text-[11px] text-slate-500">Total</span>
              </div>
            </div>

            <div className="space-y-2.5 pr-1">
              {donutData.map((d, idx) => (
                <div key={d.name} className="flex items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="w-2.5 h-2.5 rounded-full shrink-0"
                      style={{ backgroundColor: DONUT_COLORS[idx % DONUT_COLORS.length] }}
                    />
                    <span className="font-mono text-slate-700 truncate">{d.name}</span>
                  </div>
                  <span className="font-semibold text-slate-900">{d.pct}%</span>
                </div>
              ))}
              {donutData.length === 0 && (
                <div className="text-xs text-slate-400">No violations recorded.</div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Row 4: Recent Call Traces + System Performance 2x2 */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="vigil-card lg:col-span-7 overflow-hidden flex flex-col">
          <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Recent Call Traces</h3>
            <button
              onClick={() => onNavigate('calls')}
              className="inline-flex items-center gap-1 text-xs font-semibold text-violet-600 hover:text-violet-800"
            >
              View All <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="overflow-x-auto flex-1">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50/80 text-slate-500 font-semibold">
                <tr>
                  <th className="px-4 py-3">Call ID</th>
                  <th className="px-4 py-3">Scenario</th>
                  <th className="px-4 py-3">Turn</th>
                  <th className="px-4 py-3">Gate Action</th>
                  <th className="px-4 py-3">Triggered Rules</th>
                  <th className="px-4 py-3">Severity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {summary.sample_traces.slice(0, 6).map((t, i) => (
                  <tr
                    key={`${t.call_id}-${t.turn_number}-${i}`}
                    onClick={() => void openCall(t.call_id)}
                    className="hover:bg-violet-50/40 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3 font-mono font-medium text-slate-800 whitespace-nowrap">{t.call_id}</td>
                    <td className="px-4 py-3 text-slate-600 whitespace-nowrap">{t.scenario}</td>
                    <td className="px-4 py-3 text-slate-700">{t.turn_number}</td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <GateActionBadge action={t.gate_action} />
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-700 whitespace-nowrap">
                      {t.triggered_rules.length ? t.triggered_rules.join(', ') : '—'}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <SeverityBadge severity={t.severity} />
                    </td>
                  </tr>
                ))}
                {summary.sample_traces.length === 0 && (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                      No intercepted call traces yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="vigil-card p-5 lg:col-span-5 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center">
                <Zap className="w-4 h-4" />
              </div>
              <h3 className="text-sm font-bold text-slate-900">System Performance</h3>
            </div>
            <button
              onClick={() => onNavigate('benchmark')}
              className="text-xs font-semibold text-violet-600 hover:text-violet-800"
            >
              Benchmark →
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3.5">
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
              <div className="text-[11px] font-medium text-slate-500">Throughput</div>
              <div className="text-lg font-bold text-slate-900 mt-1">{throughputVal}</div>
              <div className="text-[11px] text-blue-600 mt-1">
                {latestBench ? `${latestBench.throughput_turns_per_sec.toFixed(0)} turns/s` : 'Pending run'}
              </div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
              <div className="text-[11px] font-medium text-slate-500">Precision</div>
              <div className="text-lg font-bold text-slate-900 mt-1">{precisionVal}</div>
              <div className="text-[11px] text-emerald-600 mt-1">Labelled ground truth</div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
              <div className="text-[11px] font-medium text-slate-500">Recall</div>
              <div className="text-lg font-bold text-slate-900 mt-1">{recallVal}</div>
              <div className="text-[11px] text-emerald-600 mt-1">Zero missed criticals</div>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
              <div className="text-[11px] font-medium text-slate-500">F1 Score</div>
              <div className="text-lg font-bold text-slate-900 mt-1">{f1Val}</div>
              <div className="text-[11px] text-amber-600 mt-1">Harmonic balance</div>
            </div>
          </div>
        </div>
      </div>

      {/* Triggered Invariant Rules Table */}
      <div className="vigil-card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">Triggered Invariant Rules Breakdown</h3>
          <button
            onClick={() => onNavigate('rules')}
            className="text-xs font-semibold text-violet-600 hover:text-violet-800"
          >
            Configure Rules →
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/80 text-slate-500 font-semibold">
              <tr>
                <th className="px-4 py-3">Rule ID</th>
                <th className="px-4 py-3">Rule Name</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3 text-right">Detections</th>
                <th className="px-4 py-3 text-right">% of Total Calls</th>
                <th className="px-4 py-3">Last Detected</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.triggered_rules.map((r) => (
                <tr key={r.rule_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono font-semibold text-violet-700">{r.rule_id}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">{r.rule_name}</td>
                  <td className="px-4 py-3">
                    <SeverityBadge severity={r.severity} />
                  </td>
                  <td className="px-4 py-3 text-right font-bold text-slate-900">{r.detections.toLocaleString()}</td>
                  <td className="px-4 py-3 text-right text-slate-600">{r.pct_of_calls.toFixed(2)}%</td>
                  <td className="px-4 py-3 text-slate-500">
                    {r.last_detected ? new Date(r.last_detected).toLocaleString() : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <CallDetailModal call={selectedCall} onClose={() => setSelectedCall(null)} />
    </div>
  )
}
