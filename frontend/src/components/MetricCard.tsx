import React from 'react'
import { Area, AreaChart, ResponsiveContainer } from 'recharts'

interface MetricCardProps {
  label: string
  value: string
  subtext?: string
  accent?: 'blue' | 'green' | 'violet' | 'amber' | 'rose'
  icon?: React.ReactNode
  badge?: string
  sparkline?: number[]
}

const ACCENT_MAP = {
  blue: {
    iconBg: 'bg-blue-50 text-blue-600',
    stroke: '#3b82f6',
    fill: '#bfdbfe',
    sub: 'text-emerald-600',
  },
  green: {
    iconBg: 'bg-emerald-50 text-emerald-600',
    stroke: '#10b981',
    fill: '#a7f3d0',
    sub: 'text-emerald-600',
  },
  violet: {
    iconBg: 'bg-violet-50 text-violet-600',
    stroke: '#7c3aed',
    fill: '#ddd6fe',
    sub: 'text-violet-600',
  },
  amber: {
    iconBg: 'bg-amber-50 text-amber-500',
    stroke: '#f59e0b',
    fill: '#fde68a',
    sub: 'text-amber-600',
  },
  rose: {
    iconBg: 'bg-rose-50 text-rose-600',
    stroke: '#e11d48',
    fill: '#fecdd3',
    sub: 'text-rose-600',
  },
}

export function MetricCard({
  label,
  value,
  subtext,
  accent = 'blue',
  icon,
  badge,
  sparkline,
}: MetricCardProps) {
  const palette = ACCENT_MAP[accent]
  const chartData = (sparkline && sparkline.length > 1 ? sparkline : [12, 16, 14, 21, 18, 25, 29]).map(
    (v, i) => ({ i, v })
  )

  return (
    <div className="vigil-card p-4 flex flex-col justify-between relative overflow-hidden">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-3">
          {icon && (
            <div className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${palette.iconBg}`}>
              {icon}
            </div>
          )}
          <div>
            <div className="text-xs font-medium text-slate-500">{label}</div>
            <div className="text-2xl font-bold text-slate-900 tracking-tight mt-0.5">{value}</div>
          </div>
        </div>
        {badge && (
          <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 border border-slate-200">
            {badge}
          </span>
        )}
      </div>

      <div className="flex items-end justify-between gap-2 mt-2">
        <div className={`text-xs font-medium truncate ${palette.sub}`}>{subtext || '\u00A0'}</div>
        <div className="w-24 h-8 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <Area
                type="monotone"
                dataKey="v"
                stroke={palette.stroke}
                strokeWidth={2}
                fill={palette.fill}
                fillOpacity={0.45}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
