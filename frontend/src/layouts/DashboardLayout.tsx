import React from 'react'
import {
  Bell,
  FileSearch,
  Gauge,
  LayoutDashboard,
  LockKeyhole,
  Mic,
  Settings,
  Shield,
  SlidersHorizontal,
} from 'lucide-react'

export type NavTab = 'dashboard' | 'calls' | 'audit' | 'rules' | 'benchmark' | 'settings'

interface Props {
  activeTab: NavTab
  onTabChange: (tab: NavTab) => void
  ledgerVerified: boolean | null
  violatingCount?: number
  lastUpdated: string
  children: React.ReactNode
}

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'calls', label: 'Call Explorer', icon: FileSearch },
  { id: 'audit', label: 'Audit Ledger', icon: LockKeyhole },
  { id: 'rules', label: 'Policy Rules', icon: SlidersHorizontal },
  { id: 'benchmark', label: 'Benchmark Suite', icon: Gauge },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export function DashboardLayout({
  activeTab,
  onTabChange,
  ledgerVerified,
  violatingCount = 0,
  lastUpdated,
  children,
}: Props) {
  return (
    <div className="min-h-screen bg-[#f4f6fc] text-slate-900 flex flex-col lg:flex-row">
      {/* Left Sidebar matching reference */}
      <aside className="lg:w-60 w-full bg-gradient-to-b from-white via-[#fafbff] to-[#ede9fe]/70 border-b lg:border-b-0 lg:border-r border-slate-200/80 flex flex-col justify-between shrink-0">
        <div>
          {/* Logo */}
          <div className="px-6 pt-6 pb-5 flex flex-col items-center border-b border-slate-100">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-violet-600 to-indigo-600 shadow-lg shadow-violet-500/25 flex items-center justify-center relative">
              <Shield className="w-7 h-7 text-white/90" />
              <Mic className="w-3.5 h-3.5 text-white absolute" />
            </div>
            <span className="mt-2.5 text-lg font-extrabold tracking-widest text-slate-900">VIGIL</span>
          </div>

          {/* Nav Links */}
          <nav className="px-3 py-4 flex lg:flex-col gap-1 overflow-x-auto">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon
              const active = activeTab === item.id
              return (
                <button
                  key={item.id}
                  onClick={() => onTabChange(item.id)}
                  className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium whitespace-nowrap transition-all ${
                    active
                      ? 'bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow-md shadow-violet-500/25'
                      : 'text-slate-600 hover:bg-violet-50/70 hover:text-violet-700'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                </button>
              )
            })}
          </nav>
        </div>

        {/* Bottom System Online Widget */}
        <div className="hidden lg:block p-4">
          <div className="bg-white/90 border border-slate-200/80 rounded-xl p-3.5 shadow-sm">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
              <span
                className={`w-2 h-2 rounded-full ${
                  ledgerVerified === false ? 'bg-rose-500' : 'bg-emerald-500'
                }`}
              />
              {ledgerVerified === false ? 'Integrity Alert' : 'System Online'}
            </div>
            <div className="text-[11px] text-slate-400 mt-1.5">Last Updated</div>
            <div className="text-[11px] font-medium text-slate-600">{lastUpdated}</div>
          </div>
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="px-6 py-4 flex items-center justify-between gap-4 border-b border-slate-200/60 bg-[#f4f6fc]/80 backdrop-blur-sm sticky top-0 z-20">
          <div>
            <h1 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight">
              VIGIL – Voice Compliance &amp; Invariant Audit Report
            </h1>
            <p className="text-xs text-slate-500">
              Autonomous Voice Agent Verification Platform | 100K+ Calls/Day Target
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => onTabChange('calls')}
              title="View violating calls"
              className="relative p-2 rounded-full bg-white border border-slate-200 text-slate-600 hover:text-violet-700 shadow-sm"
            >
              <Bell className="w-4 h-4" />
              {violatingCount > 0 && (
                <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-rose-500 ring-2 ring-white" />
              )}
            </button>
            <div
              title="Yubi Voice Safety Admin"
              className="w-9 h-9 rounded-full bg-gradient-to-br from-violet-600 to-indigo-600 text-white text-xs font-bold flex items-center justify-center shadow-sm"
            >
              YV
            </div>
          </div>
        </header>

        <main className="flex-1 p-5 sm:p-6 max-w-[1400px] w-full mx-auto">{children}</main>
      </div>
    </div>
  )
}
